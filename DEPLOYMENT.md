# NEXAURA — Cloud Deployment Guide

This guide covers deploying **NEXAURA Enterprise IT Support Copilot** across:
- **MongoDB Atlas** (managed cloud database)
- **Render** (FastAPI + LangGraph + ChromaDB backend)
- **Vercel** (React + Vite + TypeScript frontend)

---

## 1. Completed Code & Configuration Readiness

The repository is already configured for cloud deployment:
- **MongoDB Atlas support (`backend/requirements.txt`, `backend/app/core/database.py`):**
  - `pymongo[srv]==4.12.0` (with `dnspython` for `mongodb+srv://`) and `certifi` for Atlas TLS certificate verification.
  - Database failure handling returns structured `503 DATABASE_UNAVAILABLE` responses without leaking credentials, and `GET /api/health` reports `"status": "ok" | "degraded"` and `"mongodb": "connected" | "unavailable"`.
  - Log redaction (`backend/app/core/logging.py`) masks credentials inside `mongodb://` and `mongodb+srv://` URIs.
- **Render backend support (`render.yaml`, `backend/app/core/config.py`, `backend/app/main.py`):**
  - Production startup command binds to `0.0.0.0` using Render's `$PORT`: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
  - When `APP_ENV=production`, startup fails fast if `JWT_SECRET_KEY` or `MONGODB_URI` uses placeholder or localhost values. Demo login hints (`/api/auth/demo-accounts`) and reveal endpoints are always disabled (`404`) in production, and any legacy unconfigured demo accounts are rotated so old demo credentials never work on the live site.
  - `CORS_ORIGINS` trims whitespace and trailing slashes to match exact browser origins.
- **Vercel frontend support (`frontend/vercel.json`, `frontend/src/services/api.ts`, `frontend/.env.example`):**
  - All API requests and document downloads resolve against `VITE_API_BASE_URL` when set, while keeping `/api` proxy support for local development.
  - Production builds do not query `/api/auth/demo-accounts`.
- **ChromaDB & document persistence (`backend/app/rag/store.py`, `backend/app/api/documents.py`):**
  - MongoDB Atlas stores relational/document metadata (`users`, `conversations`, `tickets`, `approvals`, `documents`, `audit_events`) and does **not** replace ChromaDB.
  - Uploaded files are written to `UPLOAD_STORAGE_DIR` and indexed into `CHROMA_PERSIST_DIR`, with optional MongoDB GridFS backup (`ENABLE_GRIDFS_BACKUP=true`) and automatic startup reconciliation (`reconcile_chroma_from_storage`) for ephemeral disks.

---

## 2. Manual Step 1 — MongoDB Atlas Setup

> **Requires your MongoDB Atlas account.**

1. Sign in to [MongoDB Atlas](https://cloud.mongodb.com) and open **Cluster0**.
2. **Create a Database User:**
   - Go to **Security → Database Access → Add New Database User**.
   - Choose **Password** authentication.
   - Enter a username (e.g., `nexaura_app`) and a strong password (store it securely; avoid special characters like `@`, `:`, `/` unless URL-encoded).
   - Under **Database User Privileges**, grant **Read and write to any database** (or scope to `nexaura_copilot`).
3. **Configure Network Access:**
   - Go to **Security → Network Access → Add IP Address**.
   - Because Render free/standard web services use dynamic outbound IPs unless static outbound IPs are enabled, either add your Render service's static outbound IP range (on paid Render plans) or select **Allow Access from Anywhere (`0.0.0.0/0`)** and restrict further once static IPs are configured.
4. **Obtain the Python Driver Connection String:**
   - Go to **Deployment → Database → Connect → Drivers**.
   - Select **Python** (`3.12+` / `pymongo`).
   - Copy the `mongodb+srv://...` connection string and replace `<password>` with your database user's password:
     ```text
     mongodb+srv://<username>:<password>@<cluster-host>.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0
     ```
   - Keep `MONGODB_DB_NAME=nexaura_copilot`.

---

## 3. Manual Step 2 — Render Backend Deployment

> **Requires your Render account.**

1. Push your repository to GitHub (`https://github.com/vanshika-a34/Nexaura`).
2. In the [Render Dashboard](https://dashboard.render.com), either:
   - Click **New + → Blueprint** and select the repository (auto-reads `render.yaml`), **or**
   - Click **New + → Web Service**, connect the GitHub repository, and configure:
     - **Root Directory:** `backend`
     - **Runtime:** `Python 3`
     - **Build Command:** `pip install -r requirements.txt`
     - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
     - **Health Check Path:** `/api/health`
3. **Set Required Environment Variables on Render:**

| Variable | Value (Use Placeholders / Your Values) | Notes |
|---|---|---|
| `APP_ENV` | `production` | Enables production security checks & forces demo hints/reveal to `404` |
| `MONGODB_URI` | `your_mongodb_atlas_connection_string` | Secret — paste Atlas `mongodb+srv://...` URI |
| `MONGODB_DB_NAME` | `nexaura_copilot` | Target MongoDB database |
| `JWT_SECRET_KEY` | `<strong-random-32+-char-secret>` | Secret — generate via Render or `openssl rand -hex 32` |
| `CORS_ORIGINS` | `https://<your-vercel-domain>.vercel.app` | Exact Vercel URL (update after Vercel deploy if needed) |
| `ALLOW_DEMO_LOGIN_HINTS` | `false` | Always keep `false` in production |
| `SEED_DEMO_USERS` | `false` | Always keep `false` in production (use issued ID numbers instead) |
| `SUPER_ADMIN_EMAIL` / `SUPER_ADMIN_PASSWORD` / `SUPER_ADMIN_ID` | `<your-email>` / `<strong-password>` / `SA-123456` | Provisions initial Super Admin at startup only if none exists |
| `SEED_SAMPLE_KB` | `true` | Seeds sample IT runbooks into shared knowledge |
| `ENABLE_GRIDFS_BACKUP` | `true` | Backs up uploaded documents in MongoDB GridFS |
| `LLM_PROVIDER` | `gemini` | Primary LLM provider (`gemini-3.8-flash`) |
| `EMBEDDING_PROVIDER` | `gemini` | Hybrid semantic + BM25 (`gemini-embedding-2`) |
| `GEMINI_API_KEY` | `<your-gemini-api-key>` | Required for live Gemini chat, embeddings, rerank, and screenshot OCR |
| `SLA_P1_RESPONSE_MINUTES` .. `SLA_P4_RESOLUTION_MINUTES` | `15`, `240`, `60`, `480`, `240`, `4320`, `1440`, `7200` | Configurable SLA response & resolution deadlines |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASSWORD` / `SMTP_FROM` | `<optional>` | Optional non-blocking SMTP email notifications |

4. Deploy and copy your live Render backend URL (e.g. `https://<your-service>.onrender.com`).

---

## 4. Manual Step 3 — Vercel Frontend Deployment

> **Requires your Vercel account.**

1. Open [Vercel Dashboard](https://vercel.com/new) and import `https://github.com/vanshika-a34/Nexaura`.
2. Configure the project settings:
   - **Root Directory:** `frontend`
   - **Framework Preset:** `Vite`
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
3. Add the environment variable:
   - `VITE_API_BASE_URL` = `https://<your-render-backend>.onrender.com` (no trailing slash)
   - `VITE_ENABLE_DEMO_HINTS` = `false`
4. Click **Deploy** and copy the resulting Vercel origin (e.g. `https://<your-app>.vercel.app`).
5. **Update Render `CORS_ORIGINS`:** Set `CORS_ORIGINS` on Render to your exact Vercel URL (`https://<your-app>.vercel.app`, comma-separated if adding a custom domain) and trigger a manual deploy / restart on Render so CORS headers match.

---

## 5. ChromaDB & Persistent Storage Strategy

- **What needs persistence:**
  - `CHROMA_PERSIST_DIR` (`./backend/data/chroma_db`): ChromaDB SQLite + HNSW vector index (`nexaura_knowledge` collection).
  - `UPLOAD_STORAGE_DIR` (`./backend/data/uploads`): Raw uploaded PDF/DOCX/TXT/MD files served by `/api/documents/{id}/download`.
- **Strategy implemented in NEXAURA:**
  1. **Recommended for production (Paid Render plan):** Attach a Render Persistent Disk mounted at `/var/data` and set:
     - `CHROMA_PERSIST_DIR=/var/data/chroma_db`
     - `UPLOAD_STORAGE_DIR=/var/data/uploads`
     No extra cloud credentials are needed.
  2. **Ephemeral-disk resilience (Render Free tier fallback):** With `ENABLE_GRIDFS_BACKUP=true`, uploaded documents are also backed up in MongoDB Atlas GridFS (`fs.files` / `fs.chunks` inside `nexaura_copilot`). On startup, `reconcile_chroma_from_storage()` automatically re-indexes any documents missing from ChromaDB, and `/api/documents/{id}/download` restores missing local files from GridFS.
  - **Limitation:** Re-indexing on ephemeral container restarts adds startup latency proportional to the number/size of uploaded documents, and MongoDB GridFS stores up to your Atlas storage quota (512 MB on M0 free tier). For large document volumes, attach a Render Persistent Disk or migrate raw file storage to S3/Cloudflare R2.

---

## 6. Post-Deployment Verification Checklist

1. `GET https://<render-backend>/api/health` → HTTP `200`, `"status": "ok"`, `"mongodb": "connected"`, `"vector_store": "ready"`.
2. `GET https://<render-backend>/api/auth/demo-accounts` → HTTP `404` (confirms dev hints are disabled).
3. Open `https://<vercel-frontend>` → Create an account via **Sign Up** (`POST /api/auth/signup`), sign in (`POST /api/auth/login`), verify session restore (`GET /api/auth/me`).
4. Verify Swagger UI at `https://<render-backend>/docs`.
5. Create a conversation, send a troubleshooting message, test private file upload + download, and verify ticket creation in **My Tickets**.
