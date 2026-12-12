# ExportIQ

ExportIQ is a full-stack buyer discovery and export outreach platform.

> **Local demonstration only:** The API does not currently have authentication or authorization. Run it only on a trusted local machine, keep it bound to `127.0.0.1`, and do not expose it to a LAN, tunnel, reverse proxy, cloud host, or public deployment.

## Project structure

```text
Dashboard/
|- src/                     # React + TypeScript frontend
|- backend/
|  |- core/                 # Settings and SQLAlchemy database session
|  |- models/               # ORM entities and relationships
|  |- schemas/              # Pydantic request/response models
|  |- services/             # Lead validation and persistence logic
|  |- routes/               # FastAPI endpoint modules
|  |- alembic/              # PostgreSQL migrations
|  |- tests/                # API integration tests
|  |- main.py               # FastAPI application
|- package.json
```

## Frontend development

```powershell
Set-Location D:\Dashboard
npm install
npm run dev
```

Frontend runs at `http://localhost:5173`.

## Backend development

```powershell
Set-Location D:\Dashboard\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Set `DATABASE_URL` and any required integration settings in `backend/.env`. `DATABASE_URL` must be explicitly configured; a missing or blank value produces a clear startup error. The example keeps it blank intentionally. Do not replace an existing `.env` file.

Run migrations from the backend directory only when intentionally applying them:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
```

Start the backend from the repository root in a separate PowerShell terminal:

```powershell
Set-Location D:\Dashboard
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

To enable AI classification, set `GEMINI_API_KEY` and optionally `GEMINI_MODEL` in `backend/.env`. Create the key in Google AI Studio or Google Cloud, restrict it to the Gemini API, and never expose it through a `VITE_*` variable.

### Gmail OAuth setup

1. In Google Cloud, create or select a project and enable the Gmail API.
2. Configure an OAuth consent screen and add the application owner/test users while the app is in testing.
3. Create a Web application OAuth client.
4. Add `http://localhost:8000/api/gmail/oauth/callback` as an authorized redirect URI.
5. Configure `backend/.env`:

```env
GMAIL_CLIENT_ID=your_client_id
GMAIL_CLIENT_SECRET=your_client_secret
GMAIL_REDIRECT_URI=http://localhost:8000/api/gmail/oauth/callback
GMAIL_TOKEN_ENCRYPTION_KEY=your_fernet_key
GMAIL_FRONTEND_URL=http://localhost:5173
```

Generate a Fernet key with:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

The application requests only `https://www.googleapis.com/auth/gmail.send`. Access and refresh tokens are encrypted at rest, OAuth state is validated and expires after ten minutes, and the React application receives no credentials or tokens. The live Gmail flow has not been verified with a real authorized account; automated tests use mocked Gmail responses.

The API runs at `http://127.0.0.1:8000`; OpenAPI documentation is available at `/docs`.

### Google Places setup

1. In Google Cloud, create or select a project and enable **Places API (New)**.
2. Create a restricted API key and allow only the Places API.
3. Add the key to `backend/.env` as `GOOGLE_PLACES_API_KEY`.
4. Configure billing and quota alerts in the Google Cloud project.
5. Restrict the key by server IP where possible. Never expose it through `VITE_*` variables or commit it.

ExportIQ uses the official Places Text Search endpoint and requests only the fields shown in the discovery table. Google attribution is displayed in the results. Retain Place data only according to the applicable Google Places policies and your organization's data-retention requirements; the application stores a Place ID, selected business details, and discovery timestamps for lead management.

Run both applications in separate terminals from the repository root:

```powershell
Set-Location D:\Dashboard
npm run dev
```

```powershell
Set-Location D:\Dashboard
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

## Database schema

- `lead_sources`: reusable discovery sources.
- `leads`: buyer details, normalized email, validation state, source, and active status.
- `ai_classifications`: one AI classification per lead.
- `email_campaigns`: subject, body, catalogue, and campaign status.
- `email_history`: delivery results and follow-up metadata per lead.

Normalized email addresses have a database uniqueness constraint. The lead service also rejects duplicate emails before inserting, and database constraints provide race-safe protection.

## API endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Verify the API and database connection |
| GET | `/api/leads` | List, search, filter, and paginate leads |
| POST | `/api/leads` | Create a validated lead |
| GET | `/api/leads/{id}` | Retrieve a lead |
| PUT | `/api/leads/{id}` | Update a lead |
| DELETE | `/api/leads/{id}` | Delete a lead |
| GET | `/api/dashboard/stats` | Return database-derived dashboard totals |
| POST | `/api/discovery/search` | Search Google Places using a product and location |
| POST | `/api/discovery/leads` | Save one discovered business as a lead |
| POST | `/api/discovery/leads/bulk` | Save selected businesses and report duplicates |
| POST | `/api/discovery/import-csv` | Import a UTF-8 CSV buyer list |
| GET | `/api/classifications` | List and filter persisted classifications |
| POST | `/api/classifications/leads/{id}` | Classify or reuse a lead classification |
| POST | `/api/classifications/bulk` | Classify selected leads in bulk |
| GET | `/api/classifications/leads/{id}` | Retrieve a lead classification |
| GET | `/api/campaigns` | List and filter outreach campaigns |
| POST | `/api/campaigns` | Create a campaign and associate leads |
| GET | `/api/campaigns/{id}` | Retrieve campaign details |
| PUT | `/api/campaigns/{id}` | Update campaign details, status, or leads |
| DELETE | `/api/campaigns/{id}` | Delete a safe campaign |
| GET | `/api/campaigns/{id}/drafts` | Retrieve campaign drafts |
| POST | `/api/campaigns/{id}/drafts` | Generate one AI draft |
| POST | `/api/campaigns/{id}/drafts/bulk` | Generate multiple AI drafts |
| GET | `/api/campaigns/drafts/{id}` | Retrieve one draft |
| PUT | `/api/campaigns/drafts/{id}` | Edit a draft and revoke approval |
| POST | `/api/campaigns/drafts/{id}/regenerate` | Regenerate a draft |
| POST | `/api/campaigns/drafts/{id}/approve` | Approve a draft |
| POST | `/api/campaigns/drafts/{id}/revoke` | Revoke draft approval |
| GET | `/api/gmail/status` | Return safe Gmail connection status |
| POST | `/api/gmail/oauth/start` | Create a server-side OAuth state and authorization URL |
| GET | `/api/gmail/oauth/callback` | Exchange an authorized code and redirect to the frontend |
| DELETE | `/api/gmail` | Disconnect the Gmail integration |
| GET | `/api/campaigns/{campaign_id}/drafts/{draft_id}/preview` | Preview a sendable approved draft |
| POST | `/api/campaigns/{campaign_id}/drafts/{draft_id}/send` | Send one approved draft explicitly |
| POST | `/api/campaigns/{campaign_id}/drafts/send/bulk` | Send selected approved drafts individually |
| GET | `/api/campaigns/email-history` | List Gmail send attempts and outcomes |

## Validation

```powershell
Set-Location D:\Dashboard
npm run lint
npm test
npm run build
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -q
```
