import os
import tempfile
from pathlib import Path
import joblib
from src.data_loader import load_raw, MODEL, fingerprint
from src.preprocessing import clean, catalogue
from src.hybrid_recommender import Recommender


def main():
    data = clean(load_raw())
    model = Recommender(catalogue(data), data["ratings"])
    MODEL.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=MODEL.parent, delete=False) as tmp:
        path = Path(tmp.name)
    try:
        joblib.dump(dict(engine=model, hashes=fingerprint()), path, compress=3)
        os.replace(path, MODEL)
    finally:
        path.unlink(missing_ok=True)
    print(f"Built {MODEL.name} for {len(model.ids):,} titles. Content shape {model.content.matrix.shape}.")


if __name__ == "__main__":
    main()

