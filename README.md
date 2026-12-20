# AI Lost Item Finder

A full-stack web application that helps people recover lost belongings by intelligently matching lost-item reports with found-item reports using **Sentence Transformers**, **Scikit-learn cosine similarity**, and a secure **administrator-verified ownership claim workflow**.

---

## Project Overview

When a user loses an item (for example, a *"Black leather wallet with a small red logo, lost near the college library"*) and another user reports finding an item (*"Dark brown leather wallet with a red symbol, discovered close to the library"*), the AI matching engine evaluates semantic meaning alongside category, colour, location, and date proximity, surfaces potential matches with transparent explanations, and notifies both users.

> **Important Security Principle:** AI similarity scores are discovery aids only—never proof of ownership. Claims must include private verification details and are never auto-approved; only an authorized administrator can review, approve, or reject claims.

---

## Features

### User Features
- Secure registration and login with **JWT** access tokens and **Argon2** password hashing.
- Personalized **User Dashboard** with report counts, match counts, resolved items, and recent activity.
- **Report Lost Items** and **Report Found Items** with optional validated image uploads and private identifying details (never exposed publicly).
- **Browse & Search** community reports with backend filtering (keyword search, category, location, date range, status), sorting, and pagination.
- **AI Potential Matches** view displaying similarity percentages, match classification, and human-readable matching reasons.
- Express interest in matches, submit private **Ownership Claims**, and receive real-time **In-App Notifications**.
- Edit or delete personal reports and update own profile (without ability to alter roles).

### Administrator (`DavidSamson`) Features
- **Admin Dashboard** protected on both frontend routes and backend endpoints (normal users receive HTTP `403`).
- Platform statistics (users, administrators, lost/found reports, matches, pending/approved/rejected claims).
- **Ownership Claim Review** queue: inspect private verification answers and approve or reject claims with review notes.
- **User Management**: view all registered users and suspend or reactivate accounts.
- **Report Moderation**: inspect, update, or remove lost and found reports.
- Trigger global AI matching runs across active reports.

---

## Technology Stack

- **Frontend:** React 18, Vite, React Router DOM, Axios, Lucide React, CSS3
- **Backend:** Python 3, FastAPI, Pydantic v2, Pydantic Settings, SQLAlchemy 2, Uvicorn
- **Database:** SQLite (`lost_and_found.db`) with foreign keys, indexes, and unique constraints
- **Authentication & Security:** PyJWT, `argon2-cffi` (Argon2), strict backend RBAC, magic-byte upload validation
- **AI Matching:** `sentence-transformers` (`all-MiniLM-L6-v2`), `scikit-learn` (`cosine_similarity`, plus TF-IDF cosine fallback if the transformer model is offline/unavailable)
- **API Docs:** FastAPI Swagger UI (`/docs`) and ReDoc (`/redoc`)
- **Testing:** `pytest` + FastAPI `TestClient`

---

## Folder Structure

```text
lost-found/
├── backend/
│   ├── app/
│   │   ├── core/
│   │   │   ├── config.py          # Environment settings & configurable AI weights
│   │   │   ├── dependencies.py    # JWT auth & require_admin RBAC guards
│   │   │   ├── init_admin.py      # Backend-only CLI admin initializer
│   │   │   └── security.py        # Argon2 password hashing & JWT helpers
│   │   ├── models/
│   │   │   ├── user.py            # users table
│   │   │   ├── item.py            # lost_items & found_items tables
│   │   │   ├── match.py           # matches table (unique lost+found constraint)
│   │   │   └── claim.py           # notifications & claims tables
│   │   ├── schemas/               # Pydantic v2 validation & response schemas
│   │   ├── routers/
│   │   │   ├── auth.py            # /api/auth/*
│   │   │   ├── lost_items.py      # /api/lost-items/*
│   │   │   ├── found_items.py     # /api/found-items/*
│   │   │   ├── matches.py         # /api/matches/*
│   │   │   ├── notifications.py   # /api/notifications/*
│   │   │   ├── claims.py          # /api/claims/*
│   │   │   └── admin.py           # /api/admin/* & /api/dashboard/summary
│   │   ├── services/
│   │   │   ├── matching_service.py      # AI semantic matching + TF-IDF fallback
│   │   │   └── notification_service.py  # In-app notification triggers
│   │   ├── utils/
│   │   │   ├── file_upload.py     # Image magic-byte, extension & size validation
│   │   │   └── item_query.py      # Shared query filtering, sorting & pagination
│   │   ├── uploads/               # Uploaded item images
│   │   ├── database.py            # SQLAlchemy engine & SQLite foreign-key pragma
│   │   └── main.py                # FastAPI app factory, CORS, static mount & handlers
│   ├── tests/
│   │   ├── conftest.py
│   │   ├── test_health.py
│   │   ├── test_auth.py
│   │   ├── test_items.py
│   │   └── test_matching_claims_admin.py
│   ├── main.py                    # Convenience ASGI entrypoint (`uvicorn main:app`)
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/            # Navbar, ItemCard, ItemForm, Modal, ProtectedRoute, StatusBadge
│   │   ├── context/AuthContext.jsx
│   │   ├── hooks/useAuth.js
│   │   ├── layouts/MainLayout.jsx
│   │   ├── pages/                 # Landing, Register, Login, Dashboard, ReportLost/Found, Browse, Matches, MyReports, Notifications, Profile, AdminDashboard
│   │   ├── services/api.js
│   │   ├── styles/global.css
│   │   ├── utils/constants.js
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
└── README.md
```

---

## Architecture

1. **Client Layer (React + Axios):** Sends authenticated JSON or `multipart/form-data` requests to `/api/*` (proxied to `127.0.0.1:8000` in development via Vite).
2. **API & Security Layer (FastAPI + PyJWT + Argon2):** Validates payloads via Pydantic, verifies JWT tokens, enforces ownership checks and `admin` role guards, and strips private identifying fields from public endpoints.
3. **AI Matching Layer (`matching_service.py`):** Caches the `SentenceTransformer` model in memory, encodes descriptions, computes cosine similarity with `scikit-learn`, blends weighted attributes, prevents duplicate matches, and falls back to TF-IDF cosine similarity if the neural model is unavailable.
4. **Persistence Layer (SQLAlchemy + SQLite):** Stores `users`, `lost_items`, `found_items`, `matches`, `notifications`, and `claims` with relational foreign keys and cascading deletes.

---

## Setup & Installation

### 1. Python Environment & Backend Installation
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Environment Variables (`backend/.env`)
Copy `.env.example` to `.env` and set strong secrets:
```powershell
Copy-Item .env.example .env
```

Key variables in `backend/.env`:
| Variable | Purpose | Example |
|---|---|---|
| `SECRET_KEY` | JWT signing secret | Strong random 32+ char string |
| `DATABASE_URL` | SQLite connection string | `sqlite:///./lost_and_found.db` |
| `ADMIN_USERNAME` | Reserved initial admin username | `DavidSamson` |
| `ADMIN_EMAIL` | Authorized initial admin email | `admin@example.com` |
| `ADMIN_SETUP_KEY` | Secret key required for `DavidSamson` registration | Long random secret |
| `AI_MODEL_NAME` | Sentence Transformers model | `all-MiniLM-L6-v2` |
| `AI_ENABLE_MODEL` | Enable neural model (`false` forces TF-IDF fallback) | `true` |

### 3. SQLite Database Setup
Tables (`users`, `lost_items`, `found_items`, `matches`, `notifications`, `claims`) are automatically created in SQLite on backend startup (`lifespan` in `app/main.py`).

### 4. Administrator Initialization (`DavidSamson`)
There are two secure ways to initialize the designated administrator account:
1. **Via Registration UI / `POST /api/auth/register`:**
   - Enter username `DavidSamson` (matched case-insensitively), the exact `ADMIN_EMAIL` configured in `backend/.env`, and the `ADMIN_SETUP_KEY`.
   - Missing/invalid setup keys or mismatched emails are rejected (`403 Forbidden`). Once created, duplicate admin registration is permanently blocked (`409 Conflict`).
2. **Backend-only CLI Script:**
   ```powershell
   cd backend
   .\.venv\Scripts\python -m app.core.init_admin
   ```

### 5. Frontend Installation
```powershell
cd frontend
npm install
```

---

## Running the Application Locally

### Run Backend (FastAPI)
```powershell
cd backend
.\.venv\Scripts\uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
*(Note: `.\.venv\Scripts\uvicorn main:app --reload` also works from `backend/`.)*

### Run Frontend (Vite + React)
In a second terminal:
```powershell
cd frontend
npm run dev
```
Open **`http://localhost:5173`** in your browser.

### Swagger / OpenAPI Documentation
- Swagger UI: **`http://127.0.0.1:8000/docs`**
- ReDoc: **`http://127.0.0.1:8000/redoc`**

---

## AI Matching Engine Explained

`backend/app/services/matching_service.py` computes a weighted similarity score from `0` to `100` for every active lost/found pair:

| Attribute | Default Weight | Method |
|---|---|---|
| Description similarity | **40%** | Sentence Transformers (`all-MiniLM-L6-v2`) embeddings + Scikit-learn `cosine_similarity` (with word/char TF-IDF cosine fallback if offline) |
| Category similarity | **20%** | Exact category match (`1.0`) or related category pairs (`0.5`) |
| Colour similarity | **15%** | Exact match, substring match, colour family grouping, and dark-neutral tone matching |
| Location similarity | **15%** | Exact/substring location matching + stopword-filtered keyword overlap |
| Date proximity | **10%** | Rewards items found on or shortly after the lost date, decaying over 30 days |

**Score Classification:**
- **80–100:** `Strong potential match`
- **60–79.99:** `Possible match`
- **Below 60:** `Low similarity`

---

## Running Tests

Run the full automated backend test suite (`pytest` + FastAPI `TestClient`):
```powershell
cd backend
.\.venv\Scripts\pytest -v
```

Verify frontend production build:
```powershell
cd frontend
npm run build
```
