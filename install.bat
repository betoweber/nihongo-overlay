@echo off
rem Finds Python, or offers to install it, then runs install.py.
setlocal
set "HERE=%~dp0"
py -3 -c "" >nul 2>nul && (set PY=py -3& goto run)
python -c "" >nul 2>nul && (set PY=python& goto run)
echo Yomibento needs Python, a free program from python.org.
where winget >nul 2>nul || goto byhand
choice /m "Install Python 3.13 now"
if errorlevel 2 goto byhand
winget install -e --id Python.Python.3.13 --scope user --accept-source-agreements --accept-package-agreements
set PY="%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if exist %PY% goto run
:byhand
echo Install Python 3.13 from https://www.python.org/downloads/ and open this file again.
pause
exit /b 1
:run
%PY% "%HERE%install.py" %*
set CODE=%errorlevel%
pause
exit /b %CODE%
