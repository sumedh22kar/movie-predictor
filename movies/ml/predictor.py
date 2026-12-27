"""
Inference service for trained TMDB 5000 ML models + fixed legacy 2019 heuristic.
"""

from __future__ import annotations

import json
import math
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

ARTIFACTS_DIR = Path(__file__).resolve().parent / 'artifacts'
CLASSES = ['Flop', 'Average', 'Hit', 'Blockbuster']
SEQUEL_PATTERN = re.compile(
    r'(\b(2|3|4|5|6|7|8|9|II|III|IV|V|VI|Part\s+\w+|Chapter\s+\w+|Returns|Reloaded|'
    r'Revolutions|Resurrections|Rise of|Dawn of|War for|Revenge|Again|Forever|'
    r'Origins|Final Chapter|Endgame)\b|:\s)',
    re.IGNORECASE,
)


@lru_cache(maxsize=1)
def _load_artifacts():
    clf = joblib.load(ARTIFACTS_DIR / 'classifier.joblib')
    reg = joblib.load(ARTIFACTS_DIR / 'regressor.joblib')
    stats = json.loads((ARTIFACTS_DIR / 'lookup_stats.json').read_text(encoding='utf-8'))
    return clf, reg, stats


@lru_cache(maxsize=1)
def load_metrics() -> dict[str, Any]:
    path = ARTIFACTS_DIR / 'metrics.json'
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding='utf-8'))


def is_model_ready() -> bool:
    return (
        (ARTIFACTS_DIR / 'classifier.joblib').exists()
        and (ARTIFACTS_DIR / 'regressor.joblib').exists()
        and (ARTIFACTS_DIR / 'lookup_stats.json').exists()
    )


def _class_score_index(probs: dict[str, float]) -> float:
    weights = {'Flop': 15.0, 'Average': 45.0, 'Hit': 75.0, 'Blockbuster': 98.0}
    return round(sum(probs.get(c, 0.0) / 100.0 * w for c, w in weights.items()), 1)


def predict_movie(payload: dict[str, Any]) -> dict[str, Any]:
    if not is_model_ready():
        return {
            'verdict': 'Average',
            'score': 50.0,
            'confidence': 0.0,
            'probabilities': {'Flop': 25.0, 'Average': 25.0, 'Hit': 25.0, 'Blockbuster': 25.0},
            'predicted_revenue': 0,
            'predicted_roi': 0.0,
            'factors': [],
        }

    clf, reg, stats = _load_artifacts()

    title = str(payload.get('title') or '').strip()
    budget = max(float(payload.get('budget') or stats.get('budget_median', 15_000_000)), 100_000.0)
    runtime_minutes = float(np.clip(float(payload.get('runtime_minutes') or 108), 40, 240))
    release_month = int(np.clip(int(payload.get('release_month') or 6), 1, 12))
    release_year = int(np.clip(int(payload.get('release_year') or 2022), 1920, 2030))
    genre_count = int(np.clip(int(payload.get('genre_count') or 2), 1, 6))
    language = str(payload.get('language') or 'en').strip().lower()
    primary_genre = str(payload.get('primary_genre') or 'Drama').strip()
    primary_genre_grp = primary_genre if primary_genre in stats['top_genres'] else 'Other'

    if payload.get('is_sequel') is None:
        is_sequel = 1 if SEQUEL_PATTERN.search(title) else 0
    else:
        is_sequel = 1 if payload.get('is_sequel') else 0

    is_english = 1 if language == 'en' else 0
    has_homepage = 1 if payload.get('has_homepage', True) else 0

    popularity = max(float(payload.get('expected_popularity') if payload.get('expected_popularity') is not None else stats['popularity_median']), 0.0)
    vote_average = float(np.clip(float(payload.get('expected_rating') if payload.get('expected_rating') is not None else stats['vote_average_median']), 0.0, 10.0))
    vote_count = max(float(payload.get('expected_votes') if payload.get('expected_votes') is not None else stats['vote_count_median']), 0.0)

    director_name = str(payload.get('director_name') or '').strip()
    dir_def = float(stats['director_default'])
    dir_power = float(stats['director_power'].get(director_name, dir_def))

    cast_names = payload.get('cast_names') or []
    if not cast_names and payload.get('lead_actor_name'):
        cast_names = [s.strip() for s in str(payload['lead_actor_name']).split(',') if s.strip()]
    cast_def = float(stats['cast_default'])
    if cast_names:
        cast_power = float(np.mean([stats['cast_power'].get(n, cast_def) for n in cast_names[:3]]))
    else:
        cast_power = cast_def

    company_name = str(payload.get('production_company') or '').strip()
    co_def = float(stats['company_default'])
    co_power = float(stats['company_power'].get(company_name, co_def))

    row = pd.DataFrame([{
        'log_budget': math.log1p(budget),
        'runtime_minutes': runtime_minutes,
        'release_year': release_year,
        'month_sin': math.sin(2 * math.pi * release_month / 12.0),
        'month_cos': math.cos(2 * math.pi * release_month / 12.0),
        'genre_count': genre_count,
        'is_sequel': is_sequel,
        'is_english': is_english,
        'has_homepage': has_homepage,
        'log_popularity': math.log1p(popularity),
        'vote_average': vote_average,
        'log_vote_count': math.log1p(vote_count),
        'director_power': dir_power,
        'cast_power': cast_power,
        'company_power': co_power,
        'primary_genre_grp': primary_genre_grp,
    }])

    clf_classes = list(clf.classes_)
    proba_arr = clf.predict_proba(row)[0]
    raw_probs = {c: 0.0 for c in CLASSES}
    for cls_name, p in zip(clf_classes, proba_arr):
        raw_probs[str(cls_name)] = round(float(p) * 100, 1)

    verdict = max(raw_probs.items(), key=lambda kv: kv[1])[0]
    confidence = raw_probs[verdict]
    score = _class_score_index(raw_probs)

    pred_log_rev = float(reg.predict(row)[0])
    pred_rev = max(int(round(math.expm1(max(pred_log_rev, 0.0)))), 100_000)
    pred_roi = round(pred_rev / budget, 2)

    # Human-readable factor drivers
    factors = []
    if dir_power > dir_def + 0.08:
        factors.append({'label': f'Director ({director_name or "Selected"})', 'impact': 'positive', 'detail': 'Strong historical ROI above dataset average'})
    elif dir_power < dir_def - 0.08:
        factors.append({'label': f'Director ({director_name or "Selected"})', 'impact': 'negative', 'detail': 'Below-average historical ROI'})
    else:
        factors.append({'label': 'Director Track Record', 'impact': 'neutral', 'detail': 'Close to baseline average'})

    if cast_power > cast_def + 0.07:
        factors.append({'label': 'Cast Star Power', 'impact': 'positive', 'detail': 'Lead cast averages higher box-office returns'})
    elif cast_power < cast_def - 0.07:
        factors.append({'label': 'Cast Star Power', 'impact': 'negative', 'detail': 'Cast track record below baseline'})

    if popularity >= stats['popularity_median'] * 1.5:
        factors.append({'label': 'Audience Buzz / Popularity', 'impact': 'positive', 'detail': f'High pre-release interest ({popularity:.1f})'})
    elif popularity < stats['popularity_median'] * 0.6:
        factors.append({'label': 'Audience Buzz / Popularity', 'impact': 'negative', 'detail': f'Low buzz ({popularity:.1f}) relative to hits'})

    if vote_average >= 7.2:
        factors.append({'label': 'Audience Rating', 'impact': 'positive', 'detail': f'Strong expected reception ({vote_average:.1f}/10)'})
    elif vote_average < 5.8:
        factors.append({'label': 'Audience Rating', 'impact': 'negative', 'detail': f'Weak expected reception ({vote_average:.1f}/10)'})

    if release_month in (5, 6, 7, 11, 12):
        factors.append({'label': 'Release Window', 'impact': 'positive', 'detail': 'Peak summer/holiday box-office season'})
    elif release_month in (1, 2, 9):
        factors.append({'label': 'Release Window', 'impact': 'negative', 'detail': 'Historically slower box-office month'})

    if is_sequel:
        factors.append({'label': 'Franchise / Sequel Boost', 'impact': 'positive', 'detail': 'Built-in audience recognition'})

    if budget > 120_000_000:
        factors.append({'label': 'High Budget Risk', 'impact': 'neutral', 'detail': f'Requires ${budget * 2 / 1e6:.0f}M+ to reach Hit (2x ROI)'})

    return {
        'verdict': verdict,
        'score': score,
        'confidence': confidence,
        'probabilities': raw_probs,
        'predicted_revenue': pred_rev,
        'predicted_roi': pred_roi,
        'factors': factors,
    }


def legacy_heuristic_score(movie) -> dict[str, Any]:
    """
    Boundary-safe version of the original 2019 rule-based heuristic so we can
    safely compare Old 2019 Rule vs. New ML Model without UnboundLocalError.
    """
    director_w = float(movie.director.weight) if movie.director and movie.director.weight is not None else 0.0
    if director_w < 20:
        d = 0.3
    elif director_w < 40:
        d = 0.5
    elif director_w <= 60:
        d = 0.7
    else:
        d = 1.0

    yt_view = int(movie.yt_trailer_views or 0)
    if yt_view < 20_000_000:
        ytv = 0.3
    elif yt_view < 50_000_000:
        ytv = 0.5
    elif yt_view <= 100_000_000:
        ytv = 0.7
    else:
        ytv = 1.0

    ph_c = int(movie.ph_credit) if movie.ph_credit is not None else 0
    if ph_c < 20:
        phc = 0.3
    elif ph_c < 40:
        phc = 0.5
    elif ph_c <= 60:
        phc = 0.7
    else:
        phc = 1.0

    imdb_meta = int(movie.imdb_meta or 0)
    if imdb_meta < 40:
        imdb = 0.3
    elif imdb_meta < 60:
        imdb = 0.5
    elif imdb_meta <= 80:
        imdb = 0.7
    else:
        imdb = 1.0

    result = (d + ytv + phc + imdb) / 4.0

    if result < 0.2:
        pr = 'Disaster'
    elif result < 0.4:
        pr = 'Flop'
    elif result < 0.5:
        pr = 'Average'
    elif result < 0.6:
        pr = 'Hit'
    elif result <= 0.8:
        pr = 'Super Hit'
    else:
        pr = 'Blockbuster'

    return {
        'verdict': pr,
        'score': round(result * 100, 1),
        'raw_avg': round(result, 3),
        'components': {'director': d, 'trailer_views': ytv, 'production_house': phc, 'imdb_meta': imdb},
    }
