"""Run with python -m scripts.download_data, optionally --archive PATH."""
import argparse
import hashlib
import io
import shutil
import sys
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile
from pathlib import Path
from src.data_loader import FILES, RAW, URL, load_raw

# September 2018 snapshot. Source: tensorflow/datasets url_checksums/movielens.txt
EXPECTED = "696d65a3dfceac7c45750ad32df2c259311949efec81f0f144fdfb91ebc9e436"


def download(archive=None):
    names = [f"{name}.csv" for name in FILES] + ["README.txt"]
    if all((RAW / name).is_file() for name in names):
        load_raw()
        print("Using existing MovieLens files.")
        return
    if archive is None and (RAW.parent.parent / "ml-latest-small.zip").is_file():
        archive = RAW.parent.parent / "ml-latest-small.zip"
    if archive:
        data = Path(archive).read_bytes()
    else:
        with urlopen(URL, timeout=60) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != EXPECTED:
        raise ValueError("Archive differs from the September 2018 snapshot used for this submission.")
    RAW.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=RAW.parent) as temp, ZipFile(io.BytesIO(data)) as source:
        stage = Path(temp)
        for name in names:
            (stage / name).write_bytes(source.read(f"ml-latest-small/{name}"))
        load_raw(stage)
        RAW.mkdir(exist_ok=True)
        for name in names:
            shutil.move(str(stage / name), RAW / name)
    print(f"Verified archive and extracted files to {RAW}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", help="Path to the official ZIP for offline installation")
    try:
        download(parser.parse_args().archive)
    except Exception as error:
        sys.exit(f"{error}\nDownload {URL}, extract ml-latest-small (four CSVs and README.txt) into data/raw/, then run setup.bat again.")

