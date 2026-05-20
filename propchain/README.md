# BhoomiScan — PropChain

BhoomiScan (PropChain) is an **AI-powered blockchain property title verification system for Indian real estate**. It processes sale deeds, detects litigation trails (court cases), scans encumbrances (mortgage/lien indicators), reconstructs family/heirship risks under the **Hindu Succession Act, 1956 (amended 2005)**, computes an ML risk score with explainability, and anchors a verification record to a blockchain (or demo-mode mock chain) with a QR-verifiable certificate.

## Prerequisites

- **Docker + Docker Compose**
- Optional for local (non-Docker) runs:
  - **Python 3.11**
  - **Node 18+** (this repo’s Dockerfile uses Node 22)
  - **Tesseract OCR** (v5.3 recommended) + language packs (eng, hin, kan, tam, tel)

## Quick start (Docker)

1. Create env file:

```bash
copy propchain\backend\.env.example propchain\backend\.env
```

2. Start everything:

```bash
cd propchain
docker-compose up --build
```

3. Open:
- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000/docs`

## Demo mode (offline, no API keys)

If `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, Polygon keys, or Neo4j are not configured, the backend automatically falls back to:
- `data/demo_cases/*.json` for clause flags + family-tree/heirship outcomes
- `data/mock_db/*.json` for eCourts and Karnataka property/encumbrance data
- `demo_mode` blockchain receipts (deterministic mock tx hash)

This means you can **run fully offline** and still get end-to-end results and a downloadable PDF report.

## Run locally in VS Code (Windows, no Docker)

There is a known dependency resolver conflict on Windows between `fastapi==0.111.0` (which pulls `fastapi-cli` requiring newer `typer`) and `spacy==3.7.4` (which pins older `typer`). Since BhoomiScan only uses spaCy for **sentence/clause splitting** (and has an internal fallback if spaCy is not present), the easiest local path is:

1. Create and activate venv:

```powershell
cd propchain\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

2. Install backend dependencies (without spaCy):

```powershell
python -m pip install -r requirements.windows-local.txt
```

If `IndicTransToolkit` fails to build on Windows (it may require **Microsoft C++ Build Tools**), use the no-build list:

```powershell
python -m pip install -r requirements.windows-no-build.txt
```

3. (Optional) Try installing spaCy separately:

```powershell
python -m pip install spacy==3.7.4 --no-deps
```

4. Run backend in no-Docker demo mode:

```powershell
$env:DEMO_INMEM_DB="1"
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Then open `http://localhost:8000/docs`.

**Celery / Redis (optional for local demo):** If Redis is not running, `POST /api/verify/...` cannot enqueue Celery; the backend still returns immediately and runs the same pipeline in a **FastAPI background task** so the UI does not hit a 60s client timeout.

5. Run the frontend (separate terminal):

```powershell
cd propchain\frontend
npm install
npm run dev
```

Open `http://localhost:3000`.

### Vite `/api` proxy (fixes “Request failed with status code 500” in the UI)

The Vite dev server proxies browser calls like `/api/upload` to a backend URL. For **local** development it should point at your FastAPI process on the host:

- Default: `http://127.0.0.1:8000` (also set in `propchain/frontend/.env.development`)
- Docker Compose frontend service sets: `VITE_API_PROXY_TARGET=http://backend:8000`

If you change proxy settings, **restart** `npm run dev` (Vite reads env/config at startup).

## Training the ML risk model

The repo ships with `data/training/risk_training_data.csv` (200 rows). To train and save the model:

```bash
cd propchain/backend
python -m risk_score.train
```

This saves:
- `backend/risk_score/propchain_risk_model.pkl`
- `backend/risk_score/label_encoder.pkl`

If these files are missing, the backend uses an offline heuristic fallback.

## Deploy the blockchain contract (optional)

Contract: `propchain/blockchain/contracts/PropChainRegistry.sol`

Steps:

```bash
cd propchain/blockchain
npm install
npx hardhat run scripts/deploy.js --network amoy
```

Set `CONTRACT_ADDRESS` and `POLYGON_PRIVATE_KEY` in `propchain/backend/.env`. Use Amoy test MATIC from a public faucet; Mumbai and `mumbai.polygonscan.com` are no longer available.

## The 5 demo cases

- **case_01_clean**: Ramesh Gowda, Survey 124/3, Bengaluru — clean title, **LOW ~12**
- **case_02_litigation**: Venkatesh Murthy, Survey 48/2A, Bengaluru — active civil suit + injunction, **HIGH ~81**
- **case_03_mortgage**: Lakshmi Devi, Survey 78/1, Mysuru — SBI mortgage undischarged, **HIGH ~74**
- **case_04_heirship**: Suresh Kumar, Survey 33/4B, Tumakuru — daughter share dispute / missing consent, **HIGH ~78**
- **case_05_undervaluation**: Anand Reddy, Survey 56/7, Dharwad — undervaluation + EC gaps, **MEDIUM ~54**

## API endpoints

| Method | Path | Description |
|---|---|---|
| POST | `/api/upload` | Upload deed + supporting PDFs and run OCR/NLP extraction |
| POST | `/api/verify/{document_id}` | Start verification pipeline (Celery) |
| GET | `/api/status/{verification_id}` | Module-by-module progress + percent complete |
| GET | `/api/results/{verification_id}` | Full results (202 if still processing) |
| GET | `/api/report/{verification_id}` | Download PDF report |
| GET | `/api/verify-qr/{tx_hash}` | Public verification lookup by tx hash |

