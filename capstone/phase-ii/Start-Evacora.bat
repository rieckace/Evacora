@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Creating Python virtual environment and installing dependencies...
  py -3.12 -m venv .venv || goto error
  ".venv\Scripts\python.exe" -m pip install -r backend\requirements.txt || goto error
)
if not exist "frontend\dist\index.html" (
  echo Frontend build missing. Run npm ci and npm run build in frontend.
  goto error
)
echo Open http://127.0.0.1:8000 after Uvicorn starts.
echo SQLite is the default local database. Use Docker Compose for PostgreSQL.
cd backend
"..\.venv\Scripts\python.exe" -m uvicorn evacora.api:app --host 127.0.0.1 --port 8000
pause
exit /b
:error
echo Setup failed. Read README.md for prerequisites and troubleshooting.
pause
exit /b 1
