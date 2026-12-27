"""
Management command to import TMDB 5000 movies, directors, cast, and genres
into Django's database, run the trained ML model over all movies, and
compute rich aggregate stats on Genre / Director / Star models.

Usage:
  python manage.py seed_tmdb --limit 600
"""

from __future__ import annotations

import json
import math
from collections import defaultdict

import pandas as pd
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from movies.ml.predictor import predict_movie
from movies.ml.train import is_sequel_title, roi_to_verdict, safe_json_list
from movies.models import Director, Genre, Movies, Star


class Command(BaseCommand):
    help = 'Seed the database with top TMDB 5000 movies and run ML predictions on all records.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--limit',
            type=int,
            default=600,
            help='Number of top TMDB movies (by popularity & revenue) to import.',
        )

    def handle(self, *args, **options):
        limit = options['limit']
        movies_path = settings.ML_DATA_DIR / 'tmdb_5000_movies.csv'
        credits_path = settings.ML_DATA_DIR / 'tmdb_5000_credits.csv'

        if not movies_path.exists():
            self.stderr.write(f'Missing {movies_path}')
            return

        self.stdout.write(f'Loading TMDB 5000 CSV (top {limit} movies)...')
        movies_df = pd.read_csv(movies_path)
        if credits_path.exists():
            credits_df = pd.read_csv(credits_path).rename(columns={'movie_id': 'id'})
            df = movies_df.merge(credits_df[['id', 'cast', 'crew']], on='id', how='left')
        else:
            df = movies_df.copy()
            df['cast'] = '[]'
            df['crew'] = '[]'

        # Clean valid budget & revenue rows and pick top `limit` recognizable movies
        df = df[(df['budget'] >= 100_000) & (df['revenue'] >= 100_000)].copy()
        df = df.drop_duplicates(subset=['id'])
        df = df.sort_values(by=['vote_count', 'popularity'], ascending=False).head(limit)

        genre_cache = {g.g_name: g for g in Genre.objects.all()}
        dir_cache = {d.d_name: d for d in Director.objects.all()}
        star_cache = {s.s_name: s for s in Star.objects.all()}

        imported = 0
        with transaction.atomic():
            for _, row in df.iterrows():
                tmdb_id = int(row['id'])
                title = str(row.get('title') or '').strip()
                if not title:
                    continue

                parsed_date = pd.to_datetime(row.get('release_date'), errors='coerce')
                rel_date = parsed_date.date() if pd.notna(parsed_date) else None
                year = int(parsed_date.year) if pd.notna(parsed_date) else 2010
                month = int(parsed_date.month) if pd.notna(parsed_date) else 6

                runtime_min = int(float(row['runtime'])) if pd.notna(row.get('runtime')) and float(row['runtime']) > 0 else 105
                budget = int(row['budget'])
                revenue = int(row['revenue'])
                roi = round(revenue / budget, 2)
                actual_verdict = roi_to_verdict(roi)
                popularity = round(float(row.get('popularity') or 0.0), 2)
                vote_avg = round(float(row.get('vote_average') or 0.0), 2)
                vote_count = int(row.get('vote_count') or 0)
                lang = str(row.get('original_language') or 'en')[:16]
                outline = str(row.get('overview') or '') if pd.notna(row.get('overview')) else ''
                tagline = str(row.get('tagline') or '')[:350] if pd.notna(row.get('tagline')) else ''
                sequel = bool(is_sequel_title(title))

                genres_list = [g.get('name', '').strip() for g in safe_json_list(row.get('genres')) if g.get('name')]
                primary_genre = genres_list[0] if genres_list else 'Drama'
                companies = [c.get('name', '').strip() for c in safe_json_list(row.get('production_companies')) if c.get('name')]
                company = companies[0] if companies else 'Independent'

                # Director
                director_name = 'Unknown'
                director_tmdb_id = None
                for person in safe_json_list(row.get('crew')):
                    if person.get('job') == 'Director' and person.get('name'):
                        director_name = person['name'].strip()
                        director_tmdb_id = person.get('id')
                        break

                director_obj = None
                if director_name != 'Unknown':
                    director_obj = dir_cache.get(director_name)
                    if not director_obj:
                        director_obj = Director.objects.create(
                            d_name=director_name[:120],
                            director_link=f'https://www.themoviedb.org/person/{director_tmdb_id}' if director_tmdb_id else '',
                            weight=10.0,
                            tmdb_id=director_tmdb_id,
                            about=f'Director featured in the TMDB 5000 Movie Dataset.',
                        )
                        dir_cache[director_name] = director_obj

                # Top 4 Cast
                cast_objs = []
                cast_names = []
                for person in safe_json_list(row.get('cast'))[:4]:
                    cname = str(person.get('name') or '').strip()
                    if not cname:
                        continue
                    cast_names.append(cname)
                    star_obj = star_cache.get(cname)
                    if not star_obj:
                        ctid = person.get('id')
                        star_obj = Star.objects.create(
                            s_name=cname[:120],
                            star_link=f'https://www.themoviedb.org/person/{ctid}' if ctid else '',
                            weight=10.0,
                            tmdb_id=ctid,
                            about=f'Cast member featured in the TMDB 5000 Movie Dataset.',
                        )
                        star_cache[cname] = star_obj
                    cast_objs.append(star_obj)

                # Genres
                genre_objs = []
                for gname in genres_list:
                    gobj = genre_cache.get(gname)
                    if not gobj:
                        gobj = Genre.objects.create(
                            g_name=gname[:60],
                            slug=slugify(gname),
                            weight=1.0,
                            about=f'{gname} films analyzed in the Movie Success Prediction System.',
                        )
                        genre_cache[gname] = gobj
                    genre_objs.append(gobj)

                # Predict with trained ML model
                pred = predict_movie({
                    'title': title,
                    'budget': budget,
                    'runtime_minutes': runtime_min,
                    'release_month': month,
                    'release_year': year,
                    'genre_count': len(genres_list) or 1,
                    'language': lang,
                    'primary_genre': primary_genre,
                    'is_sequel': sequel,
                    'expected_popularity': popularity,
                    'expected_rating': vote_avg,
                    'expected_votes': vote_count,
                    'director_name': director_name if director_name != 'Unknown' else '',
                    'cast_names': cast_names[:3],
                    'production_company': company,
                })

                # Keep existing movie if tmdb_id already imported
                movie_obj, created = Movies.objects.update_or_create(
                    tmdb_id=tmdb_id,
                    defaults={
                        'name': title[:250],
                        'year': year,
                        'link': f'https://www.themoviedb.org/movie/{tmdb_id}',
                        'director': director_obj,
                        'outline': outline,
                        'tagline': tagline,
                        'imdb_meta': int(round(vote_avg * 10)),
                        'primary_genre': primary_genre[:60],
                        'runtime': f'{runtime_min} min',
                        'runtime_minutes': runtime_min,
                        'release_date': rel_date,
                        'release_month': month,
                        'language': lang,
                        'budget': budget,
                        'revenue': revenue,
                        'roi': roi,
                        'popularity': popularity,
                        'vote_average': vote_avg,
                        'vote_count': vote_count,
                        'is_sequel': sequel,
                        'production_company': company[:200],
                        'yt_trailer_uploader': company[:200],
                        'source': 'tmdb',
                        'predicted_verdict': pred['verdict'],
                        'predicted_score': pred['score'],
                        'predicted_confidence': pred['confidence'],
                        'predicted_revenue': pred['predicted_revenue'],
                        'actual_verdict': actual_verdict,
                    },
                )
                movie_obj.genres.set(genre_objs)
                movie_obj.stars.set(cast_objs)
                if created:
                    imported += 1

        # Enrich legacy movies (without overwriting their poster/trailer!) with ML predictions
        self.stdout.write('Scoring legacy movies with trained ML model...')
        for lm in Movies.objects.filter(source='legacy').select_related('director').prefetch_related('genres', 'stars'):
            runtime_num = 105
            digits = ''.join(ch for ch in str(lm.runtime or '') if ch.isdigit())
            if digits:
                runtime_num = max(40, min(240, int(digits)))
            g_list = list(lm.genres.all())
            p_genre = g_list[0].g_name if g_list else 'Drama'
            est_budget = lm.budget if lm.budget > 0 else 45_000_000
            est_rating = lm.vote_average if lm.vote_average > 0 else (lm.imdb_meta / 10.0 if lm.imdb_meta > 0 else 6.5)
            est_pop = lm.popularity if lm.popularity > 0 else min(max(math.log1p(lm.yt_trailer_views or 1) * 4.0, 5.0), 120.0)
            est_votes = lm.vote_count if lm.vote_count > 0 else max(int((lm.yt_trailer_views or 0) / 8000), 150)

            pred = predict_movie({
                'title': lm.name,
                'budget': est_budget,
                'runtime_minutes': runtime_num,
                'release_month': lm.release_month or 6,
                'release_year': lm.year or 2019,
                'genre_count': len(g_list) or 1,
                'language': lm.language or 'en',
                'primary_genre': p_genre,
                'expected_popularity': est_pop,
                'expected_rating': est_rating,
                'expected_votes': est_votes,
                'director_name': lm.director.d_name if lm.director else '',
                'cast_names': [s.s_name for s in lm.stars.all()[:3]],
                'production_company': lm.yt_trailer_uploader or '',
            })
            lm.primary_genre = p_genre
            lm.runtime_minutes = runtime_num
            lm.predicted_verdict = pred['verdict']
            lm.predicted_score = pred['score']
            lm.predicted_confidence = pred['confidence']
            lm.predicted_revenue = pred['predicted_revenue']
            lm.save(update_fields=[
                'primary_genre', 'runtime_minutes',
                'predicted_verdict', 'predicted_score',
                'predicted_confidence', 'predicted_revenue',
            ])

        # Recompute aggregate stats for Genre, Director, Star
        self.stdout.write('Recomputing Genre, Director, and Star statistics...')
        for g in Genre.objects.all():
            g_movies = g.movies.all()
            cnt = g_movies.count()
            g.slug = g.slug or slugify(g.g_name)
            g.movie_count = cnt
            budgeted = [m for m in g_movies if m.budget > 0 and m.revenue > 0]
            if budgeted:
                g.avg_budget = int(sum(m.budget for m in budgeted) / len(budgeted))
                g.avg_revenue = int(sum(m.revenue for m in budgeted) / len(budgeted))
                hits = sum(1 for m in budgeted if m.actual_verdict in ('Hit', 'Blockbuster'))
                g.hit_rate = round(hits / len(budgeted) * 100, 1)
                g.weight = round(sum(m.roi for m in budgeted) / len(budgeted), 3)
            g.save()

        for d in Director.objects.all():
            d_movies = list(d.directed_movies.all())
            d.movie_count = len(d_movies)
            budgeted = [m for m in d_movies if m.roi > 0]
            if budgeted:
                d.avg_movie_roi = round(sum(m.roi for m in budgeted) / len(budgeted), 2)
                if d.weight in (0, 10):
                    d.weight = round(d.avg_movie_roi * 10, 3)
            d.save(update_fields=['movie_count', 'avg_movie_roi', 'weight'])

        for s in Star.objects.all():
            s_movies = list(s.movies.all())
            s.movie_count = len(s_movies)
            budgeted = [m for m in s_movies if m.roi > 0]
            if budgeted:
                s.avg_movie_roi = round(sum(m.roi for m in budgeted) / len(budgeted), 2)
                if s.weight in (0, 10):
                    s.weight = round(s.avg_movie_roi * 10, 3)
            s.save(update_fields=['movie_count', 'avg_movie_roi', 'weight'])

        self.stdout.write(self.style.SUCCESS(
            f'Seed complete! Imported {imported} new TMDB movies (total movies in DB: {Movies.objects.count()}).'
        ))
