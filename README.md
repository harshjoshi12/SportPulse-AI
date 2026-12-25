# AI-Powered Sports Performance Analytics

An end-to-end, industry-level **Sports Performance Analytics Platform** built with **FastAPI**, **SQLAlchemy (SQLite / PostgreSQL-ready)**, **Scikit-learn**, **XGBoost**, **HTML5/CSS3/Vanilla JS**, and **Chart.js**. Focused on **Cricket** with a multi-sport extensible database schema (`Sport` -> `Team` / `Player` / `Match`).

---

## 1. System Architecture

```mermaid
flowchart LR
    UI["Frontend (HTML5 / CSS3 / Vanilla JS / Chart.js)"] -->|REST JSON| API["FastAPI Backend (/api/*)"]
    API --> ORM["SQLAlchemy ORM"]
    ORM --> DB[("SQLite / PostgreSQL")]
    API --> ML["ML Inference Engine (Joblib)"]
    DATA["Data Pipeline (Cricsheet-Aligned CSV)"] --> ORM
    DATA --> TRAIN["ML Training & Chronological Evaluation"]
    TRAIN --> ML
```

## 2. ML Workflow

```mermaid
flowchart TD
    RAW["Raw Match & Player Stats"] --> CLEAN["Cleaning & Aggregation"]
    CLEAN --> SPLIT["Chronological 80/20 Train/Test Split"]
    SPLIT --> XGB["XGBoost Classifier (Match Outcome)"]
    SPLIT --> RF["Random Forest Regressor & Classifier (Player Performance)"]
    CLEAN --> KM["K-Means Clustering (Player Archetypes)"]
    XGB --> EVAL["Accuracy, Precision, Recall, F1, ROC-AUC"]
    RF --> EVAL2["MAE, RMSE, Accuracy, F1"]
    KM --> EVAL3["Silhouette Score"]
```

---

## 3. Quick Start (Windows)

### Step 1: Activate Virtual Environment & Install Dependencies
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
```

### Step 2: Run Data Pipeline & Train ML Models
```powershell
.\.venv\Scripts\python.exe train_all.py
```
This populates `backend/sports_analytics.db`, generates `backend/datasets/cricket_matches.csv` & `player_match_stats.csv` (labeled `Cricsheet-Aligned Sample`), and saves trained models to `backend/trained_models/`.

### Step 3: Start the FastAPI Server (serves both API & Frontend)
```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
```

- **Frontend Dashboard:** http://127.0.0.1:8000/index.html
- **Swagger API Docs:** http://127.0.0.1:8000/docs

---

## 4. Testing

Run the automated pytest suite:
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v tests\test_api.py
```

---

## 5. REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/dashboard` | KPIs, top players, team comparison, recent match trends |
| `GET` | `/api/players` | Search and filter players by team and role |
| `GET` | `/api/players/{player_id}` | Player profile, strengths, and weaknesses |
| `GET` | `/api/players/{player_id}/statistics` | Recent match-by-match statistics |
| `POST` | `/api/players/compare` | Head-to-head comparison of two players |
| `POST` | `/api/predict/match` | XGBoost match outcome & win probability prediction |
| `POST` | `/api/predict/player` | Random Forest expected runs, wickets & category |
| `GET` | `/api/teams` | All teams with win/loss and strength indices |
| `GET` | `/api/teams/{team_id}` | Team details and recent match history |
| `GET` | `/api/rankings` | Role-specific weighted player rankings |
| `GET` | `/api/insights` | Automated statistical insights & emerging talent |
| `GET` | `/api/models/metrics` | Evaluated ML model metrics |
