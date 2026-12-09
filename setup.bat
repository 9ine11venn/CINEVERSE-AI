@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto verify
set "PY="
for %%V in (3.12 3.11) do (
    py -%%V -c "import sys" >nul 2>&1 && if not defined PY set "PY=py -%%V"
)
if not defined PY (
    python -c "import sys; sys.exit(sys.version_info[:2] not in [(3,11),(3,12)])" >nul 2>&1 && set "PY=python"
)
if not defined PY (
    echo Install 64-bit Python 3.11 or 3.12 from python.org, then run setup.bat again.
    exit /b 1
)
%PY% -m venv .venv || goto fail
:verify
set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import sys; print(sys.version); sys.exit(sys.version_info[:2] not in [(3,11),(3,12)])" || goto fail
set "LOCK="
"%PY%" -c "import sys; sys.exit(sys.version_info[:2] != (3,12))" && set "LOCK=-c requirements-win312.lock"
"%PY%" -m pip install -r requirements.txt %LOCK% || goto fail
"%PY%" -m scripts.download_data || goto fail
"%PY%" -m scripts.prepare_data || goto fail
"%PY%" -m scripts.train_model || goto fail
if not exist "outputs\selection.json" goto validation
if exist "outputs\validation.csv" goto finaltest
:validation
"%PY%" -m scripts.evaluate_model --phase validation || goto fail
:finaltest
if not exist "outputs\evaluation.csv" "%PY%" -m scripts.evaluate_model --phase test || goto fail
echo CINEVERSE is ready. Run run.bat.
exit /b 0
:fail
echo Setup stopped. Review the error above, correct it, then run setup.bat again.
exit /b 1

