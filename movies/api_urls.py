from django.urls import path
from . import api_views

urlpatterns = [
    path('health/', api_views.api_health, name='api_health'),
    path('movies/', api_views.api_movies, name='api_movies'),
    path('movies/<int:pk>/', api_views.api_movie_detail, name='api_movie_detail'),
    path('actors/', api_views.api_actors, name='api_actors'),
    path('actors/<int:pk>/', api_views.api_actor_detail, name='api_actor_detail'),
    path('directors/', api_views.api_directors, name='api_directors'),
    path('directors/<int:pk>/', api_views.api_director_detail, name='api_director_detail'),
    path('genres/', api_views.api_genres, name='api_genres'),
    path('predict/', api_views.api_predict, name='api_predict'),
    path('predictions/', api_views.api_predictions, name='api_predictions'),
    path('predictions/<int:pk>/', api_views.api_prediction_delete, name='api_prediction_delete'),
    path('options/', api_views.api_autocomplete_options, name='api_options'),
    path('analytics/', api_views.api_analytics, name='api_analytics'),
]
