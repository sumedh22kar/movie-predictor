from rest_framework import serializers
from .models import Director, Genre, Movies, PredictionLog, Star


def resolve_image_url(field_val) -> str:
    if not field_val:
        return ''
    s = str(field_val).strip()
    if s.startswith('http://') or s.startswith('https://'):
        return s
    try:
        return field_val.url
    except Exception:
        return ''


class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = [
            'id', 'g_name', 'slug', 'weight', 'about',
            'movie_count', 'avg_budget', 'avg_revenue', 'hit_rate',
        ]


class StarListSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Star
        fields = [
            'id', 's_name', 'star_link', 'image_url',
            'insta_followers', 'star_insta', 'weight',
            'about', 'movie_count', 'avg_movie_roi',
        ]

    def get_image_url(self, obj):
        return resolve_image_url(obj.star_img)


class DirectorListSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Director
        fields = [
            'id', 'd_name', 'director_link', 'image_url',
            'weight', 'about', 'movie_count', 'avg_movie_roi',
        ]

    def get_image_url(self, obj):
        return resolve_image_url(obj.d_img)


class MovieCardSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    director_name = serializers.SerializerMethodField()
    director_id = serializers.IntegerField(read_only=True)
    genre_names = serializers.SerializerMethodField()

    class Meta:
        model = Movies
        fields = [
            'id', 'name', 'year', 'runtime', 'runtime_minutes',
            'release_month', 'language', 'image_url', 'tagline',
            'outline', 'primary_genre', 'genre_names',
            'director_id', 'director_name',
            'budget', 'revenue', 'roi', 'popularity',
            'vote_average', 'vote_count', 'imdb_meta',
            'predicted_verdict', 'predicted_score', 'predicted_confidence',
            'predicted_revenue', 'actual_verdict', 'source',
        ]

    def get_image_url(self, obj):
        return resolve_image_url(obj.image)

    def get_director_name(self, obj):
        return obj.director.d_name if obj.director else 'Unknown'

    def get_genre_names(self, obj):
        return [g.g_name for g in obj.genres.all()]


class MovieDetailSerializer(MovieCardSerializer):
    genres = GenreSerializer(many=True, read_only=True)
    stars = StarListSerializer(many=True, read_only=True)
    director = DirectorListSerializer(read_only=True)
    embed_trailer_url = serializers.SerializerMethodField()

    class Meta(MovieCardSerializer.Meta):
        fields = MovieCardSerializer.Meta.fields + [
            'link', 'release_date', 'is_sequel', 'production_company',
            'genres', 'stars', 'director',
            'yt_trailer_title', 'yt_trailer_url', 'embed_trailer_url',
            'yt_trailer_views', 'yt_trailer_like', 'yt_trailer_dislike',
            'yt_trailer_uploader', 'ph_credit',
        ]

    def get_embed_trailer_url(self, obj):
        url = (obj.yt_trailer_url or '').strip()
        if not url:
            return ''
        if 'watch?v=' in url:
            return url.replace('watch?v=', 'embed/')
        return url


class PredictionLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = PredictionLog
        fields = '__all__'


class PredictRequestSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200, default='Untitled Project')
    primary_genre = serializers.CharField(max_length=60, default='Action')
    budget = serializers.IntegerField(min_value=100_000, max_value=600_000_000, default=50_000_000)
    runtime_minutes = serializers.IntegerField(min_value=40, max_value=240, default=118)
    release_month = serializers.IntegerField(min_value=1, max_value=12, default=6)
    release_year = serializers.IntegerField(min_value=1950, max_value=2030, default=2022)
    genre_count = serializers.IntegerField(min_value=1, max_value=6, default=2)
    language = serializers.CharField(max_length=16, default='en')
    director_name = serializers.CharField(max_length=120, allow_blank=True, required=False, default='')
    lead_actor_name = serializers.CharField(max_length=200, allow_blank=True, required=False, default='')
    production_company = serializers.CharField(max_length=200, allow_blank=True, required=False, default='')
    is_sequel = serializers.BooleanField(required=False, default=False)
    expected_popularity = serializers.FloatField(min_value=0.0, max_value=1000.0, default=35.0)
    expected_rating = serializers.FloatField(min_value=0.0, max_value=10.0, default=7.0)
    expected_votes = serializers.IntegerField(min_value=0, max_value=50000, default=1800)
    save_log = serializers.BooleanField(required=False, default=True)
