@echo off
setlocal
title RAG Dedektifi ajan
set "PROJE=%USERPROFILE%\Projeler\rag-dedektifi"
if not exist "%PROJE%\pyproject.toml" (
  echo HATA: %PROJE% klasoru bulunamadi.
  goto son
)
cd /d "%PROJE%"

echo Proje GitHub'dan guncelleniyor...
git pull --ff-only
if errorlevel 1 (
  echo HATA: Proje guncellenemedi. Bu pencerenin fotografini Claude'a gonder.
  goto son
)
if not exist "src\rag_dedektifi\agent.py" (
  echo HATA: Ajan kodu gelmedi. Bu pencerenin fotografini Claude'a gonder.
  goto son
)

if not exist results mkdir results
set "DURUM=%PROJE%\results\ajan-durumu.txt"
echo RAG Dedektifi ajan calismasi > "%DURUM%"
rem Arama modeli zaten bilgisayarda; internete bakmaya gerek yok.
set "HF_HUB_OFFLINE=1"

set "UV="
for /f "delims=" %%i in ('where uv 2^>nul') do if not defined UV set "UV=%%i"
if not defined UV if exist "%LOCALAPPDATA%\Microsoft\WinGet\Links\uv.exe" set "UV=%LOCALAPPDATA%\Microsoft\WinGet\Links\uv.exe"
if not defined UV if exist "%USERPROFILE%\.local\bin\uv.exe" set "UV=%USERPROFILE%\.local\bin\uv.exe"
if not defined UV (
  echo HATA: uv bulunamadi. Bu pencerenin fotografini Claude'a gonder.
  goto son
)

ollama list >nul 2>&1
if errorlevel 1 (
  echo HATA: Ollama calismiyor. Baslat menusunden Ollama uygulamasini ac, sonra tekrar dene.
  goto son
)

call :calistir gemma3:4b
call :calistir gemma4:e4b

echo === BITTI >> "%DURUM%"
echo.
echo BITTI. Claude'a "bitti" yaz.

:son
echo.
pause
exit /b

:calistir
echo.
echo ==================================================
echo Ajan %1 ile calisiyor. En cok 25 tur surer, kapatma.
echo ==================================================
echo === %1 basladi %TIME% >> "%DURUM%"
"%UV%" run rag-dedektifi agent --llm %1 2>> "%DURUM%"
if errorlevel 1 (
  echo HATA: %1 tamamlanamadi. Ayrinti results\ajan-durumu.txt dosyasinda.
  echo === %1 HATA >> "%DURUM%"
) else (
  echo === %1 tamam >> "%DURUM%"
)
echo === %1 bitti %TIME% >> "%DURUM%"
ollama ps >> "%DURUM%" 2>&1
ollama stop %1 >nul 2>&1
exit /b
