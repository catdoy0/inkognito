@echo off

start "INKognito Frontend" cmd /K ""%~dp0frontend\dev.bat""
start "INKognito Backend" cmd /K ""%~dp0backend\dev.bat""
