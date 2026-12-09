import pytest


@pytest.fixture(autouse=True)
def local_catalogue_tests(monkeypatch):
    """A developer's real TMDB account is never used by the test suite."""
    monkeypatch.setenv("TMDB_READ_ACCESS_TOKEN", "")
    monkeypatch.setenv("TMDB_AI_APP_AUTHORIZED", "false")
