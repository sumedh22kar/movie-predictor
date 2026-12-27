"""
Fetch real, official movie posters from Wikipedia infoboxes via batched
MediaWiki API calls (20 titles per request, polite single-threaded — zero 429s!).

Usage:
  python manage.py enrich_posters_wiki
"""

from __future__ import annotations

import re
import time

import requests
from django.core.management.base import BaseCommand
from django.db.models import Q

from movies.models import Movies

WIKI_API = 'https://en.wikipedia.org/w/api.php'
HEADERS = {'User-Agent': 'ST-Movie-Success-Prediction/1.0 (student graduation project)'}


def _clean_img_url(url: str) -> str:
    return url.split('?', 1)[0].strip() if url else ''


def _extract_infobox_image(wikitext: str) -> str:
    txt = re.sub(r'<!--.*?-->', '', wikitext, flags=re.DOTALL)
    for pat in (
        r'\|\s*image\s*=\s*([^\|\n<{}]+)',
        r'\|\s*poster\s*=\s*([^\|\n<{}]+)',
    ):
        m = re.search(pat, txt, re.IGNORECASE)
        if not m:
            continue
        raw = m.group(1).strip()
        raw = re.sub(r'^\[\[|\]\]$', '', raw).strip().split('|', 1)[0].strip()
        raw = re.sub(r'^File:|^Image:', '', raw, flags=re.IGNORECASE).strip()
        if any(raw.lower().endswith(ext) for ext in ('.jpg', '.jpeg', '.png', '.webp')):
            return raw
    return ''


def _batch_revisions(session: requests.Session, titles: list[str]) -> dict[str, str]:
    """Return {requested_title_or_final_title: wikitext} for up to 20 titles per call."""
    out: dict[str, str] = {}
    unique = list(dict.fromkeys(titles))
    for i in range(0, len(unique), 15):
        batch = unique[i:i + 15]
        for attempt in range(4):
            try:
                r = session.get(
                    WIKI_API,
                    params={
                        'action': 'query',
                        'format': 'json',
                        'redirects': 1,
                        'prop': 'revisions',
                        'rvprop': 'content',
                        'rvslots': 'main',
                        'titles': '|'.join(batch),
                    },
                    headers=HEADERS,
                    timeout=15,
                )
                if r.status_code == 429:
                    time.sleep(3.0 * (attempt + 1))
                    continue
                if r.status_code != 200:
                    break
                q = r.json().get('query', {})
                norm = {n['to']: n['from'] for n in q.get('normalized', [])}
                redir = {d['to']: d['from'] for d in q.get('redirects', [])}
                for page in q.get('pages', {}).values():
                    if 'missing' in page:
                        continue
                    revs = page.get('revisions', [])
                    if not revs:
                        continue
                    wt = revs[0].get('slots', {}).get('main', {}).get('*', '')
                    t = page.get('title', '')
                    out[t] = wt
                    orig = t
                    if orig in redir:
                        orig = redir[orig]
                        out[orig] = wt
                    if orig in norm:
                        orig = norm[orig]
                        out[orig] = wt
                time.sleep(0.8)
                break
            except Exception:
                time.sleep(1.5)
    return out


def _batch_file_urls(session: requests.Session, filenames: list[str]) -> dict[str, str]:
    """Return {filename: direct_url} for up to 25 File: titles per call."""
    out: dict[str, str] = {}
    unique = list(dict.fromkeys(filenames))
    for i in range(0, len(unique), 20):
        batch = [f'File:{f}' for f in unique[i:i + 20]]
        for attempt in range(4):
            try:
                r = session.get(
                    WIKI_API,
                    params={
                        'action': 'query',
                        'format': 'json',
                        'prop': 'imageinfo',
                        'iiprop': 'url',
                        'titles': '|'.join(batch),
                    },
                    headers=HEADERS,
                    timeout=15,
                )
                if r.status_code == 429:
                    time.sleep(3.0 * (attempt + 1))
                    continue
                if r.status_code != 200:
                    break
                q = r.json().get('query', {})
                norm = {n['to']: n['from'] for n in q.get('normalized', [])}
                for p in q.get('pages', {}).values():
                    ii = p.get('imageinfo', [])
                    if not ii or not ii[0].get('url'):
                        continue
                    url = _clean_img_url(ii[0]['url'])
                    title = p.get('title', '')
                    clean_title = re.sub(r'^File:', '', title, flags=re.IGNORECASE)
                    out[clean_title] = url
                    out[clean_title.replace(' ', '_')] = url
                    if title in norm:
                        orig = re.sub(r'^File:', '', norm[title], flags=re.IGNORECASE)
                        out[orig] = url
                        out[orig.replace(' ', '_')] = url
                time.sleep(1.0)
                break
            except Exception:
                time.sleep(1.5)
    return out


class Command(BaseCommand):
    help = 'Batch-fetch official movie posters from Wikipedia infoboxes (polite, zero 429s).'

    def handle(self, *args, **options):
        session = requests.Session()

        targets = list(
            Movies.objects.filter(
                Q(source='curated') | Q(source='upcoming') | Q(language__in=['hi', 'te', 'ta', 'kn', 'ml'])
            )
            .filter(Q(image='') | Q(image__isnull=True))
            .order_by('-year', '-popularity')
        )
        self.stdout.write(f'Step 1: Fetching infobox wikitext for {len(targets)} recent/Indian/2027 movies...')

        # Pass 1: "<Title> (<Year> film)" and "<Title> (film)"
        candidates_map: dict[int, list[str]] = {}
        all_titles: list[str] = []
        for m in targets:
            cands = [f'{m.name} ({m.year} film)', f'{m.name} (film)', m.name]
            candidates_map[m.id] = cands
            all_titles.extend(cands)

        revs = _batch_revisions(session, all_titles)
        movie_to_file: dict[int, str] = {}
        for m in targets:
            for cand in candidates_map[m.id]:
                wt = revs.get(cand, '')
                if not wt:
                    continue
                wt_low = wt.lower()
                if 'infobox film' not in wt_low and 'film_name' not in wt_low and '| director' not in wt_low:
                    continue
                fname = _extract_infobox_image(wt)
                if fname:
                    movie_to_file[m.id] = fname
                    break

        self.stdout.write(f'Step 2: Found {len(movie_to_file)} poster filenames; resolving direct URLs...')
        file_urls = _batch_file_urls(session, list(movie_to_file.values()))

        updated = 0
        for m in targets:
            fname = movie_to_file.get(m.id)
            if not fname:
                continue
            url = file_urls.get(fname) or file_urls.get(fname.replace(' ', '_'))
            if url:
                m.image = url
                m.save(update_fields=['image'])
                updated += 1
                print(f'  [+] {m.name} ({m.year})')

        total_posters = Movies.objects.exclude(image='').exclude(image__isnull=True).count()
        self.stdout.write(self.style.SUCCESS(
            f'Done! Added {updated} official Wikipedia posters. Total posters in DB: {total_posters}/{Movies.objects.count()}'
        ))
