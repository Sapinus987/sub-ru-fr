@echo off
title Installation RU-FR Sous-titres Twitch
echo.
echo  ============================================
echo   RU ^> FR  --  Installation automatique
echo  ============================================
echo.

:: Verifier Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] Python n'est pas installe.
    echo Telecharge Python 3.10+ sur https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [1/5] Creation de l'environnement virtuel...
python -m venv env
call env\Scripts\activate.bat

echo [2/5] Mise a jour de pip...
python -m pip install --upgrade pip --quiet

echo [3/5] Installation des dependances Python...
pip install faster-whisper streamlink transformers sentencepiece sacremoses PyQt5 numpy --quiet
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118 --quiet
pip install nvidia-cublas-cu12 nvidia-cudnn-cu12 --quiet

echo [4/5] Telechargement de ffmpeg...
powershell -Command "Invoke-WebRequest -Uri 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip' -OutFile 'ffmpeg.zip'"
powershell -Command "Expand-Archive -Path 'ffmpeg.zip' -DestinationPath 'ffmpeg_tmp' -Force"
if not exist ffmpeg mkdir ffmpeg
powershell -Command "Get-ChildItem 'ffmpeg_tmp' -Recurse -Filter 'ffmpeg.exe' | Copy-Item -Destination 'ffmpeg\bin\' -Force" >nul 2>&1
powershell -Command "$src = (Get-ChildItem 'ffmpeg_tmp' -Directory | Select-Object -First 1).FullName; Copy-Item -Path $src\* -Destination 'ffmpeg' -Recurse -Force"
rmdir /s /q ffmpeg_tmp
del ffmpeg.zip

echo [5/5] Installation terminee.
echo.
echo  ============================================
echo   Tout est pret. Lance lancer.bat pour
echo   demarrer l'application.
echo  ============================================
echo.
pause
