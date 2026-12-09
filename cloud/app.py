"""Streamlit Community Cloud entry point. The desktop and hosted apps share the same UI."""
from pathlib import Path
import runpy
import sys

project = Path(__file__).resolve().parents[1]
if str(project) not in sys.path:
    sys.path.insert(0, str(project))
_ = runpy.run_path(str(project / "app.py"), init_globals={"CLOUD_DEPLOYMENT": True})
