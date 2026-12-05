@echo off
setlocal
set "missing=0"
where.exe /q uv.exe
if errorlevel 1 (
    echo Missing uv. Run: winget install --id astral-sh.uv --exact 1>&2
    set "missing=1"
)
for %%T in (ffmpeg ffprobe) do (
    where.exe /q %%T.exe
    if errorlevel 1 (
        echo Missing %%T. Run: winget install --id Gyan.FFmpeg --exact 1>&2
        set "missing=1"
    )
)
if "%missing%"=="1" (
    echo After installation, reopen the terminal or restart the assistant. 1>&2
    exit /b 1
)
echo Found uv, ffmpeg and ffprobe. Only the GreenVideo backend also needs Google Chrome.
exit /b 0
