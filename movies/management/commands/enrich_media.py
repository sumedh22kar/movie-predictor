"""
Enrich Movies, Directors, and Stars with real, verified image URLs and
YouTube trailer links from official public datasets & Wikimedia API:
  1. TMDB CDN poster URLs from ml_data/tmdb_posters_weaviate.csv (exact tmdb_id match)
  2. Official GroupLens MovieLens YouTube trailer IDs (exact tmdb_id match via links.csv)
  3. Real Wikimedia Commons portraits for broken legacy people + top directors/actors
  4. Verified fixes for broken legacy movie posters and Michael Chaves's wrong photo

Usage:
  python manage.py enrich_media
"""

from __future__ import annotations

import pandas as pd
import requests
from django.conf import settings
from django.core.management.base import BaseCommand

from movies.models import Director, Movies, Star

TMDB_IMG_BASE = 'https://image.tmdb.org/t/p/w500'
WIKI_API = 'https://en.wikipedia.org/w/api.php'
HEADERS = {'User-Agent': 'ST-Movie-Success-Prediction/1.0 (graduation project)'}


def fetch_wiki_thumbs(names: list[str]) -> dict[str, str]:
    """Batch-fetch Wikimedia Commons thumbnail URLs (20 titles per API call)."""
    results: dict[str, str] = {}
    unique = list(dict.fromkeys([n.strip() for n in names if n and n.strip()]))
    for i in range(0, len(unique), 20):
        batch = unique[i:i + 20]
        try:
            resp = requests.get(
                WIKI_API,
                params={
                    'action': 'query',
                    'format': 'json',
                    'redirects': 1,
                    'prop': 'pageimages',
                    'piprop': 'thumbnail',
                    'pithumbsize': 400,
                    'titles': '|'.join(batch),
                },
                headers=HEADERS,
                timeout=12,
            )
            if resp.status_code != 200:
                continue
            data = resp.json()
            q = data.get('query', {})
            norm_map = {n['to']: n['from'] for n in q.get('normalized', [])}
            redir_map = {r['to']: r['from'] for r in q.get('redirects', [])}
            for page in q.get('pages', {}).values():
                thumb = page.get('thumbnail', {}).get('source')
                if not thumb:
                    continue
                title = page.get('title', '')
                orig = title
                if orig in redir_map:
                    orig = redir_map[orig]
                if orig in norm_map:
                    orig = norm_map[orig]
                results[orig] = thumb
                results[title] = thumb
        except Exception as exc:
            print(f'  Wiki batch error: {exc}')
    return results


def url_is_alive(url: str) -> bool:
    if not url or not url.startswith('http'):
        return False
    try:
        r = requests.head(url, timeout=6, allow_redirects=True, headers={'User-Agent': 'Mozilla/5.0'})
        return r.status_code < 400
    except Exception:
        return False


def verify_youtube_id(yt_id: str) -> bool:
    try:
        r = requests.get(
            'https://www.youtube.com/oembed',
            params={'url': f'https://www.youtube.com/watch?v={yt_id}', 'format': 'json'},
            timeout=6,
        )
        return r.status_code == 200
    except Exception:
        return False


class Command(BaseCommand):
    help = 'Enrich movies with real TMDB poster URLs, YouTube trailer links, and Wikimedia photos.'

    def handle(self, *args, **options):
        data_dir = settings.ML_DATA_DIR
        posters_updated = 0
        trailers_updated = 0
        people_updated = 0

        # 1. Exact TMDB poster_path mapping
        posters_csv = data_dir / 'tmdb_posters_weaviate.csv'
        if posters_csv.exists():
            pdf = pd.read_csv(posters_csv)
            pdf['id'] = pd.to_numeric(pdf['id'], errors='coerce')
            pdf = pdf.dropna(subset=['id', 'poster_path']).copy()
            pdf['id'] = pdf['id'].astype(int)
            poster_map = {
                int(r.id): f"{TMDB_IMG_BASE}{str(r.poster_path).strip()}"
                for r in pdf.itertuples()
                if str(r.poster_path).strip().startswith('/')
            }
            for m in Movies.objects.filter(tmdb_id__isnull=False):
                url = poster_map.get(m.tmdb_id)
                if url and (not m.image or not str(m.image).startswith('http')):
                    m.image = url
                    m.save(update_fields=['image'])
                    posters_updated += 1
        self.stdout.write(f'Updated {posters_updated} TMDB movie posters.')

        # 2. Exact GroupLens MovieLens YouTube trailers (via tmdbId -> movieId -> youtubeId)
        yt_csv = data_dir / 'ml-youtube.csv'
        links_csv = data_dir / 'movielens-links.csv'
        if yt_csv.exists() and links_csv.exists():
            yt_df = pd.read_csv(yt_csv)
            links_df = pd.read_csv(links_csv).dropna(subset=['tmdbId']).copy()
            links_df['tmdbId'] = links_df['tmdbId'].astype(int)
            merged = links_df.merge(yt_df[['movieId', 'youtubeId']], on='movieId', how='inner')
            trailer_map = {
                int(r.tmdbId): f"https://www.youtube.com/watch?v={str(r.youtubeId).strip()}"
                for r in merged.drop_duplicates(subset=['tmdbId']).itertuples()
            }
            for m in Movies.objects.filter(tmdb_id__isnull=False):
                if not m.yt_trailer_url and m.tmdb_id in trailer_map:
                    m.yt_trailer_url = trailer_map[m.tmdb_id]
                    m.yt_trailer_title = f'{m.name} ({m.year}) — Official Trailer'
                    m.save(update_fields=['yt_trailer_url', 'yt_trailer_title'])
                    trailers_updated += 1

        # 2b. Verify & fill Deadpool (2016) trailer specifically if missing
        deadpool = Movies.objects.filter(tmdb_id=293660).first()
        if deadpool and not deadpool.yt_trailer_url:
            if verify_youtube_id('ONHBaC-pfsk'):
                deadpool.yt_trailer_url = 'https://www.youtube.com/watch?v=ONHBaC-pfsk'
                deadpool.yt_trailer_title = 'Deadpool (2016) — Official Trailer'
                deadpool.save(update_fields=['yt_trailer_url', 'yt_trailer_title'])
                trailers_updated += 1
        self.stdout.write(f'Updated {trailers_updated} YouTube trailer URLs.')

        # 3. Replace known broken/wrong legacy movie posters
        white_crow = Movies.objects.filter(id=39, name__icontains='White Crow').first()
        if white_crow:
            wc_url = 'https://upload.wikimedia.org/wikipedia/en/7/76/The_White_Crow_film_poster.png'
            if url_is_alive(wc_url):
                white_crow.image = wc_url
                white_crow.save(update_fields=['image'])
                self.stdout.write('Replaced broken poster for The White Crow.')

        high_on_hog = Movies.objects.filter(id=38, name__icontains='High on the Hog').first()
        if high_on_hog and not url_is_alive(str(high_on_hog.image)):
            high_on_hog.image = ''
            high_on_hog.save(update_fields=['image'])
            self.stdout.write('Cleared dead poster URL for High on the Hog (clean fallback card active).')

        # 4. Fix broken/wrong legacy Directors (incl. Michael Chaves wrong Minion image!) + enrich top 60 Directors
        top_directors = list(Director.objects.order_by('-movie_count', 'd_name')[:60])
        legacy_fix_directors = list(Director.objects.filter(id__in=[28, 31, 37]))
        dir_pool = {d.id: d for d in (top_directors + legacy_fix_directors)}.values()
        dir_names_needed = [
            d.d_name for d in dir_pool
            if d.d_name and d.d_name != 'abcd' and (not d.d_img or d.id in (28, 31, 37))
        ]
        dir_thumbs = fetch_wiki_thumbs(dir_names_needed)
        for d in dir_pool:
            if d.id in (28, 31, 37):
                # Replace wrong/dead URL with real portrait if found, otherwise clear so clean avatar shows
                new_url = dir_thumbs.get(d.d_name, '')
                d.d_img = new_url
                d.save(update_fields=['d_img'])
                if new_url:
                    people_updated += 1
            elif not d.d_img and d.d_name in dir_thumbs:
                d.d_img = dir_thumbs[d.d_name]
                d.save(update_fields=['d_img'])
                people_updated += 1

        # 5. Clear dead legacy Star images + enrich top 80 Stars with real Wikimedia portraits
        broken_star_ids = [106, 115, 120, 121, 137, 138, 142]
        top_stars = list(Star.objects.order_by('-movie_count', 's_name')[:80])
        legacy_fix_stars = list(Star.objects.filter(id__in=broken_star_ids))
        star_pool = {s.id: s for s in (top_stars + legacy_fix_stars)}.values()
        star_names_needed = [
            s.s_name for s in star_pool
            if s.s_name and (not s.star_img or s.id in broken_star_ids)
        ]
        star_thumbs = fetch_wiki_thumbs(star_names_needed)
        for s in star_pool:
            if s.id in broken_star_ids:
                new_url = star_thumbs.get(s.s_name, '')
                s.star_img = new_url
                s.save(update_fields=['star_img'])
                if new_url:
                    people_updated += 1
            elif not s.star_img and s.s_name in star_thumbs:
                s.star_img = star_thumbs[s.s_name]
                s.save(update_fields=['star_img'])
                people_updated += 1

        self.stdout.write(self.style.SUCCESS(
            f'Done! Posters={Movies.objects.exclude(image="").count()}/{Movies.objects.count()} | '
            f'Trailers={Movies.objects.exclude(yt_trailer_url="").count()}/{Movies.objects.count()} | '
            f'Directors w/ photo={Director.objects.exclude(d_img="").exclude(d_img__isnull=True).count()}/{Director.objects.count()} | '
            f'Stars w/ photo={Star.objects.exclude(star_img="").exclude(star_img__isnull=True).count()}/{Star.objects.count()} | '
            f'People updated this run={people_updated}'
        ))
