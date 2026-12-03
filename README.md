# MedAI — End-Semester Source Package

This folder contains the submitted MedAI React/Vite frontend and FastAPI backend.

## Package layout
- `backend/` — FastAPI application, routes, services, utilities, model artifacts and tests.
- `frontend-2/` — React 19 + Vite application.
- `MedAI_Software_Architecture.png` — supplied architecture diagram.

## Prerequisites
- Python 3.10 or later
- Node.js and npm (use a version compatible with the supplied Vite lockfile)
- Tesseract OCR for image OCR features
- Required service credentials as applicable: Groq, Pinecone, Tavily and Clerk

## Backend setup
From this directory:

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install pytest  # required to run the supplied test suite
cp .env.example .env
```

Edit `backend/.env` locally and provide the credentials required by the feature you are running. Never commit or submit a real `.env` file. The supplied `.env.example` is a template and does not contain secrets.

Start the API from `backend/`:

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

API root: `http://127.0.0.1:8000/`  
Health check: `http://127.0.0.1:8000/health`  
Swagger UI: `http://127.0.0.1:8000/docs`

## Frontend setup
Open a second terminal and run:

```bash
cd frontend-2
npm ci
```

Create `frontend-2/.env` from `.env.example` and set:
- `VITE_API_URL=http://127.0.0.1:8000`
- `VITE_CLERK_PUBLISHABLE_KEY` to the project's Clerk publishable key, if Clerk authentication is enabled.

Start the frontend:

```bash
npm run dev
```

Vite prints the local development URL in the terminal (normally `http://localhost:5173`).

## Run the supplied automated tests
From the `backend/` directory with the backend dependencies installed:

```bash
python -m pytest test_medai.py -v
```

To save fresh evidence for submission:

```bash
python -m pytest test_medai.py -v --junitxml ../03_Testing/Evidence/pytest-results.xml 2>&1 | tee ../03_Testing/Evidence/pytest-run.log
```

The test suite mocks selected external LLM/service calls. A passing result validates the covered API contracts and utility logic, not clinical correctness or live third-party integration. The original report records 11 passing tests; rerun them against the exact final package and retain the newly generated log.

## Model and dataset notes
The trained DenseNet checkpoint, YOLO weights and evaluation metadata supplied with the project are retained where applicable. The large `backend/fracture_dataset/` training-image directory is omitted from this submission package because the supplied project checklist identifies it as unnecessary for inference. If a team member intends to retrain the model from scratch, the dataset must be supplied separately with appropriate rights and documentation.

## Configuration and troubleshooting
- Missing API credentials: check the feature's required variables in `backend/.env.example` and configure local `.env`.
- OCR failures: install Tesseract and ensure its executable is available on `PATH`.
- Frontend cannot reach API: verify `VITE_API_URL`, backend port and CORS configuration.
- Pinecone errors: verify API key, index name, cloud/region and embedding dimension configuration.
- LLM errors: verify Groq credentials, model availability and provider quota.

## Important limitations
MedAI is an educational prototype, not a medical device or a substitute for professional medical advice. The fracture classifier is an experimental artefact and, as stated in the original report, is not currently integrated into an API/UI inference flow. Review the final report for security, privacy, validation and persistence limitations.
