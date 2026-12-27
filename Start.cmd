@echo off
cd /d "%~dp0"
set "MODEL=qwen2.5:1.5b"
set "EMBED_MODEL=nomic-embed-text"
set "OLLAMA_URL=http://127.0.0.1:11434"
set "OLLAMA_HOST=127.0.0.1:11434"
set "CHUNK_WORDS=200"
set "OVERLAP=40"
ollama list || goto error
if not exist .venv\Scripts\python.exe py -m venv .venv
set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import numpy, requests, pypdf, psutil" 2>nul || "%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto error
ollama show %MODEL% >nul 2>&1 || ollama pull %MODEL%
if errorlevel 1 goto error
ollama show %EMBED_MODEL% >nul 2>&1 || ollama pull %EMBED_MODEL%
if errorlevel 1 goto error
if not exist index_c200_o40.json goto build
if exist index_c200_o40.npy goto launch
:build
"%PY%" rag.py ingest doc.pdf
if errorlevel 1 goto error
:launch
"%PY%" campus.py
if errorlevel 1 goto error
exit /b 0
:error
echo Check Python, Ollama and the messages above. First setup requires internet.
pause
