from django.db.models import Avg, Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from .ml.predictor import is_model_ready, legacy_heuristic_score, load_metrics, predict_movie
from .models import Director, Genre, Movies, PredictionLog, Star
from .serializers import (
    DirectorListSerializer,
    GenreSerializer,
    MovieCardSerializer,
    MovieDetailSerializer,
    PredictionLogSerializer,
    PredictRequestSerializer,
    StarListSerializer,
)


class StandardPagination(PageNumberPagination):
    page_size = 24
    page_size_query_param = 'page_size'
    max_page_size = 100


@api_view(['GET'])
def api_health(request):
    return Response({
        'status': 'ok',
        'model_ready': is_model_ready(),
        'movies_count': Movies.objects.count(),
        'directors_count': Director.objects.count(),
        'stars_count': Star.objects.count(),
        'genres_count': Genre.objects.count(),
        'predictions_logged': PredictionLog.objects.count(),
    })


@api_view(['GET'])
def api_movies(request):
    qs = Movies.objects.select_related('director').prefetch_related('genres', 'stars')

    q = (request.GET.get('q') or '').strip()
    if q:
        qs = qs.filter(
            Q(name__icontains=q)
            | Q(director__d_name__icontains=q)
            | Q(stars__s_name__icontains=q)
            | Q(primary_genre__icontains=q)
            | Q(production_company__icontains=q)
        ).distinct()

    genre = (request.GET.get('genre') or '').strip()
    if genre:
        qs = qs.filter(Q(genres__g_name__iexact=genre) | Q(primary_genre__iexact=genre)).distinct()

    verdict = (request.GET.get('verdict') or '').strip()
    if verdict:
        qs = qs.filter(predicted_verdict__iexact=verdict)

    language = (request.GET.get('language') or '').strip().lower()
    if language == 'indian':
        qs = qs.filter(language__in=['hi', 'te', 'ta', 'kn', 'ml', 'mr', 'pa', 'bn'])
    elif language:
        qs = qs.filter(language__iexact=language)

    source = (request.GET.get('source') or '').strip()
    if source:
        qs = qs.filter(source__iexact=source)

    if request.GET.get('upcoming') in ('1', 'true', 'yes'):
        qs = qs.filter(Q(year__gte=2027) | Q(source='upcoming'))

    year_min = request.GET.get('year_min')
    if year_min and year_min.isdigit():
        qs = qs.filter(year__gte=int(year_min))

    year_max = request.GET.get('year_max')
    if year_max and year_max.isdigit():
        qs = qs.filter(year__lte=int(year_max))

    allowed_ordering = {
        'year_desc': ('-year', '-release_month', '-popularity', 'id'),
        'year_asc': ('year', 'release_month', '-popularity', 'id'),
        'popularity': ('-popularity', '-year', 'id'),
        'score': ('-predicted_score', '-year', 'id'),
        'revenue': ('-revenue', '-year', 'id'),
        'budget': ('-budget', '-year', 'id'),
        'roi': ('-roi', '-year', 'id'),
        'rating': ('-vote_average', '-year', 'id'),
        'name': ('name', 'id'),
    }
    ordering_key = request.GET.get('ordering', 'year_desc')
    order_fields = allowed_ordering.get(ordering_key, allowed_ordering['year_desc'])
    qs = qs.order_by(*order_fields)

    paginator = StandardPagination()
    page = paginator.paginate_queryset(qs, request)
    serializer = MovieCardSerializer(page, many=True)
    return paginator.get_paginated_response(serializer.data)


@api_view(['GET'])
def api_movie_detail(request, pk: int):
    movie = get_object_or_404(
        Movies.objects.select_related('director').prefetch_related('genres', 'stars'),
        pk=pk,
    )
    ml_pred = predict_movie({
        'title': movie.name,
        'budget': movie.budget if movie.budget > 0 else 45_000_000,
        'runtime_minutes': movie.runtime_minutes or 108,
        'release_month': movie.release_month or 6,
        'release_year': movie.year or 2019,
        'genre_count': movie.genres.count() or 1,
        'language': movie.language or 'en',
        'primary_genre': movie.primary_genre or 'Drama',
        'is_sequel': movie.is_sequel,
        'expected_popularity': movie.popularity if movie.popularity > 0 else 25.0,
        'expected_rating': movie.vote_average if movie.vote_average > 0 else (movie.imdb_meta / 10.0 if movie.imdb_meta else 6.5),
        'expected_votes': movie.vote_count if movie.vote_count > 0 else 1000,
        'director_name': movie.director.d_name if movie.director else '',
        'cast_names': [s.s_name for s in movie.stars.all()[:3]],
        'production_company': movie.production_company or movie.yt_trailer_uploader or '',
    })
    heuristic = legacy_heuristic_score(movie)

    similar_qs = Movies.objects.filter(
        primary_genre=movie.primary_genre
    ).exclude(pk=movie.pk).select_related('director').prefetch_related('genres')[:6]

    data = MovieDetailSerializer(movie).data
    data['ml_prediction'] = ml_pred
    data['legacy_heuristic'] = heuristic
    data['similar_movies'] = MovieCardSerializer(similar_qs, many=True).data
    return Response(data)


@api_view(['GET'])
def api_actors(request):
    qs = Star.objects.all()
    q = (request.GET.get('q') or '').strip()
    if q:
        qs = qs.filter(s_name__icontains=q)
    ordering = request.GET.get('ordering', 'movies')
    if ordering == 'roi':
        qs = qs.order_by('-avg_movie_roi', '-movie_count')
    elif ordering == 'followers':
        qs = qs.order_by('-insta_followers', '-movie_count')
    else:
        qs = qs.order_by('-movie_count', '-avg_movie_roi', 's_name')

    paginator = StandardPagination()
    page = paginator.paginate_queryset(qs, request)
    return paginator.get_paginated_response(StarListSerializer(page, many=True).data)


@api_view(['GET'])
def api_actor_detail(request, pk: int):
    actor = get_object_or_404(Star, pk=pk)
    movies = actor.movies.select_related('director').prefetch_related('genres').order_by('-popularity')
    data = StarListSerializer(actor).data
    data['filmography'] = MovieCardSerializer(movies, many=True).data
    return Response(data)


@api_view(['GET'])
def api_directors(request):
    qs = Director.objects.all()
    q = (request.GET.get('q') or '').strip()
    if q:
        qs = qs.filter(d_name__icontains=q)
    ordering = request.GET.get('ordering', 'movies')
    if ordering == 'roi':
        qs = qs.order_by('-avg_movie_roi', '-movie_count')
    else:
        qs = qs.order_by('-movie_count', '-avg_movie_roi', 'd_name')

    paginator = StandardPagination()
    page = paginator.paginate_queryset(qs, request)
    return paginator.get_paginated_response(DirectorListSerializer(page, many=True).data)


@api_view(['GET'])
def api_director_detail(request, pk: int):
    director = get_object_or_404(Director, pk=pk)
    movies = director.directed_movies.select_related('director').prefetch_related('genres').order_by('-popularity')
    data = DirectorListSerializer(director).data
    data['filmography'] = MovieCardSerializer(movies, many=True).data
    return Response(data)


@api_view(['GET'])
def api_genres(request):
    genres = Genre.objects.filter(movie_count__gt=0).order_by('-movie_count', 'g_name')
    if not genres.exists():
        genres = Genre.objects.all().order_by('g_name')
    return Response(GenreSerializer(genres, many=True).data)


@api_view(['POST'])
def api_predict(request):
    serializer = PredictRequestSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    payload = serializer.validated_data
    result = predict_movie(payload)

    saved_id = None
    if payload.get('save_log', True):
        log = PredictionLog.objects.create(
            title=payload['title'],
            primary_genre=payload['primary_genre'],
            budget=payload['budget'],
            runtime_minutes=payload['runtime_minutes'],
            release_month=payload['release_month'],
            release_year=payload['release_year'],
            genre_count=payload['genre_count'],
            language=payload['language'],
            director_name=payload.get('director_name', ''),
            lead_actor_name=payload.get('lead_actor_name', ''),
            production_company=payload.get('production_company', ''),
            is_sequel=payload.get('is_sequel', False),
            expected_popularity=payload['expected_popularity'],
            expected_rating=payload['expected_rating'],
            expected_votes=payload['expected_votes'],
            predicted_verdict=result['verdict'],
            predicted_score=result['score'],
            predicted_confidence=result['confidence'],
            predicted_revenue=result['predicted_revenue'],
            predicted_roi=result['predicted_roi'],
            probabilities=result['probabilities'],
        )
        saved_id = log.id

    return Response({
        'id': saved_id,
        'input': payload,
        **result,
    })


@api_view(['GET'])
def api_predictions(request):
    logs = PredictionLog.objects.all()[:50]
    return Response(PredictionLogSerializer(logs, many=True).data)


@api_view(['DELETE'])
def api_prediction_delete(request, pk: int):
    log = get_object_or_404(PredictionLog, pk=pk)
    log.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(['GET'])
def api_autocomplete_options(request):
    top_directors = list(
        Director.objects.filter(movie_count__gte=2).order_by('-movie_count', 'd_name').values_list('d_name', flat=True)[:150]
    )
    top_actors = list(
        Star.objects.filter(movie_count__gte=2).order_by('-movie_count', 's_name').values_list('s_name', flat=True)[:200]
    )
    genres = list(
        Genre.objects.filter(movie_count__gt=0).order_by('-movie_count', 'g_name').values_list('g_name', flat=True)
    )
    top_companies = list(
        Movies.objects.exclude(production_company='')
        .values('production_company')
        .annotate(c=Count('id'))
        .order_by('-c')
        .values_list('production_company', flat=True)[:60]
    )
    return Response({
        'directors': top_directors,
        'actors': top_actors,
        'genres': genres,
        'companies': top_companies,
    })


@api_view(['GET'])
def api_analytics(request):
    metrics = load_metrics()
    total_movies = Movies.objects.count()
    tmdb_movies = Movies.objects.filter(source='tmdb').count()
    legacy_movies = Movies.objects.filter(source='legacy').count()

    verdict_counts = list(
        Movies.objects.values('predicted_verdict')
        .annotate(count=Count('id'))
        .order_by('-count')
    )
    top_roi = MovieCardSerializer(
        Movies.objects.filter(budget__gte=1_000_000, revenue__gt=0).order_by('-roi')[:8],
        many=True,
    ).data
    top_blockbusters = MovieCardSerializer(
        Movies.objects.filter(predicted_verdict='Blockbuster').order_by('-predicted_score', '-popularity')[:8],
        many=True,
    ).data
    avg_stats = Movies.objects.filter(budget__gt=0, revenue__gt=0).aggregate(
        avg_budget=Avg('budget'),
        avg_revenue=Avg('revenue'),
        avg_roi=Avg('roi'),
        avg_rating=Avg('vote_average'),
    )
    recent_predictions = PredictionLogSerializer(PredictionLog.objects.all()[:5], many=True).data

    return Response({
        'summary': {
            'total_movies': total_movies,
            'tmdb_movies': tmdb_movies,
            'legacy_movies': legacy_movies,
            'total_directors': Director.objects.count(),
            'total_actors': Star.objects.count(),
            'total_genres': Genre.objects.filter(movie_count__gt=0).count(),
            'predictions_logged': PredictionLog.objects.count(),
            'avg_budget': round(float(avg_stats['avg_budget'] or 0)),
            'avg_revenue': round(float(avg_stats['avg_revenue'] or 0)),
            'avg_roi': round(float(avg_stats['avg_roi'] or 0), 2),
            'avg_rating': round(float(avg_stats['avg_rating'] or 0), 2),
        },
        'db_verdict_counts': verdict_counts,
        'top_roi_movies': top_roi,
        'top_blockbusters': top_blockbusters,
        'recent_predictions': recent_predictions,
        'ml_metrics': metrics,
    })
