"""Read the four official MovieLens files. Paths work from any working directory."""
from pathlib import Path
import hashlib
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/ml-latest-small"
PROCESSED = ROOT / "data/processed/catalogue.csv"
MODEL = ROOT / "models/cineverse.joblib"
OUTPUT = ROOT / "outputs"
URL = "https://files.grouplens.org/datasets/movielens/ml-latest-small.zip"
FILES = {"movies": ["movieId", "title", "genres"], "ratings": ["userId", "movieId", "rating", "timestamp"],
         "tags": ["userId", "movieId", "tag", "timestamp"], "links": ["movieId", "imdbId", "tmdbId"]}


def load_raw(folder=RAW):
    frames = {}
    for name, required in FILES.items():
        path = folder / f"{name}.csv"
        if not path.is_file():
            raise FileNotFoundError(f"Missing {path.name}. Extract {URL} into data/raw/ and run setup.bat.")
        frames[name] = read_table(name, path)
    return frames


def read_table(name, source):
    required = FILES[name]
    frame = pd.read_csv(source, dtype={"imdbId": "string", "tmdbId": "string"} if name == "links" else None)
    if set(required) - set(frame):
        raise ValueError(f"{name}.csv needs the columns {required}")
    return frame[required]


def fingerprint(folder=RAW):
    return {name: hashlib.sha256((folder / f"{name}.csv").read_bytes()).hexdigest() for name in FILES}

