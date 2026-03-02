@echo off
title TATA MOTORS - SDC SYSTEM LAUNCHER

echo =====================================
echo   TATA MOTORS - SDC SYSTEM LAUNCHER
echo =====================================
echo.

REM Always anchor to this file location
cd /d "%~dp0"

REM -------------------------------------
REM 1. INTERN ALLOCATION (STREAMLIT)
REM -------------------------------------
echo Starting Intern Allocation System...
pushd projects\intern_allocation\intern_allocation-main
start cmd /k "python -m pip install -r requirements.txt && python -m streamlit run app.py --server.address 0.0.0.0 --server.port 9001"
popd

REM -------------------------------------
REM 2. TRAINING MANAGEMENT (DJANGO)
REM -------------------------------------
echo Starting Training Management System...
pushd projects\training_management\skilledge-main\skilledge-main\training_mgmt
start cmd /k "if exist venv\Scripts\python.exe (venv\Scripts\python.exe -m pip install django && venv\Scripts\python.exe manage.py runserver 0.0.0.0:9002) else (python -m pip install django && python manage.py runserver 0.0.0.0:9002)"
popd

REM -------------------------------------
REM 3. LIVEBOARD (FLASK)
REM -------------------------------------
echo Starting Liveboard...
pushd projects\LiveBoard
start cmd /k "python -m pip install -r requirements.txt && set PORT=9003&& python app.py"
popd

REM -------------------------------------
REM 4. SDC MAIN DASHBOARD (NODE)
REM -------------------------------------
echo Starting SDC Main Dashboard...
pushd ..
start cmd /k "npm run dev"
popd

echo.
echo =====================================
echo   ALL SDC SYSTEMS LAUNCHED
echo =====================================
echo.
echo Dashboard: http://localhost:9000
echo Intern Allocation: http://localhost:9001
echo Training Mgmt: http://localhost:9002
echo Liveboard: http://localhost:9003
echo.
pause
