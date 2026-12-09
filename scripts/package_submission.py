"""Build the nine numbered submission files from an explicit list of project inputs."""
import filecmp
import os
import shutil
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
from src.data_loader import ROOT, OUTPUT


def main():
    example=(ROOT/".env.example").read_text(encoding="utf-8-sig")
    if not re.search(r"^TMDB_READ_ACCESS_TOKEN=[ \t]*$",example,re.MULTILINE):
        raise ValueError("Leave the token blank in the distributable .env.example.")
    dest=ROOT/"CINEVERSE_FINAL_SUBMISSION"
    dest.mkdir(exist_ok=True)
    doc=ROOT/"documentation"
    for src,name in [
        (doc/"CINEVERSE_Project_Report.pdf","01_Project_Documentation.pdf"),
        (doc/"CINEVERSE_Project_Report.docx","02_Editable_Documentation.docx"),
        (ROOT/"notebooks/movie_recommendation.ipynb","04_Machine_Learning_Notebook.ipynb"),
        (doc/"VIVA_PREPARATION.pdf","05_Viva_Preparation.pdf"),
        (doc/"PROJECT_EXPLANATION.md","06_Project_Explanation.md"),
        (ROOT/"documentation/SETUP_INSTRUCTIONS.txt","07_Setup_Instructions.txt"),
        (OUTPUT/"test_report.txt","08_Test_Report.txt"),
        (OUTPUT/"evaluation.csv","09_Model_Evaluation.csv"),
        (doc/"figures/live_qr.png","10_Live_App_QR_Code.png")]:
        target=dest/name
        if not target.is_file() or not filecmp.cmp(src,target,shallow=False):
            shutil.copyfile(src,target)
    files=[ROOT/f for f in ["app.py","README.md","PROGRESS.md","TASKS.md","HANDOFF.md","requirements.txt","requirements-win312.lock",
           ".env.example",".gitignore","pytest.ini","setup.bat","run.bat",".streamlit/config.toml","cloud/app.py","cloud/requirements.txt",
           "data/ml-latest-small.zip","data/MovieLens-README.txt","notebooks/movie_recommendation.ipynb",
           "documentation/VIVA_PREPARATION.md","documentation/PROJECT_EXPLANATION.md","documentation/SETUP_INSTRUCTIONS.txt"]]
    for pattern in ["src/*.py","scripts/*.py","scripts/*.ps1","scripts/*.cjs","tests/*.py","assets/styles/*.css",
                    "assets/images/*.jpg","assets/images/tmdb.svg","documentation/figures/*.png","documentation/screenshots/*.png"]:
        files.extend(ROOT.glob(pattern))
    # Publish only the reviewed evidence files. Private service caches and logs
    # never join the release merely because someone puts them in outputs/.
    files.extend(OUTPUT / name for name in (
        "dataset.json","selection.json","validation.json","validation.csv","evaluation.json","evaluation.csv",
        "pytest.txt","pytest_cases.txt","browser_tests.txt","browser_fixture.txt","test_report.txt"))
    # Keep the last usable ZIP until its replacement has been written and checked.
    with TemporaryDirectory(dir=dest) as staging:
        staged=Path(staging)/"03_Complete_Source_Code.zip"
        with ZipFile(staged,"w",compression=ZIP_DEFLATED,compresslevel=6) as archive:
            for f in sorted(set(files)):
                archive.write(f,"CINEVERSE-AI/"+f.relative_to(ROOT).as_posix())
        with ZipFile(staged) as archive:
            if archive.testzip() is not None:
                raise ValueError("Source archive integrity check failed.")
        os.replace(staged,dest/staged.name)
    print(f"Packaged {len(set(files))} source files in {dest.name}.")


if __name__=="__main__":
    main()

