import json
from src.data_loader import load_raw, PROCESSED, OUTPUT, fingerprint
from src.preprocessing import clean, catalogue, stats


def main():
    raw = load_raw()
    data = clean(raw)
    movies = catalogue(data)
    PROCESSED.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    movies.to_csv(PROCESSED, index=False)
    result = dict(**stats(movies, data), sha256=fingerprint(), raw_rows={k: len(v) for k, v in raw.items()},
                  clean_rows={k: len(v) for k, v in data.items()})
    (OUTPUT / "dataset.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

