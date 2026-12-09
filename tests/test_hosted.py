import sqlite3
from streamlit.testing.v1 import AppTest

from src.data_loader import ROOT
from src.database import change_key, collection_keys
from src.hosted import session_database
from src.tmdb import Settings, TMDB


def test_cloud_entrypoint_builds_from_bundled_archive():
    app = AppTest.from_file(str(ROOT / "cloud/app.py"), default_timeout=40).run()
    assert not app.exception
    assert any(control.label == "Search the movie catalogue" for control in app.selectbox)


def test_hosted_collections_are_session_private():
    first, second = {}, {}
    change_key("tmdb:42", path=session_database(first))
    assert collection_keys(session_database(first)) == {"tmdb:42"}
    assert collection_keys(session_database(second)) == set()


def test_hosted_secrets_precedence(tmp_path, monkeypatch):
    local = tmp_path / "settings"
    local.write_text("TMDB_REGION=IN\nTMDB_LANGUAGE=hi-IN\n")
    monkeypatch.delenv("TMDB_AI_APP_AUTHORIZED", raising=False)
    monkeypatch.delenv("TMDB_REGION", raising=False)
    monkeypatch.setenv("TMDB_LANGUAGE","fr-FR")
    settings = Settings.load(local, {"TMDB_REGION":"JP", "TMDB_LANGUAGE":"ja-JP",
                                     "tmdb_ai_app_authorized":True})
    assert (settings.region,settings.language,settings.authorized)==("JP","fr-FR",True)


def test_resources_supports_nested_and_flat_secrets(monkeypatch):
    from src import live_ui

    live_ui.resources.clear()
    monkeypatch.delenv("TMDB_READ_ACCESS_TOKEN", raising=False)
    monkeypatch.delenv("TMDB_AI_APP_AUTHORIZED", raising=False)
    monkeypatch.setattr(live_ui.st, "secrets", {
        "TMDB_AI_APP_AUTHORIZED": True,
        "tmdb": {"TMDB_READ_ACCESS_TOKEN": "test-only-token", "TMDB_REGION": "US"},
    })
    client = live_ui.resources()
    assert client.enabled and client.settings.region == "US"
    live_ui.resources.clear()


def test_default_tmdb_cache_falls_back_on_readonly_root(tmp_path, monkeypatch):
    import tempfile
    from contextlib import closing
    real_open = TMDB._open_db
    monkeypatch.setattr(TMDB, "_open_db", lambda self, target: (_ for _ in ()).throw(sqlite3.OperationalError("readonly"))
                        if target == ROOT / "data/tmdb-cache.sqlite3" else real_open(self, target))
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    api = TMDB(Settings("test-only-token", authorized=True))
    with closing(api._db()):
        pass
    assert api.cache == tmp_path / "cineverse-tmdb-cache.sqlite3"
    assert api.cache.is_file()


def test_stretch_kwarg_compatibility():
    import streamlit as st
    from src.ui_components import stretch_kwarg
    def legacy_widget(use_container_width=False): pass
    def modern_widget(width="content"): pass
    assert stretch_kwarg(legacy_widget) == {"use_container_width": True}
    assert stretch_kwarg(modern_widget) == {"width": "stretch"}
    for widget in (st.plotly_chart, st.dataframe, st.image, st.page_link, st.button):
        kwargs = stretch_kwarg(widget)
        assert kwargs in ({"width": "stretch"}, {"use_container_width": True})


def test_hosted_query_param_dossier_and_token_cleaning(monkeypatch):
    from src import live_ui
    live_ui.resources.clear()
    monkeypatch.delenv("TMDB_READ_ACCESS_TOKEN", raising=False)
    monkeypatch.delenv("TMDB_AI_APP_AUTHORIZED", raising=False)
    s = Settings.load(secrets={"TMDB_READ_ACCESS_TOKEN": "Bearer  abc \n def ", "TMDB_AI_APP_AUTHORIZED": True})
    assert s.token == "abcdef" and s.authorized is True
    app = AppTest.from_file(str(ROOT / "cloud/app.py"), default_timeout=40)
    app.query_params["id"] = "ml:1"
    app.run()
    assert not app.exception
    assert any("Toy Story" in getattr(m.proto, "body", "") for m in app.get("html"))
    btn = next(b for b in app.button if b.label == "Find similar movies")
    btn.click().run()
    assert not app.exception
    assert any("Toy Story 2" in getattr(m.proto, "body", "") for m in app.get("html"))
