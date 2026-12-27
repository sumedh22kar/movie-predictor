# movie-predictor — ST Movie Success Prediction System

A full-stack **Final-Year Graduation Project** upgraded from a 2019 heuristic Django demo into a real machine-learning movie analytics and prediction platform — built using **pre-2023 technologies**.

---

## Key Upgrades Over the Original Project

1. **Real Machine Learning Pipeline (No More Hardcoded `if/elif` Rules)**
   - Trained on the academic **TMDB 5000 Movie Dataset** (2016–2017, merged `movies` + `credits` CSVs — 3,161 clean films with valid budget & revenue ≥ \$100K).
   - Uses **5-fold out-of-fold (OOF) smoothed target encoding** for directors, top-3 cast, and production studios to eliminate self-target data leakage.
   - Compares **Logistic Regression**, **Random Forest**, and **Gradient Boosting** on an 80/20 stratified split, plus a **Gradient Boosting Regressor** predicting `log1p(revenue)`.
   - All evaluation metrics (test accuracy, CV accuracy, macro F1, confusion matrix, per-class report, feature importances) are computed honestly and served live in the **ML Lab**.
2. **Modern Pre-2023 React 18 Frontend (`frontend/`)**
   - **Dashboard (`/`):** Live KPIs, verdict distribution chart, top blockbusters, and highest-ROI champions.
   - **Movies Explorer (`/movies`):** Search + filter by genre, verdict, source (`tmdb` vs. original 2019 DB), sort ordering, and pagination across **611 films**.
   - **Movie Detail (`/movies/:id`):** ML class probability chart, actual vs. predicted revenue & ROI, key factor drivers, responsive trailer embed, clickable cast/director/genre links, and side-by-side **Old 2019 Rule vs. New ML Model** comparison.
   - **Predict Studio (`/predict`):** Interactive simulation form with autocomplete suggestions, quick presets, live probability charts, driver explanations, and persistent **Prediction History**.
   - **ML Evaluation Lab (`/analytics`):** Model comparison, confusion matrix heatmap, per-class report, feature importance, genre hit-rate, release seasonality, and Budget vs. Revenue scatter plot.
   - **Actors, Directors & Genres (`/actors`, `/directors`, `/genres`):** Searchable directories with filmography profiles and aggregated ROI stats.
3. **Every Original Bug Fixed**
   - Fixed the `UnboundLocalError` crashes on exact boundary values (including *Pushpa 2* with `imdb_meta = 80`).
   - Fixed blank `IMDb Meta Score`, `directors.html` pagination, `search.html` links, empty `genres.html` placeholder, hidden navbar links, and Django Admin FK/M2M search errors.
   - Removed dead clutter (`movies/palo.py`, `hidden_models/`, unused `media/` test uploads).
   - Fixed broken virtual environment and added `requirements.txt` + `.env.example` + automated tests.

---

## Pre-2023 Tech Stack

| Layer | Technology | Release |
|---|---|---|
| Backend Framework | Django 4.1.4 | Dec 2022 |
| REST API | Django REST Framework 3.14.0 | Sep 2022 |
| CORS / Env / Static | `django-cors-headers` 3.13, `python-dotenv` 0.21, `WhiteNoise` 6.2 | 2022 |
| Machine Learning | `scikit-learn`, `pandas`, `NumPy`, `SciPy`, `joblib` 1.2 | pre-2023 libs |
| Frontend | React 18.2, React Router 6.4.5, Vite 3.2.5 | 2022 |
| Styling & Charts | Tailwind CSS 3.2.4, Recharts 2.2.0, Lucide React 0.90.0 | 2022 |
| Dataset | TMDB 5000 Movie Dataset (Kaggle) | 2016–2017 |

---

## Project Structure

```text
movie/
├── manage.py
├── requirements.txt
├── .env.example
├── db.sqlite3
├── mvs/                    # Django settings, urls, wsgi
├── movies/
│   ├── models.py           # Movies, Director, Star, Genre, PredictionLog
│   ├── api_views.py        # DRF REST API endpoints
│   ├── serializers.py
│   ├── admin.py            # Fixed search, filters & poster thumbnails
│   ├── views.py            # Fixed classic Django template views
│   ├── tests.py            # Automated unit, boundary & API tests
│   ├── management/commands/seed_tmdb.py
│   └── ml/
│       ├── train.py        # Leak-free OOF training & EDA metrics export
│       ├── predictor.py    # Lazy model loader & legacy rule comparator
│       └── artifacts/      # Saved .joblib models & metrics.json
├── ml_data/                # tmdb_5000_movies.csv & tmdb_5000_credits.csv
├── templates/              # Upgraded classic Django HTML templates
└── frontend/               # React 18 + Vite 3 + Tailwind 3 + Recharts app
```

---

## How to Run Locally

### 1. Backend (Django API + Classic Views + Admin)

```powershell
# Create/activate venv
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# (Optional) Re-train ML models on TMDB 5000 CSVs
python movies\ml\train.py

# Migrate & seed 600 TMDB movies (already done in this workspace)
python manage.py migrate
python manage.py seed_tmdb --limit 600

# Run server (port 8000)
python manage.py runserver
```

### 2. Frontend (React 18 UI)

```powershell
cd frontend
npm install
npm run dev
```

Open **`http://localhost:5173/`** for the React app (it proxies `/api` to Django on port 8000).  
Classic Django UI is still available at **`http://localhost:8000/`** and Django Admin at **`http://localhost:8000/admin/`**.

### 3. Run Tests

```powershell
python manage.py test movies
```

---

## API Endpoints

- `GET /api/health/` — Service & model readiness status
- `GET /api/movies/` — Filter (`q`, `genre`, `verdict`, `source`, `year_min`, `year_max`, `ordering`, `page`)
- `GET /api/movies/<id>/` — Full movie details + ML probability breakdown + legacy rule comparison
- `POST /api/predict/` — Run ML prediction & save to `PredictionLog`
- `GET /api/predictions/` — Saved prediction history
- `DELETE /api/predictions/<id>/` — Delete a saved prediction
- `GET /api/actors/`, `GET /api/actors/<id>/` — Actors directory & filmography
- `GET /api/directors/`, `GET /api/directors/<id>/` — Directors directory & filmography
- `GET /api/genres/` — Genres with aggregated budget, revenue & hit rate
- `GET /api/options/` — Autocomplete options for Predict Studio
- `GET /api/analytics/` — Full dashboard & ML evaluation bundle
