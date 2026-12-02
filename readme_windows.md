# Running Barney on Windows

These commands use PowerShell. Replace `C:\path\to\Barney` with your clone's actual path. Install Python 3.12 or later, Node.js 18 or later, and WSL with a Linux distribution first.

## One-time setup

Install the Python dependencies and create a Windows virtual environment:

```powershell
cd C:\path\to\Barney\barney_v2
py -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt duckduckgo-search
```

Install the frontend dependencies:

```powershell
cd C:\path\to\Barney\barneyUI
npm install
```

Install Redis inside your WSL Ubuntu distribution:

```powershell
wsl sudo apt update
wsl sudo apt install redis-server
```

Generate a vault key and copy the output:

```powershell
cd C:\path\to\Barney\barney_v2
.\venv\Scripts\python.exe -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Create a `.env` file at the repository root, `C:\path\to\Barney\.env`, with the following contents. Replace the placeholders with your Groq API key and the generated vault key. Keep this file private.

```env
GROQ_API_KEY=your_groq_api_key
VAULT_KEY=your_generated_vault_key
```

The locally configured version uses `openai/gpt-oss-120b` and `openai/gpt-oss-20b`. A fresh GitHub clone may still specify older Llama models that your Groq account cannot access; use the updated `barney_v2/core/models.py` and `barney_v2/core/llm.py` from the configured clone, or update the model names in those files to models available to your Groq account. Copy the source files only, not the Mac virtual environment or `.env` file.

## Start Barney

Open four PowerShell windows and run one block in each. Start Redis first.

**1. Redis**

```powershell
wsl redis-server
```

**2. API**

```powershell
cd C:\path\to\Barney\barney_v2
.\venv\Scripts\python.exe -m uvicorn api_server:app --host 127.0.0.1 --port 8000
```

**3. Worker**

```powershell
cd C:\path\to\Barney\barney_v2
.\venv\Scripts\python.exe -u worker.py
```

**4. Frontend**

```powershell
cd C:\path\to\Barney\barneyUI
$env:VITE_API_BASE="http://localhost:8000"
npm run dev -- --host 127.0.0.1
```

Open http://localhost:3000. To stop Barney, press Ctrl+C in each window. The app requires a Groq API key; the current code does not support Ollama.
