# Behavioral Biometric Authentication System

A production-style full-stack application that authenticates users with **keystroke dynamics** and **mouse dynamics**, both at login time and continuously throughout the session. The system uses a **Random Forest** classifier trained on synthetic behavioral data and a **risk engine** that escalates or terminates sessions based on observed behavior.

---

## Table of Contents

1. [Features](#features)
2. [Architecture](#architecture)
3. [Sequence Diagrams](#sequence-diagrams)
4. [Tech Stack](#tech-stack)
5. [Project Structure](#project-structure)
6. [Installation](#installation)
7. [Database Setup](#database-setup)
8. [Running Locally](#running-locally)
9. [API Endpoints](#api-endpoints)
10. [Machine Learning Pipeline](#machine-learning-pipeline)
11. [Behavioral Features](#behavioral-features)
12. [Risk Engine](#risk-engine)
13. [Screenshots & UI](#screenshots--ui)

---

## Features

- **Registration** with behavioral baseline capture (keystroke + mouse)
- **Login-time verification** — Random Forest predicts genuine vs impostor
- **Continuous authentication** — every 20 seconds the system re-validates the session
- **Risk Engine** — combines ML confidence, profile similarity, and heuristic anomalies
  - 0–30 = Low
  - 31–70 = Medium
  - 71–100 = High (forces logout)
- **Admin Dashboard** — aggregate stats, active sessions, risk alerts, full audit logs
- **User Dashboard** — trust score, pattern visualizations, login history
- **JWT** bearer tokens, **bcrypt** password hashing, **PostgreSQL** persistence

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                              REACT FRONTEND                                  │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │   Login /   │  │ User Dashbd  │  │ Admin Dashbd │  │ Continuous   │      │
│  │  Register   │  │  + Charts    │  │  + Charts    │  │   Monitor    │      │
│  └──────┬──────┘  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘      │
│         └────────────────┴─────────────────┴──────────────────┘              │
│                                   │                                          │
│                            Axios + JWT                                       │
│                                   │                                          │
│                       Behavioral Capture                                     │
│                       (Keystroke / Mouse)                                    │
└───────────────────────────────────┼──────────────────────────────────────────┘
                                    │  HTTPS / JSON
                                    ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                              FLASK BACKEND                                   │
│  ┌───────────┐  ┌────────────┐  ┌────────────┐  ┌────────────────────────┐   │
│  │   auth.py │  │  app.py    │  │ behavioral │  │   risk_engine.py       │   │
│  │  JWT/HS   │  │  Routes    │  │   _auth.py │  │   Score 0-100          │   │
│  └─────┬─────┘  └─────┬──────┘  └─────┬──────┘  └────────────┬───────────┘   │
│        └──────────────┴───────────────┴──────────────────────┘               │
│                                  │                                            │
│                       Random Forest Model (joblib)                           │
└───────────────────────────────────┼──────────────────────────────────────────┘
                                    │
                                    ▼
                       ┌─────────────────────────┐
                       │     PostgreSQL DB       │
                       │  users / profiles /     │
                       │  logs / risk_events /   │
                       │  active_sessions        │
                       └─────────────────────────┘
```

---

## Sequence Diagrams

### Login-time Authentication

```
┌──────┐          ┌──────────┐         ┌──────────┐         ┌────────────┐         ┌────────┐
│ User │          │ Frontend │         │ Flask API│         │ RF Model   │         │  DB    │
└──┬───┘          └────┬─────┘         └────┬─────┘         └─────┬──────┘         └───┬────┘
   │  Type creds       │                    │                      │                    │
   │──────────────────►│                    │                      │                    │
   │                   │  POST /login       │                      │                    │
   │                   │  + features        │                      │                    │
   │                   │───────────────────►│                      │                    │
   │                   │                    │  verify password     │                    │
   │                   │                    │──────────────────────────────────────────►│
   │                   │                    │  load profile        │                    │
   │                   │                    │──────────────────────────────────────────►│
   │                   │                    │  predict(features)   │                    │
   │                   │                    │─────────────────────►│                    │
   │                   │                    │  confidence,similar. │                    │
   │                   │                    │◄─────────────────────│                    │
   │                   │                    │  compute risk_score  │                    │
   │                   │                    │  trust_score         │                    │
   │                   │                    │  persist log         │                    │
   │                   │                    │──────────────────────────────────────────►│
   │                   │  JWT + result      │                      │                    │
   │                   │◄───────────────────│                      │                    │
   │  redirect dashbd  │                    │                      │                    │
   │◄──────────────────│                    │                      │                    │
```

### Continuous Authentication (every 20s)

```
┌──────┐          ┌──────────┐         ┌──────────┐         ┌────────────┐         ┌────────┐
│ User │          │ Frontend │         │ Flask API│         │ RF Model   │         │  DB    │
└──┬───┘          └────┬─────┘         └────┬─────┘         └─────┬──────┘         └───┬────┘
   │  interact         │                    │                      │                    │
   │──────────────────►│                    │                      │                    │
   │                   │  (20s timer)        │                      │                    │
   │                   │  POST /continuous-  │                      │                    │
   │                   │  auth + features   │                      │                    │
   │                   │───────────────────►│                      │                    │
   │                   │                    │  load profile        │                    │
   │                   │                    │──────────────────────────────────────────►│
   │                   │                    │  predict(features)   │                    │
   │                   │                    │─────────────────────►│                    │
   │                   │                    │  risk + trust        │                    │
   │                   │                    │  update session      │                    │
   │                   │                    │──────────────────────────────────────────►│
   │                   │  trust/risk/force? │                      │                    │
   │                   │◄───────────────────│                      │                    │
   │  update UI        │                    │                      │                    │
   │◄──────────────────│                    │                      │                    │
   │                   │                    │   if risk>70:        │                    │
   │                   │                    │   log_risk_event     │                    │
   │                   │                    │   end_session        │                    │
   │                   │                    │──────────────────────────────────────────►│
   │  force logout     │                    │                      │                    │
   │◄──────────────────│                    │                      │                    │
```

---

## Tech Stack

| Layer        | Tool                                    |
|--------------|-----------------------------------------|
| Frontend     | React 18, Tailwind CSS, Chart.js, Axios |
| Backend      | Python 3, Flask, Flask-CORS             |
| Auth         | JWT (PyJWT), bcrypt                     |
| Database     | PostgreSQL (or SQLite for local dev)    |
| ML           | scikit-learn (Random Forest), joblib    |

---

## Project Structure

```
behavioral-biometric-auth/
├── backend/
│   ├── app.py                  # Flask routes
│   ├── auth.py                 # JWT + password hashing
│   ├── behavioral_auth.py      # RF model loader / predictor
│   ├── database.py             # DB abstraction (Postgres/SQLite)
│   ├── risk_engine.py          # Risk score calculation
│   ├── train_model.py          # ML training pipeline
│   └── models/
│       ├── random_forest.pkl   # Trained model
│       └── model_metadata.json
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── tailwind.config.js
│   ├── vite.config.js
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       ├── index.css
│       ├── pages/
│       │   ├── Login.jsx
│       │   ├── Register.jsx
│       │   ├── UserDashboard.jsx
│       │   ├── AdminDashboard.jsx
│       │   └── ContinuousMonitor.jsx
│       ├── components/
│       │   ├── Navbar.jsx
│       │   ├── StatCard.jsx
│       │   └── RiskBadge.jsx
│       └── services/
│           ├── api.js
│           ├── authContext.jsx
│           └── behavioralCapture.js
├── dataset/
│   ├── generate_dataset.py
│   └── behavioral_dataset.csv
├── database/
│   └── schema.sql              # PostgreSQL DDL
└── README.md
```

---

## Installation

### Prerequisites

- Python 3.10+
- Node.js 18+
- PostgreSQL 13+ (optional — defaults to SQLite)

### Backend

```bash
cd backend
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
# source venv/bin/activate

pip install flask flask-cors flask-jwt-extended PyJWT bcrypt \
            psycopg2-binary scikit-learn joblib pandas numpy
```

### Frontend

```bash
cd frontend
npm install
```

---

## Database Setup

### PostgreSQL (production)

```bash
# Create database
psql -U postgres
CREATE DATABASE behavioral_auth;
\q

# Apply schema
psql -U postgres -d behavioral_auth -f database/schema.sql

# Export connection string
export DATABASE_URL="postgresql://postgres:password@localhost:5432/behavioral_auth"
```

### SQLite (local / offline — default)

No setup required. The backend creates `behavioral_auth.db` automatically on first run.

---

## Running Locally

### 1. Generate the dataset

```bash
python dataset/generate_dataset.py
```

### 2. Train the model

```bash
cd backend
python train_model.py
```

You should see output similar to:

```
[INFO] Shape: (5000, 12)
Accuracy : 0.9940
Precision: 0.9881
Recall   : 1.0000
F1-Score : 0.9940
[OK] Model saved -> backend/models/random_forest.pkl
```

### 3. Start the backend

```bash
python app.py
# Backend running on http://localhost:5000
```

### 4. Start the frontend

```bash
cd frontend
npm run dev
# Frontend running on http://localhost:3000
```

Open <http://localhost:3000>, register a new account (move mouse + type to capture baseline), and then log in.

---

## API Endpoints

| Method | Endpoint             | Auth        | Description                            |
|--------|----------------------|-------------|----------------------------------------|
| POST   | `/register`          | None        | Register user + save behavioral baseline |
| POST   | `/login`             | None        | Password + behavioral login            |
| POST   | `/behavioral-auth`   | JWT         | Verify behavioral data only            |
| POST   | `/continuous-auth`   | JWT         | Continuous monitoring (every 20 s)     |
| GET    | `/risk-score`        | JWT         | Current aggregated risk                |
| GET    | `/dashboard`         | JWT (admin) | Admin / user dashboard aggregates      |
| GET    | `/logs`              | JWT         | Authentication logs (admin sees all)   |
| POST   | `/logout`            | JWT         | End active session                     |
| GET    | `/health`            | None        | Liveness / model readiness             |

All endpoints accept and return JSON. Authenticated endpoints expect `Authorization: Bearer <token>`.

---

## Machine Learning Pipeline

`backend/train_model.py` performs:

1. **Load** `dataset/behavioral_dataset.csv` (5,000 samples × 50 users)
2. **Split** 80/20 (stratified)
3. **Train** `RandomForestClassifier(n_estimators=200, max_depth=12)`
4. **Evaluate** accuracy / precision / recall / F1 / confusion matrix
5. **Save** with `joblib.dump`

Output metrics from the synthetic dataset:

| Metric    | Value  |
|-----------|--------|
| Accuracy  | 99.40% |
| Precision | 98.81% |
| Recall    | 100.00% |
| F1-Score  | 99.40% |

Top features by importance: `scroll_frequency`, `mouse_acceleration`, `flight_time`, `click_frequency`, `typing_speed`.

---

## Behavioral Features

### Keystroke Dynamics
- **Dwell time** — how long a key is held
- **Flight time** — time between consecutive key releases and presses
- **Typing speed** — characters per minute
- **Key hold time** — average hold duration
- **Typing rhythm** — ratio of mean to stddev of dwell times (consistency)

### Mouse Dynamics
- **Mouse speed** — px/sec from sequential move events
- **Mouse acceleration** — variability of mouse speed (stddev / mean)
- **Click frequency** — clicks per minute
- **Scroll frequency** — scroll events per minute
- **Movement pattern** — straight-line efficiency of mouse path (0-1)

---

## Risk Engine

`backend/risk_engine.py` combines:

- **ML confidence** (40%) — `1 - confidence` × 100
- **Profile similarity** (40%) — `1 - similarity` × 100
- **Heuristic anomalies** (20%) — extreme dwell/flight, implausible typing/mouse speeds

| Risk Score | Level   | Behavior                                            |
|-----------:|---------|-----------------------------------------------------|
| 0–30       | Low     | Allow, monitor                                      |
| 31–70      | Medium  | Allow with warning logged                           |
| 71–100     | High    | Deny login / force logout, persist `risk_events`    |

---

## Screenshots & UI

| Page               | Path            | Highlights                                              |
|--------------------|-----------------|---------------------------------------------------------|
| Login              | `/login`        | Live behavioral capture, confidence preview             |
| Register           | `/register`     | Baseline construction wizard                            |
| User Dashboard     | `/dashboard`    | Trust vs Risk charts, typing/mouse pattern bars         |
| Continuous Monitor | `/monitor`      | 20-second polling, force-logout on high risk            |
| Admin Dashboard    | `/admin`        | Total users, success rate, active sessions, full logs   |

---

## License

MIT — for educational and research use.