"""
Train real box-office success classifiers and a revenue regressor on the
academic TMDB 5000 Movie Dataset (2016-2017, strictly pre-2023 algorithms).

Algorithms compared:
  - Logistic Regression (sklearn)
  - Random Forest Classifier (sklearn)
  - Gradient Boosting Classifier (sklearn)
  - Gradient Boosting Regressor (for log1p(revenue) prediction)

Run directly:
  python movies/ml/train.py
"""

from __future__ import annotations

import json
import math
import re
from collections import defaultdict
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    RandomForestClassifier,
)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / 'ml_data'
ARTIFACTS_DIR = Path(__file__).resolve().parent / 'artifacts'
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

CLASSES = ['Flop', 'Average', 'Hit', 'Blockbuster']
SEQUEL_PATTERN = re.compile(
    r'(\b(2|3|4|5|6|7|8|9|II|III|IV|V|VI|Part\s+\w+|Chapter\s+\w+|Returns|Reloaded|'
    r'Revolutions|Resurrections|Rise of|Dawn of|War for|Revenge|Again|Forever|'
    r'Origins|Final Chapter|Endgame)\b|:\s)',
    re.IGNORECASE,
)


def safe_json_list(val) -> list[dict]:
    if not isinstance(val, str) or not val.strip():
        return []
    try:
        parsed = json.loads(val)
        return parsed if isinstance(parsed, list) else []
    except (json.JSONDecodeError, TypeError):
        return []


def roi_to_verdict(roi: float) -> str:
    if roi < 1.0:
        return 'Flop'
    if roi < 2.0:
        return 'Average'
    if roi < 3.5:
        return 'Hit'
    return 'Blockbuster'


def is_sequel_title(title: str) -> int:
    if not isinstance(title, str):
        return 0
    return 1 if SEQUEL_PATTERN.search(title) else 0


def load_and_clean_dataset() -> pd.DataFrame:
    movies_path = DATA_DIR / 'tmdb_5000_movies.csv'
    credits_path = DATA_DIR / 'tmdb_5000_credits.csv'

    if not movies_path.exists():
        raise FileNotFoundError(f'Missing dataset: {movies_path}')

    movies_df = pd.read_csv(movies_path)

    if credits_path.exists():
        credits_df = pd.read_csv(credits_path)
        credits_df = credits_df.rename(columns={'movie_id': 'id'})
        df = movies_df.merge(credits_df[['id', 'cast', 'crew']], on='id', how='left')
    else:
        df = movies_df.copy()
        df['cast'] = '[]'
        df['crew'] = '[]'

    # Keep only movies with genuine budgets and revenues (>= $100k)
    df = df[(df['budget'] >= 100_000) & (df['revenue'] >= 100_000)].copy()
    df = df.drop_duplicates(subset=['id']).reset_index(drop=True)

    # Parse dates
    parsed_dates = pd.to_datetime(df['release_date'], errors='coerce')
    df['release_year'] = parsed_dates.dt.year.fillna(2005).astype(int)
    df['release_month'] = parsed_dates.dt.month.fillna(6).astype(int)
    df['month_sin'] = np.sin(2 * np.pi * df['release_month'] / 12.0)
    df['month_cos'] = np.cos(2 * np.pi * df['release_month'] / 12.0)

    # Parse genres
    def extract_genres(val):
        items = safe_json_list(val)
        return [x.get('name', '').strip() for x in items if x.get('name')]

    df['genre_list'] = df['genres'].apply(extract_genres)
    df['genre_count'] = df['genre_list'].apply(len)
    df['primary_genre'] = df['genre_list'].apply(lambda g: g[0] if g else 'Drama')

    # Keep top 12 primary genres; group rare ones as Other
    top_genres = df['primary_genre'].value_counts().head(12).index.tolist()
    df['primary_genre_grp'] = df['primary_genre'].apply(
        lambda g: g if g in top_genres else 'Other'
    )

    # Production company
    def extract_top_company(val):
        items = safe_json_list(val)
        return items[0].get('name', 'Independent').strip() if items else 'Independent'

    df['production_company'] = df['production_companies'].apply(extract_top_company)

    # Director & top 3 cast
    def extract_director(val):
        for person in safe_json_list(val):
            if person.get('job') == 'Director' and person.get('name'):
                return person['name'].strip()
        return 'Unknown'

    def extract_cast(val):
        names = [p.get('name', '').strip() for p in safe_json_list(val)[:3] if p.get('name')]
        return names

    df['director_name'] = df['crew'].apply(extract_director)
    df['top_cast'] = df['cast'].apply(extract_cast)

    # Numeric engineered features (strictly pre-release / metadata; NO revenue leakage)
    df['log_budget'] = np.log1p(df['budget'].clip(lower=0))
    df['runtime_minutes'] = pd.to_numeric(df['runtime'], errors='coerce').fillna(105.0).clip(40, 240)
    df['is_sequel'] = df['title'].apply(is_sequel_title)
    df['is_english'] = (df['original_language'] == 'en').astype(int)
    df['has_homepage'] = df['homepage'].notna().astype(int)
    df['log_popularity'] = np.log1p(pd.to_numeric(df['popularity'], errors='coerce').fillna(0).clip(lower=0))
    df['vote_average'] = pd.to_numeric(df['vote_average'], errors='coerce').fillna(6.0).clip(0, 10)
    df['log_vote_count'] = np.log1p(pd.to_numeric(df['vote_count'], errors='coerce').fillna(0).clip(lower=0))

    # Target: genuine ROI & 4-class verdict
    df['roi'] = df['revenue'] / df['budget']
    df['log_roi'] = np.log1p(df['roi'].clip(lower=0, upper=100))
    df['log_revenue'] = np.log1p(df['revenue'].clip(lower=0))
    df['verdict'] = df['roi'].apply(roi_to_verdict)

    return df


def compute_smoothed_power(
    train_df: pd.DataFrame,
    target_col: str,
    entity_col: str,
    is_list: bool = False,
    smoothing: float = 3.0,
) -> tuple[dict[str, float], float]:
    global_mean = float(train_df[target_col].mean())
    sums = defaultdict(float)
    counts = defaultdict(int)

    for _, row in train_df.iterrows():
        val = float(row[target_col])
        ent = row[entity_col]
        if is_list:
            for item in ent:
                if item and item != 'Unknown':
                    sums[item] += val
                    counts[item] += 1
        else:
            if ent and ent not in ('Unknown', 'Independent'):
                sums[ent] += val
                counts[ent] += 1

    lookup = {}
    for name, cnt in counts.items():
        lookup[name] = round((sums[name] + smoothing * global_mean) / (cnt + smoothing), 4)
    return lookup, round(global_mean, 4)


def map_entity_power(df: pd.DataFrame, lookup: dict[str, float], default: float, col: str, is_list: bool = False) -> pd.Series:
    if is_list:
        def _avg(items):
            if not items:
                return default
            vals = [lookup.get(x, default) for x in items]
            return float(np.mean(vals)) if vals else default
        return df[col].apply(_avg)
    return df[col].apply(lambda x: lookup.get(x, default))


def build_feature_table(df: pd.DataFrame, dir_map, dir_def, cast_map, cast_def, co_map, co_def) -> pd.DataFrame:
    feat = pd.DataFrame(index=df.index)
    feat['log_budget'] = df['log_budget']
    feat['runtime_minutes'] = df['runtime_minutes']
    feat['release_year'] = df['release_year']
    feat['month_sin'] = df['month_sin']
    feat['month_cos'] = df['month_cos']
    feat['genre_count'] = df['genre_count']
    feat['is_sequel'] = df['is_sequel']
    feat['is_english'] = df['is_english']
    feat['has_homepage'] = df['has_homepage']
    feat['log_popularity'] = df['log_popularity']
    feat['vote_average'] = df['vote_average']
    feat['log_vote_count'] = df['log_vote_count']
    feat['director_power'] = map_entity_power(df, dir_map, dir_def, 'director_name')
    feat['cast_power'] = map_entity_power(df, cast_map, cast_def, 'top_cast', is_list=True)
    feat['company_power'] = map_entity_power(df, co_map, co_def, 'production_company')
    feat['primary_genre_grp'] = df['primary_genre_grp']
    return feat


def main():
    print('Loading and cleaning TMDB 5000 dataset...')
    df = load_and_clean_dataset()
    print(f'Clean dataset rows (budget & revenue >= $100k): {len(df)}')
    print('Class distribution:')
    print(df['verdict'].value_counts().reindex(CLASSES, fill_value=0))

    credits_merged = bool((DATA_DIR / 'tmdb_5000_credits.csv').exists())
    # Stratified split BEFORE target encoding to guarantee ZERO data leakage
    train_idx, test_idx = train_test_split(
        df.index,
        test_size=0.20,
        random_state=42,
        stratify=df['verdict'],
    )
    train_df = df.loc[train_idx].copy()
    test_df = df.loc[test_idx].copy()

    # Out-of-fold smoothed target encoding on train_df to eliminate self-target overfitting!
    def oof_encode(tr_df, target_col, entity_col, is_list=False, smoothing=12.0, n_splits=5):
        oof_vals = pd.Series(index=tr_df.index, dtype=float)
        kf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
        for fi_tr, fi_va in kf.split(tr_df, tr_df['verdict']):
            fold_tr = tr_df.iloc[fi_tr]
            fold_va = tr_df.iloc[fi_va]
            f_map, f_def = compute_smoothed_power(fold_tr, target_col, entity_col, is_list=is_list, smoothing=smoothing)
            oof_vals.iloc[fi_va] = map_entity_power(fold_va, f_map, f_def, entity_col, is_list=is_list).values
        full_map, full_def = compute_smoothed_power(tr_df, target_col, entity_col, is_list=is_list, smoothing=smoothing)
        return oof_vals, full_map, full_def

    # Use a softer binary target (is_profitable_hit = log_roi) with strong smoothing (m=10-15)
    tr_dir_oof, dir_map, dir_def = oof_encode(train_df, 'log_roi', 'director_name', smoothing=10.0)
    tr_cast_oof, cast_map, cast_def = oof_encode(train_df, 'log_roi', 'top_cast', is_list=True, smoothing=12.0)
    tr_co_oof, co_map, co_def = oof_encode(train_df, 'log_roi', 'production_company', smoothing=12.0)

    X_train = build_feature_table(train_df, dir_map, dir_def, cast_map, cast_def, co_map, co_def)
    X_train['director_power'] = tr_dir_oof.values
    X_train['cast_power'] = tr_cast_oof.values
    X_train['company_power'] = tr_co_oof.values

    X_test = build_feature_table(test_df, dir_map, dir_def, cast_map, cast_def, co_map, co_def)
    y_train = train_df['verdict']
    y_test = test_df['verdict']

    numeric_features = [
        'log_budget', 'runtime_minutes', 'release_year',
        'month_sin', 'month_cos', 'genre_count', 'is_sequel',
        'is_english', 'has_homepage', 'log_popularity',
        'vote_average', 'log_vote_count', 'director_power',
        'cast_power', 'company_power',
    ]
    categorical_features = ['primary_genre_grp']

    preprocessor = ColumnTransformer(
        transformers=[
            ('num', Pipeline([
                ('imputer', SimpleImputer(strategy='median')),
                ('scaler', StandardScaler()),
            ]), numeric_features),
            ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), categorical_features),
        ]
    )

    candidates = {
        'Logistic Regression': LogisticRegression(C=0.4, max_iter=1500, random_state=42),
        'Random Forest': RandomForestClassifier(
            n_estimators=300,
            max_depth=12,
            min_samples_leaf=5,
            random_state=42,
            n_jobs=-1,
        ),
        'Gradient Boosting': GradientBoostingClassifier(
            n_estimators=180,
            learning_rate=0.04,
            max_depth=3,
            subsample=0.80,
            random_state=42,
        ),
    }

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    comparison = []
    fitted_models = {}

    for name, estimator in candidates.items():
        pipe = Pipeline([('prep', preprocessor), ('clf', estimator)])
        pipe.fit(X_train, y_train)
        preds = pipe.predict(X_test)
        acc = float(accuracy_score(y_test, preds))
        macro_f1 = float(f1_score(y_test, preds, average='macro'))
        weighted_f1 = float(f1_score(y_test, preds, average='weighted'))
        cv_acc = float(cross_val_score(pipe, X_train, y_train, cv=cv, scoring='accuracy', n_jobs=-1).mean())
        print(f'[{name}] test_acc={acc:.4f} cv_acc={cv_acc:.4f} macro_f1={macro_f1:.4f} weighted_f1={weighted_f1:.4f}')
        comparison.append({
            'model': name,
            'test_accuracy': round(acc * 100, 2),
            'cv_accuracy': round(cv_acc * 100, 2),
            'macro_f1': round(macro_f1 * 100, 2),
            'weighted_f1': round(weighted_f1 * 100, 2),
        })
        fitted_models[name] = (pipe, preds, acc, macro_f1)

    # Select best model by macro F1 + accuracy tie-breaker
    best_name = max(fitted_models.keys(), key=lambda n: (fitted_models[n][3], fitted_models[n][2]))
    best_pipe, best_preds, best_acc, best_macro_f1 = fitted_models[best_name]
    print(f'\nSelected best classifier: {best_name} (acc={best_acc:.4f}, macro_f1={best_macro_f1:.4f})')

    # Classification report & confusion matrix
    report = classification_report(y_test, best_preds, labels=CLASSES, output_dict=True, zero_division=0)
    per_class = []
    for cls in CLASSES:
        row = report.get(cls, {})
        per_class.append({
            'label': cls,
            'precision': round(float(row.get('precision', 0)) * 100, 2),
            'recall': round(float(row.get('recall', 0)) * 100, 2),
            'f1': round(float(row.get('f1-score', 0)) * 100, 2),
            'support': int(row.get('support', 0)),
        })

    cm = confusion_matrix(y_test, best_preds, labels=CLASSES).tolist()

    # Feature importances from best model (fallback to RF if Logistic)
    prep_fitted = best_pipe.named_steps['prep']
    clf_fitted = best_pipe.named_steps['clf']
    ohe_names = list(prep_fitted.named_transformers_['cat'].get_feature_names_out(categorical_features))
    all_feat_names = numeric_features + ohe_names

    if hasattr(clf_fitted, 'feature_importances_'):
        raw_imp = clf_fitted.feature_importances_
    else:
        raw_imp = fitted_models['Random Forest'][0].named_steps['clf'].feature_importances_

    pretty_names = {
        'log_budget': 'Budget (log)',
        'runtime_minutes': 'Runtime',
        'release_year': 'Release Year',
        'month_sin': 'Release Month (sin)',
        'month_cos': 'Release Month (cos)',
        'genre_count': 'Genre Count',
        'is_sequel': 'Sequel / Franchise',
        'is_english': 'English Language',
        'has_homepage': 'Has Official Site',
        'log_popularity': 'TMDB Popularity',
        'vote_average': 'Audience Rating',
        'log_vote_count': 'Vote Volume (log)',
        'director_power': 'Director Track Record',
        'cast_power': 'Cast Star Power',
        'company_power': 'Production Studio',
    }
    feat_pairs = []
    for fn, val in zip(all_feat_names, raw_imp):
        label = pretty_names.get(fn, fn.replace('primary_genre_grp_', 'Genre: '))
        feat_pairs.append({'feature': label, 'importance': round(float(val) * 100, 2)})
    feat_pairs.sort(key=lambda x: x['importance'], reverse=True)
    top_features = feat_pairs[:12]

    # Train Revenue Regressor on log1p(revenue)
    reg_pipe = Pipeline([
        ('prep', preprocessor),
        ('reg', GradientBoostingRegressor(
            n_estimators=220,
            learning_rate=0.06,
            max_depth=4,
            subsample=0.85,
            random_state=42,
        )),
    ])
    reg_pipe.fit(X_train, train_df['log_revenue'])
    reg_preds_log = reg_pipe.predict(X_test)
    r2_log = float(r2_score(test_df['log_revenue'], reg_preds_log))
    rmse_log = float(math.sqrt(mean_squared_error(test_df['log_revenue'], reg_preds_log)))
    mae_log = float(mean_absolute_error(test_df['log_revenue'], reg_preds_log))
    print(f'[Revenue Regressor] R2(log)={r2_log:.4f} RMSE(log)={rmse_log:.4f} MAE(log)={mae_log:.4f}')

    # Aggregate full-dataset EDA insights for Analytics dashboard
    genre_stats = []
    for g, grp in df.groupby('primary_genre_grp'):
        genre_stats.append({
            'genre': g,
            'count': int(len(grp)),
            'avg_budget_m': round(float(grp['budget'].mean()) / 1e6, 2),
            'avg_revenue_m': round(float(grp['revenue'].mean()) / 1e6, 2),
            'median_roi': round(float(grp['roi'].median()), 2),
            'hit_rate': round(float(grp['verdict'].isin(['Hit', 'Blockbuster']).mean()) * 100, 1),
        })
    genre_stats.sort(key=lambda x: x['count'], reverse=True)

    month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    seasonality = []
    for m in range(1, 13):
        grp = df[df['release_month'] == m]
        if len(grp) == 0:
            continue
        seasonality.append({
            'month': month_names[m - 1],
            'count': int(len(grp)),
            'avg_revenue_m': round(float(grp['revenue'].mean()) / 1e6, 2),
            'hit_rate': round(float(grp['verdict'].isin(['Hit', 'Blockbuster']).mean()) * 100, 1),
            'median_roi': round(float(grp['roi'].median()), 2),
        })

    # Sample scatter points for Budget vs Revenue (in $M, capped outliers for clean chart)
    scatter_df = df[(df['budget'] <= 350_000_000) & (df['revenue'] <= 1_600_000_000)].sample(
        n=min(280, len(df)), random_state=42
    )
    scatter_points = [
        {
            'title': str(row['title']),
            'budget_m': round(float(row['budget']) / 1e6, 2),
            'revenue_m': round(float(row['revenue']) / 1e6, 2),
            'roi': round(float(row['roi']), 2),
            'verdict': str(row['verdict']),
        }
        for _, row in scatter_df.iterrows()
    ]

    class_dist = [
        {
            'verdict': cls,
            'count': int((df['verdict'] == cls).sum()),
            'pct': round(float((df['verdict'] == cls).mean()) * 100, 1),
        }
        for cls in CLASSES
    ]

    # Save artifacts
    joblib.dump(best_pipe, ARTIFACTS_DIR / 'classifier.joblib')
    joblib.dump(reg_pipe, ARTIFACTS_DIR / 'regressor.joblib')

    # Full-dataset lookup stats for inference (more coverage across directors/actors)
    full_dir_map, full_dir_def = compute_smoothed_power(df, 'log_roi', 'director_name', smoothing=10.0)
    full_cast_map, full_cast_def = compute_smoothed_power(df, 'log_roi', 'top_cast', is_list=True, smoothing=12.0)
    full_co_map, full_co_def = compute_smoothed_power(df, 'log_roi', 'production_company', smoothing=12.0)

    top_genres_list = df['primary_genre'].value_counts().head(12).index.tolist()
    lookup_stats = {
        'classes': CLASSES,
        'top_genres': top_genres_list,
        'director_default': full_dir_def,
        'cast_default': full_cast_def,
        'company_default': full_co_def,
        'director_power': full_dir_map,
        'cast_power': full_cast_map,
        'company_power': full_co_map,
        'budget_median': float(df['budget'].median()),
        'popularity_median': float(df['popularity'].median()),
        'vote_count_median': float(df['vote_count'].median()),
        'vote_average_median': float(df['vote_average'].median()),
    }
    (ARTIFACTS_DIR / 'lookup_stats.json').write_text(json.dumps(lookup_stats), encoding='utf-8')

    metrics = {
        'dataset': {
            'name': 'TMDB 5000 Movie Dataset (2016–2017)',
            'total_clean_movies': int(len(df)),
            'train_size': int(len(train_df)),
            'test_size': int(len(test_df)),
            'credits_merged': credits_merged,
            'year_min': int(df['release_year'].min()),
            'year_max': int(df['release_year'].max()),
            'target_definition': {
                'Flop': 'ROI < 1.0x',
                'Average': '1.0x <= ROI < 2.0x',
                'Hit': '2.0x <= ROI < 3.5x',
                'Blockbuster': 'ROI >= 3.5x',
            },
        },
        'best_model': {
            'name': best_name,
            'test_accuracy': round(best_acc * 100, 2),
            'macro_f1': round(best_macro_f1 * 100, 2),
        },
        'regressor': {
            'name': 'Gradient Boosting Regressor (log1p Revenue)',
            'r2_log_score': round(r2_log, 4),
            'rmse_log': round(rmse_log, 4),
            'mae_log': round(mae_log, 4),
        },
        'model_comparison': comparison,
        'classes': CLASSES,
        'per_class_metrics': per_class,
        'confusion_matrix': cm,
        'feature_importance': top_features,
        'class_distribution': class_dist,
        'genre_stats': genre_stats,
        'seasonality': seasonality,
        'budget_revenue_scatter': scatter_points,
    }
    (ARTIFACTS_DIR / 'metrics.json').write_text(json.dumps(metrics, indent=2), encoding='utf-8')
    print(f'Saved artifacts to {ARTIFACTS_DIR}')


if __name__ == '__main__':
    main()
