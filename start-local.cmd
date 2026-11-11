@echo off
setlocal
pushd "%~dp0"
set "PSB_PYTHON=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if exist "%PSB_PYTHON%" (
  "%PSB_PYTHON%" server.py --mode offline
) else (
  py -3 server.py --mode offline
)
popd
pause
