from streamlit.testing.v1 import AppTest

from src.data_loader import ROOT
from src.database import change_key, collection_keys
from src.hosted import session_database
from src.tmdb import Settings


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
                                     "TMDB_AI_APP_AUTHORIZED":True})
    assert (settings.region,settings.language,settings.authorized)==("JP","fr-FR",True)
