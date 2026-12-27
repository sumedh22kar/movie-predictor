from django.test import TestCase
from django.urls import reverse

from movies.ml.predictor import legacy_heuristic_score, predict_movie
from movies.models import Director, Genre, Movies, PredictionLog, Star


class MovieSystemTests(TestCase):
    def setUp(self):
        self.director = Director.objects.create(
            d_name='Test Director',
            weight=60.0,  # exact boundary that used to crash with UnboundLocalError!
            avg_movie_roi=2.5,
            movie_count=2,
        )
        self.genre = Genre.objects.create(
            g_name='Action',
            slug='action',
            movie_count=1,
            avg_budget=80_000_000,
            avg_revenue=250_000_000,
            hit_rate=75.0,
        )
        self.star = Star.objects.create(
            s_name='Test Star',
            weight=20.0,
            avg_movie_roi=2.3,
            movie_count=1,
        )
        self.movie = Movies.objects.create(
            name='Boundary Test Film',
            year=2022,
            director=self.director,
            primary_genre='Action',
            budget=80_000_000,
            revenue=240_000_000,
            roi=3.0,
            imdb_meta=80,  # exact boundary that crashed Pushpa 2!
            ph_credit=60,  # exact boundary that crashed!
            yt_trailer_views=100_000_000,  # exact boundary that crashed!
            vote_average=7.5,
            vote_count=2500,
            popularity=45.0,
            predicted_verdict='Hit',
            predicted_score=72.0,
            actual_verdict='Hit',
            source='tmdb',
        )
        self.movie.genres.add(self.genre)
        self.movie.stars.add(self.star)

    def test_legacy_heuristic_handles_all_exact_boundaries(self):
        res = legacy_heuristic_score(self.movie)
        self.assertIn(res['verdict'], ('Disaster', 'Flop', 'Average', 'Hit', 'Super Hit', 'Blockbuster'))
        self.assertIsInstance(res['raw_avg'], float)

    def test_legacy_heuristic_handles_none_fields(self):
        m = Movies.objects.create(
            name='Null Credit Movie',
            year=2021,
            director=None,
            ph_credit=None,
            yt_trailer_views=0,
            imdb_meta=0,
        )
        res = legacy_heuristic_score(m)
        self.assertIn(res['verdict'], ('Disaster', 'Flop', 'Average', 'Hit', 'Super Hit', 'Blockbuster'))

    def test_classic_django_views_return_200(self):
        for name, kwargs in [
            ('home', {}),
            ('details', {'id': self.movie.id}),
            ('search', {}),
            ('genres', {}),
            ('actors', {}),
            ('actors_details', {'id': self.star.id}),
            ('directors', {}),
            ('directors_details', {'id': self.director.id}),
        ]:
            resp = self.client.get(reverse(name, kwargs=kwargs))
            self.assertEqual(resp.status_code, 200, f'View {name} failed')

    def test_api_endpoints_and_prediction_log(self):
        self.assertEqual(self.client.get('/api/health/').status_code, 200)
        self.assertEqual(self.client.get('/api/movies/').status_code, 200)
        self.assertEqual(self.client.get(f'/api/movies/{self.movie.id}/').status_code, 200)
        self.assertEqual(self.client.get('/api/actors/').status_code, 200)
        self.assertEqual(self.client.get('/api/directors/').status_code, 200)
        self.assertEqual(self.client.get('/api/genres/').status_code, 200)
        self.assertEqual(self.client.get('/api/analytics/').status_code, 200)
        self.assertEqual(self.client.get('/api/options/').status_code, 200)

        pred_resp = self.client.post(
            '/api/predict/',
            data={
                'title': 'Galactic Horizon 2',
                'primary_genre': 'Action',
                'budget': 150_000_000,
                'runtime_minutes': 135,
                'release_month': 7,
                'expected_rating': 7.8,
                'expected_popularity': 80,
                'expected_votes': 4500,
                'is_sequel': True,
            },
            content_type='application/json',
        )
        self.assertEqual(pred_resp.status_code, 200)
        body = pred_resp.json()
        self.assertIn(body['verdict'], ('Flop', 'Average', 'Hit', 'Blockbuster'))
        self.assertEqual(PredictionLog.objects.count(), 1)

        del_resp = self.client.delete(f"/api/predictions/{body['id']}/")
        self.assertEqual(del_resp.status_code, 204)
        self.assertEqual(PredictionLog.objects.count(), 0)

    def test_ml_predictor_returns_probabilities(self):
        res = predict_movie({'title': 'Unit Test', 'budget': 20_000_000, 'primary_genre': 'Horror'})
        self.assertEqual(set(res['probabilities'].keys()), {'Flop', 'Average', 'Hit', 'Blockbuster'})
        self.assertGreaterEqual(res['predicted_revenue'], 100_000)
