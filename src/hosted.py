"""Read the bundled MovieLens snapshot directly on a fresh, read-only checkout."""
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from scripts.download_data import EXPECTED
from .data_loader import FILES, ROOT, read_table
from .hybrid_recommender import Recommender
from .preprocessing import catalogue, clean

ARCHIVE = ROOT / "data/ml-latest-small.zip"


def fit_archive(path=ARCHIVE):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != EXPECTED:
            raise ValueError("MovieLens archive checksum mismatch.")
        stream.seek(0)
        raw = {}
        with ZipFile(stream) as archive:
            for name in FILES:
                with archive.open(f"ml-latest-small/{name}.csv") as member:
                    raw[name] = read_table(name, member)
    data = clean(raw)
    return Recommender(catalogue(data), data["ratings"]), data


def session_database(state):
    # The session owns the temporary directory. No browser can select another visitor's database.
    if "_collection_directory" not in state:
        state["_collection_directory"] = TemporaryDirectory(prefix="cineverse-collection-")
    return Path(state["_collection_directory"].name) / "favourites.sqlite3"
