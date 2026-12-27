from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render, reverse

from .ml.predictor import legacy_heuristic_score, predict_movie
from .models import Director, Genre, Movies, Star


def home(request):
    movies_qs = Movies.objects.select_related('director').prefetch_related('genres').order_by('-popularity', '-year')
    paginator = Paginator(movies_qs, 6)
    page = request.GET.get('page')
    movies = paginator.get_page(page)
    return render(request, 'movies/home.html', {'movies': movies})


def details(request, id):
    detail = get_object_or_404(
        Movies.objects.select_related('director').prefetch_related('genres', 'stars'),
        pk=id,
    )
    yt_tr = (detail.yt_trailer_url or '').replace('watch?v=', 'embed/')
    heuristic = legacy_heuristic_score(detail)
    ml_pred = predict_movie({
        'title': detail.name,
        'budget': detail.budget if detail.budget > 0 else 45_000_000,
        'runtime_minutes': detail.runtime_minutes or 108,
        'release_month': detail.release_month or 6,
        'release_year': detail.year or 2019,
        'genre_count': detail.genres.count() or 1,
        'language': detail.language or 'en',
        'primary_genre': detail.primary_genre or 'Drama',
        'is_sequel': detail.is_sequel,
        'expected_popularity': detail.popularity if detail.popularity > 0 else 25.0,
        'expected_rating': detail.vote_average if detail.vote_average > 0 else (detail.imdb_meta / 10.0 if detail.imdb_meta else 6.5),
        'expected_votes': detail.vote_count if detail.vote_count > 0 else 1000,
        'director_name': detail.director.d_name if detail.director else '',
        'cast_names': [s.s_name for s in detail.stars.all()[:3]],
        'production_company': detail.production_company or detail.yt_trailer_uploader or '',
    })

    return render(
        request,
        'movies/details.html',
        {
            'detail': detail,
            'genres': detail.genres.all(),
            'yt_tr': yt_tr,
            'pr': ml_pred['verdict'],
            'result': ml_pred['score'],
            'ml_pred': ml_pred,
            'heuristic': heuristic,
        },
    )


def search(request):
    keywords = (request.POST.get('keywords') or request.GET.get('q') or '').strip()
    movies = Movies.objects.select_related('director').prefetch_related('genres')
    genres_qs = Genre.objects.filter(movie_count__gt=0)
    stars_qs = Star.objects.all()

    if keywords:
        movies = movies.filter(
            Q(name__icontains=keywords)
            | Q(director__d_name__icontains=keywords)
            | Q(primary_genre__icontains=keywords)
        ).distinct()
        genres_qs = genres_qs.filter(g_name__icontains=keywords)
        stars_qs = stars_qs.filter(s_name__icontains=keywords)
    else:
        movies = movies[:12]
        genres_qs = genres_qs[:8]
        stars_qs = stars_qs[:8]

    return render(
        request,
        'movies/search.html',
        {
            'movies': movies[:24],
            'keywords': keywords,
            'genres': genres_qs[:12],
            'stars': stars_qs[:12],
        },
    )


def genres(request):
    genre_list = Genre.objects.filter(movie_count__gt=0).order_by('-movie_count', 'g_name')
    if not genre_list.exists():
        genre_list = Genre.objects.all().order_by('g_name')
    return render(request, 'genre/genres.html', {'genres': genre_list})


def actors(request):
    actor_qs = Star.objects.all().order_by('-movie_count', '-avg_movie_roi', 's_name')
    paginator = Paginator(actor_qs, 9)
    page = request.GET.get('page')
    actors_page = paginator.get_page(page)
    return render(request, 'actors/actors.html', {'actors': actors_page})


def actor_details(request, id):
    actor = get_object_or_404(Star, pk=id)
    filmography = actor.movies.all().order_by('-popularity')[:12]
    return render(request, 'actors/a_details.html', {'actor': actor, 'filmography': filmography})


def directors(request):
    director_qs = Director.objects.all().order_by('-movie_count', '-avg_movie_roi', 'd_name')
    paginator = Paginator(director_qs, 9)
    page = request.GET.get('page')
    directors_page = paginator.get_page(page)
    return render(request, 'director/directors.html', {'directors': directors_page})


def directors_details(request, id):
    director = get_object_or_404(Director, pk=id)
    filmography = director.directed_movies.all().order_by('-popularity')[:12]
    return render(request, 'director/d_details.html', {'director': director, 'filmography': filmography})


def update(request):
    return redirect(reverse('home'))


def yt_update(request):
    return redirect(reverse('home'))


def star_update(request):
    return redirect(reverse('actors'))


def d_update(request):
    return redirect(reverse('directors'))
