# ST — Movie Success Prediction (`movie-predictor`)

> A full-stack movie discovery, box-office analytics, and machine-learning prediction platform built with **Django 4.1**, **Django REST Framework 3.14**, **scikit-learn**, and a **TMDB-inspired React 18 frontend** — keeping core frameworks and ML algorithms grounded in **pre-2023 releases**.

![Movies](https://img.shields.io/badge/Movies-3%2C253-01b4e4?style=flat-square)
![Posters](https://img.shields.io/badge/Official%20Posters-935-032541?style=flat-square)
![Trailers](https://img.shields.io/badge/YouTube%20Trailers-2%2C659-dc2626?style=flat-square)
![ML Model](https://img.shields.io/badge/ML%20Accuracy-53.55%25%20(4--class)-059669?style=flat-square)
![Revenue R2](https://img.shields.io/badge/Revenue%20R%C2%B2-0.6964-d97706?style=flat-square)
![Last Updated](https://img.shields.io/badge/Updated-December%2027%2C%202026-18181b?style=flat-square)

---

## Project Timeline

| Date | Milestone | Summary |
|---|---|---|
| **2019** | Initial Prototype | Original MSPS concept scaffolded with **Django 2.1.7**, Bootstrap 4 CDN, and SQLite. |
| **2023** | Graduation Project Baseline | Migrated to **Django 4.2** with 11 manually scraped movies, Selenium/`geckodriver.exe` + `youtube_dl` scrapers, and a rule-based average formula (`Disaster` → `Blockbuster`). |
| **December 27, 2026** | **ST Full-Stack Rebuild (Current)** | Rebranded to **ST**, replaced hardcoded rules with a **leak-free ML pipeline** trained on **TMDB 5000**, added a **DRF REST API**, expanded the catalog to **3,253 movies** (including **Indian Cinema** & **23 Upcoming 2027 releases**), enriched **935 real posters** & **2,659 YouTube trailers**, built the **React 18 TMDB-inspired UI**, fixed all legacy bugs, added automated tests, and published to GitHub with 13+ structured commits. |

---

## What It Was in 2023 vs. Now (December 27, 2026)

| Feature / Area | 2023 Version (Original MSPS) | Current Version (ST — Dec 27, 2026) |
|---|---|---|
| **Brand & Design** | `MSPS` · basic Bootstrap 4 stacked cards, broken icons, hidden navbar links | **`ST`** · deep navy TMDB-inspired layout, `2:3` vertical posters, SVG score rings, collapsible sticky filter sidebar |
| **Movie Catalog** | **11** movies (2017–2023), 9 directors, 32 stars | **3,253** movies (1916–2027), **1,449** directors, **4,913** actors — incl. **49 Indian Cinema** hits & **23 Upcoming 2027** releases |
| **Posters & Media** | External URLs with 404s, wrong Minion image, dead Flaticon SVG, unused `media/` test files | **935** verified TMDB/Wikipedia posters, **2,659** official GroupLens YouTube trailer URLs, **229** actor/director portraits, graceful fallback cards |
| **Prediction Engine** | Hardcoded 4-threshold `if/elif` average (no ML, crashed on boundary values like `imdb_meta == 80`) | Real **scikit-learn** pipeline (`Logistic Regression`, `Random Forest`, `Gradient Boosting` + `Revenue Regressor`) trained with 5-fold OOF target encoding |
| **Custom Predictions** | None — only static DB entries could be viewed | Interactive **Predict** page with presets, sliders, director/actor/studio autocomplete, probability chart, factor breakdown & saved history |
| **Evaluation / Charts** | None | Dedicated **Analytics** lab: model comparison, confusion matrix heatmap, per-class precision/recall/F1, feature importances, genre hit rate, seasonality, budget vs. revenue scatter |
| **Backend & API** | Server-rendered HTML views only; broken Selenium/`E:\geckodriver.exe` scrapers | **Django 4.1.4 + DRF 3.14.0** REST API (`/api/movies/`, `/api/predict/`, `/api/analytics/`, etc.) + fixed classic Django templates & Admin |
| **Genres & Search** | `/genres/` showed `dfsdfds`; search title linked to `#`; directors pagination broken | Full **Genres** stats hub, multi-field search with **Industry/Language** & **Upcoming 2027** filters, newest-first default sorting & numbered pagination |
| **Environment & Quality** | Broken `venv/` from another PC, no `requirements.txt`, empty `tests.py`, dead files (`palo.py`, `hidden_models/`) | Clean Python 3.12 `venv`, pinned `requirements.txt`, `.env.example`, dead clutter removed, **5 passing unit/boundary/API tests** |

---

## Architecture

```mermaid
flowchart LR
    subgraph Data["Public Data Sources"]
        TMDB["TMDB 5000 CSV\n(movies + credits)"]
        MLYT["GroupLens MovieLens\nYouTube Trailers"]
        WIKI["Wikipedia / TMDB CDN\nPosters & Portraits"]
    end

    subgraph ML["ML Pipeline (movies/ml)"]
        TRAIN["train.py\n(5-fold OOF Encoding)"]
        ART["Artifacts\nclassifier.joblib\nregressor.joblib\nmetrics.json"]
    end

    subgraph BE["Django 4.1 + DRF 3.14 Backend"]
        DB["SQLite (db.sqlite3)\n3,253 Movies · 6,362 People"]
        API["REST API (/api/*)"]
        ADM["Django Admin & Classic Views"]
    end

    subgraph FE["React 18 Frontend (frontend/)"]
        UI["ST Web App\n(Vite 3 · Tailwind 3 · Recharts 2)"]
    end

    TMDB --> TRAIN --> ART --> API
    TMDB --> DB
    MLYT --> DB
    WIKI --> DB
    DB <--> API
    DB <--> ADM
    API <--> UI
```

---

## Features & Pages

- **Home (`/`)** — Navy `ST` welcome banner with full-width pill search, **Discover** tabs (`Popular`, `Upcoming 2027`, `Indian Cinema`, `Blockbusters`, `Highest ROI`), ROI leaderboard table, prediction breakdown chart, and genre chips.
- **Movies (`/movies`)** — TMDB-style 2-column layout with sticky collapsible **Sort** & **Filters** sidebar (verdict pills, genre pills, industry/language pills: *Indian / Hollywood / Hindi / Telugu / Tamil / Kannada*, catalog release filter), newest-first default sorting, `2:3` poster cards with circular SVG score rings, and numbered pagination (`1, 2, 3 … 163`).
- **Movie Detail (`/movies/:id`)** — Deep navy hero header with `2:3` poster, dual circular gauges (**User Score** + **ML Index**), **Play Trailer** link, budget/revenue/ROI strip, **Top Billed Cast** vertical cards, **Prediction Confidence** probability chart, **Model vs. Original Rule** comparison, key factor breakdown, responsive embedded YouTube trailer, and similar-genre recommendations.
- **Predict (`/predict`)** — Simulate any movie concept with quick presets, sliders, autocomplete for directors/actors/studios, live verdict + revenue/ROI estimate, driver explanations, and persistent **Prediction History** with delete support.
- **Analytics (`/analytics`)** — Live charts from real held-out test metrics: Model Comparison, Top Feature Importances, Confusion Matrix heatmap, Per-Class Report, Genre Hit Rate, dual-axis Release Month Seasonality, and Budget vs. Revenue scatter plot.
- **People (`/actors`, `/directors`)** — Searchable `3:4` vertical portrait directories with average ROI, follower stats, and individual filmography pages.
- **Genres (`/genres`)** — Real movie counts, average budget, average revenue, and hit-rate bars for every genre.

---

## Machine Learning Results

Trained on the **TMDB 5000 Movie Dataset** (`3,161` clean movies with valid budget & revenue ≥ `$100K`, years `1916–2016`, `2,528` train / `633` stratified held-out test split).

**Target classes (genuine box-office ROI = revenue / budget):**
- **Flop:** `ROI < 1.0x`
- **Average:** `1.0x ≤ ROI < 2.0x`
- **Hit:** `2.0x ≤ ROI < 3.5x`
- **Blockbuster:** `ROI ≥ 3.5x`

| Model | Test Accuracy | 5-Fold CV Accuracy | Macro F1 | Weighted F1 |
|---|---|---|---|---|
| **Logistic Regression *(selected)*** | **53.55%** | **53.28%** | **47.40%** | **50.54%** |
| Random Forest | 52.76% | 52.49% | 46.00% | 49.30% |
| Gradient Boosting | 52.29% | 51.62% | 46.87% | 50.11% |

- **Random 4-class baseline:** `25.00%`
- **Revenue Regressor (Gradient Boosting on `log1p(revenue)`):** `R² = 0.6964`, `RMSE(log) = 0.9235`, `MAE(log) = 0.6589`
- **Leakage prevention:** Director, top-3 cast, and production studio target encodings are computed strictly via **5-fold out-of-fold (OOF) smoothing** on the training split (resolving an initial `67.9%` CV vs. `38.6%` test overfitting gap).

---

## Pre-2023 Core Tech Stack

| Layer | Technology | Release |
|---|---|---|
| Backend Framework | Django 4.1.4 | Dec 2022 |
| REST API | Django REST Framework 3.14.0 | Sep 2022 |
| Middleware & Config | `django-cors-headers` 3.13, `python-dotenv` 0.21, `WhiteNoise` 6.2 | 2022 |
| Machine Learning | `scikit-learn`, `pandas`, `NumPy`, `SciPy`, `joblib` 1.2 | pre-2023 algorithms |
| Frontend | React 18.2, React Router DOM 6.4.5, Vite 3.2.5 | 2022 |
| Styling & Charts | Tailwind CSS 3.2.4, Recharts 2.2.0, Axios 1.2.1, Lucide React 0.90.0 | 2022 |
| Database | SQLite (`db.sqlite3`, PostgreSQL-ready) | — |
| Datasets | TMDB 5000 (2016–2017), GroupLens MovieLens 20M YouTube Trailers, Wikipedia/TMDB CDN | pre-2023 |

---

## Project Structure

```text
movie-predictor/
├── manage.py
├── requirements.txt
├── .env.example
├── db.sqlite3                      # Ready-to-run catalog (3,253 movies)
├── mvs/                            # Django settings, urls, wsgi
├── movies/
│   ├── models.py                   # Movies, Director, Star, Genre, PredictionLog
│   ├── api_views.py                # DRF REST API endpoints
│   ├── serializers.py
│   ├── admin.py                    # Fixed FK/M2M search & poster thumbnails
│   ├── views.py                    # Fixed classic Django views
│   ├── tests.py                    # Boundary, view & API tests
│   ├── management/commands/
│   │   ├── seed_tmdb.py            # Import TMDB 5000 CSV catalog
│   │   ├── seed_curated.py         # Recent Hollywood, Indian Cinema & Upcoming 2027
│   │   ├── enrich_media.py         # TMDB posters, YouTube trailers & Wikimedia portraits
│   │   └── enrich_posters_wiki.py  # Batched Wikipedia infobox poster enrichment
│   └── ml/
│       ├── train.py                # Leak-free OOF training & metrics export
│       ├── predictor.py            # Inference & legacy 2019 rule comparator
│       └── artifacts/              # classifier.joblib, regressor.joblib, metrics.json
├── templates/                      # Classic Django templates (ST branded)
└── frontend/                       # React 18 + Vite 3 + Tailwind 3 + Recharts app
```

---

## Quick Start

### 1. Backend (Django API + Admin)

```powershell
# Create and activate virtual environment
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1

# Install Python dependencies
pip install -r requirements.txt

# Copy environment template (optional)
copy .env.example .env

# Run database migrations & start server on port 8000
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

### 2. Frontend (React 18 UI)

```powershell
cd frontend
npm install
npm run dev
```

Open **`http://localhost:5173/`** for the React app (proxies `/api` → Django on port 8000).  
Classic Django UI: **`http://127.0.0.1:8000/`** · Django Admin: **`http://127.0.0.1:8000/admin/`**

### 3. Tests & Optional Data Commands

```powershell
# Run automated unit, boundary-regression & API tests
python manage.py test movies

# Optional: re-seed / re-enrich (when ml_data CSVs are present)
python movies\ml\train.py
python manage.py seed_tmdb --limit 3200
python manage.py seed_curated
python manage.py enrich_media
python manage.py enrich_posters_wiki
```

---

## REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health/` | Server status, model readiness & DB counts |
| `GET` | `/api/movies/` | Filter (`q`, `genre`, `verdict`, `language`, `source`, `upcoming`, `ordering`, `page`, `page_size`) |
| `GET` | `/api/movies/<id>/` | Full details, ML class probabilities, legacy comparison & similar movies |
| `POST` | `/api/predict/` | Run ML prediction for custom movie inputs & save to `PredictionLog` |
| `GET` | `/api/predictions/` | Recent saved prediction simulations |
| `DELETE` | `/api/predictions/<id>/` | Remove a saved prediction |
| `GET` | `/api/actors/` · `/api/actors/<id>/` | Actors directory & filmography |
| `GET` | `/api/directors/` · `/api/directors/<id>/` | Directors directory & filmography |
| `GET` | `/api/genres/` | Genres with movie counts, avg budget/revenue & hit rates |
| `GET` | `/api/options/` | Autocomplete options for Predict form |
| `GET` | `/api/analytics/` | Summary KPIs, leaderboards & full ML evaluation metrics |

---

## Author & License

- **Author:** [sumedh22kar](https://github.com/sumedh22kar)
- **Repository:** [github.com/sumedh22kar/movie-predictor](https://github.com/sumedh22kar/movie-predictor)
- **License:** [MIT](LICENSE)
