# AegisGate Deployment Guide

AegisGate can run locally for development, as a single Docker container serving both UI and API, or deployed directly to cloud platforms (**Render**, **Railway**, **Google Cloud Run**).

---

## 1. Push to GitHub

Repository: `https://github.com/ayush05-24/AegisGate.git`

```bash
git init
git branch -M main
git remote add origin https://github.com/ayush05-24/AegisGate.git
git add .
git commit -m "feat: AegisGate runtime firewall, shadow sandbox, 8 scenarios, and docs"
git push -u origin main
```

---

## 2. Production Docker Deployment (Single Container)

The root [Dockerfile](../Dockerfile) builds `frontend/dist` with Node 22 and packages the FastAPI + LightGBM backend (`python:3.13-slim` + `libgomp1`) serving both the React SPA and `/api/*` + `/ws/telemetry` on port `8000` (or `${PORT}`).

```bash
# Using Docker Compose
docker compose up --build -d

# Or direct Docker build & run
docker build -t aegisgate:latest .
docker run -d -p 8000:8000 --name aegisgate aegisgate:latest
```

Open `http://localhost:8000` (health check: `GET /api/health`).

---

## 3. One-Click Cloud Deployment

### Option A — Render (Recommended Free/Instant HTTPS + WebSockets)
1. Push your repository to `https://github.com/ayush05-24/AegisGate.git`.
2. Open [dashboard.render.com](https://dashboard.render.com) → **New + → Blueprint** (or **Web Service**).
3. Connect the `AegisGate` GitHub repository — Render detects [render.yaml](../render.yaml) automatically (`runtime: docker`, `healthCheckPath: /api/health`).
4. Deploy and copy your live `https://<service>.onrender.com` URL into Slide 13 of the deck!

### Option B — Railway
1. Connect `ayush05-24/AegisGate` in Railway.
2. Railway automatically uses [railway.json](../railway.json) and [Dockerfile](../Dockerfile).
3. Optionally set `GEMINI_API_KEY` or `OPENAI_API_KEY` in Environment Variables if you want Live LLM mode enabled server-side.

### Option C — Google Cloud Run
```bash
gcloud run deploy aegisgate \
  --source . \
  --platform managed \
  --region asia-south1 \
  --allow-unauthenticated \
  --port 8000
```

---

## 4. Environment Variables

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `PORT` | `8000` | HTTP/WebSocket bind port inside container |
| `AEGIS_DB_PATH` | `backend/data/enterprise_prod.db` | SQLite database file path |
| `AEGIS_MODEL_PATH` | `backend/data/blast_radius_model.joblib` | Cached LightGBM model path |
| `AEGIS_FLIGHT_LOG_PATH` | `backend/data/flight_recorder.json` | Hash-chained audit log JSON path |
| `AEGIS_STATIC_DIR` | `frontend/dist` (or `/app/static`) | Built React SPA directory served by FastAPI |
| `GEMINI_API_KEY` | *(optional)* | Enables Gemini 4 Hydrogen live agent mode |
| `OPENAI_API_KEY` | *(optional)* | Enables OpenAI live agent mode |
