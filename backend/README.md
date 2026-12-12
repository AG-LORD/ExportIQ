# ExportIQ Backend

FastAPI and SQLAlchemy backend for ExportIQ.

> **Local demonstration only:** The API does not currently have authentication or authorization. Keep it bound to `127.0.0.1` on a trusted local machine. Do not expose it to a LAN, tunnel, reverse proxy, cloud host, or public deployment.

## Setup

```powershell
Set-Location D:\Dashboard\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Configure `DATABASE_URL` in `.env`; it is required and the example intentionally leaves it blank. An existing `.env` is not overwritten. To apply migrations, run from the backend directory:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
```

Start the API from the repository root in a separate PowerShell terminal:

```powershell
Set-Location D:\Dashboard
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Run tests:

```powershell
Set-Location D:\Dashboard
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -q
```
