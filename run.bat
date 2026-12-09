@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\activate.bat" goto missing
call ".venv\Scripts\activate.bat"
for %%F in (app.py models\cineverse.joblib assets\styles\cinema.css data\processed\catalogue.csv data\raw\ml-latest-small\ratings.csv data\raw\ml-latest-small\movies.csv data\raw\ml-latest-small\tags.csv data\raw\ml-latest-small\links.csv outputs\selection.json outputs\validation.csv outputs\evaluation.csv) do if not exist "%%F" goto missing
echo Open the local URL printed by Streamlit in your browser.
python -m streamlit run app.py --server.address 127.0.0.1
exit /b %errorlevel%
:missing
echo Required project files are missing. Run setup.bat first.
exit /b 1

