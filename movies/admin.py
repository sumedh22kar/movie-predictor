from django.contrib import admin
from django.utils.html import format_html
from .models import Movies, Star, Director, Genre, PredictionLog


@admin.register(Movies)
class MoviesAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'poster_preview',
        'name',
        'year',
        'director',
        'primary_genre',
        'budget',
        'revenue',
        'predicted_verdict',
        'actual_verdict',
        'source',
    )
    list_display_links = ('id', 'name')
    list_filter = ('source', 'predicted_verdict', 'actual_verdict', 'primary_genre', 'language')
    search_fields = ('name', 'director__d_name', 'stars__s_name', 'production_company')
    list_per_page = 25
    ordering = ('-popularity', 'id')

    def poster_preview(self, obj):
        url = str(obj.image) if obj.image else ''
        if url.startswith('http'):
            return format_html('<img src="{}" style="height:48px;width:34px;object-fit:cover;border-radius:4px;" />', url)
        if obj.image:
            return format_html('<img src="{}" style="height:48px;width:34px;object-fit:cover;border-radius:4px;" />', obj.image.url)
        return '—'

    poster_preview.short_description = 'Poster'


@admin.register(Star)
class StarAdmin(admin.ModelAdmin):
    list_display = ('id', 's_name', 'movie_count', 'avg_movie_roi', 'weight', 'insta_followers')
    list_display_links = ('id', 's_name')
    search_fields = ('s_name',)
    list_per_page = 25
    ordering = ('-movie_count', 's_name')


@admin.register(Director)
class DirectorAdmin(admin.ModelAdmin):
    list_display = ('id', 'd_name', 'movie_count', 'avg_movie_roi', 'weight')
    list_display_links = ('id', 'd_name')
    search_fields = ('d_name',)
    list_per_page = 25
    ordering = ('-movie_count', 'd_name')


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ('id', 'g_name', 'movie_count', 'avg_budget', 'avg_revenue', 'hit_rate')
    list_display_links = ('id', 'g_name')
    search_fields = ('g_name',)
    ordering = ('-movie_count', 'g_name')


@admin.register(PredictionLog)
class PredictionLogAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'primary_genre', 'budget', 'predicted_verdict', 'predicted_confidence', 'predicted_roi', 'created_at')
    list_display_links = ('id', 'title')
    list_filter = ('predicted_verdict', 'primary_genre', 'is_sequel')
    search_fields = ('title', 'director_name', 'lead_actor_name')
    readonly_fields = ('created_at',)
