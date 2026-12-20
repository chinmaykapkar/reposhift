@echo off
setlocal
cd /d "%~dp0"
set "TEMP=%CD%\.local\tmp"
set "TMP=%TEMP%"
set "UV_CACHE_DIR=%CD%\.local\cache"
set "UV_PYTHON_INSTALL_DIR=%CD%\.local\python"
set "UV_PYTHON_BIN_DIR=%CD%\.local\bin"
set "UV_NO_CONFIG=1"
set "UV_MANAGED_PYTHON=1"
set "UV_DEFAULT_INDEX=https://pypi.org/simple"
set "UV_PROJECT_ENVIRONMENT=%CD%\.venv"
set "PYTHONNOUSERSITE=1"
".local\bin\uv.exe" %*
exit /b %errorlevel%
