from django.db import models


class Star(models.Model):
    s_name = models.CharField(max_length=120, blank=True)
    star_link = models.URLField(blank=True)
    star_img = models.FileField(upload_to='images/', blank=True, null=True, max_length=500)
    insta_followers = models.BigIntegerField(blank=True, default=0)
    star_insta = models.URLField(blank=True, null=True)
    weight = models.DecimalField(max_digits=8, decimal_places=3, default=0)
    about = models.TextField(blank=True)
    tmdb_id = models.IntegerField(blank=True, null=True, db_index=True)
    avg_movie_roi = models.FloatField(default=0.0)
    movie_count = models.IntegerField(default=0)

    class Meta:
        ordering = ['-movie_count', 's_name']

    def __str__(self):
        return self.s_name or f'Star #{self.pk}'


class Genre(models.Model):
    g_name = models.CharField(max_length=60, blank=True)
    slug = models.CharField(max_length=60, blank=True, db_index=True)
    weight = models.DecimalField(max_digits=6, decimal_places=3, default=0)
    about = models.TextField(blank=True)
    movie_count = models.IntegerField(default=0)
    avg_budget = models.BigIntegerField(default=0)
    avg_revenue = models.BigIntegerField(default=0)
    hit_rate = models.FloatField(default=0.0)

    class Meta:
        ordering = ['-movie_count', 'g_name']

    def __str__(self):
        return self.g_name or f'Genre #{self.pk}'


class Director(models.Model):
    d_name = models.CharField(max_length=120, blank=True)
    director_link = models.URLField(blank=True)
    d_img = models.FileField(upload_to='images/', blank=True, null=True, max_length=500)
    weight = models.DecimalField(max_digits=8, decimal_places=3, default=0)
    about = models.TextField(blank=True)
    tmdb_id = models.IntegerField(blank=True, null=True, db_index=True)
    avg_movie_roi = models.FloatField(default=0.0)
    movie_count = models.IntegerField(default=0)

    class Meta:
        ordering = ['-movie_count', 'd_name']

    def __str__(self):
        return self.d_name or f'Director #{self.pk}'


class Movies(models.Model):
    tmdb_id = models.IntegerField(blank=True, null=True, unique=True)
    name = models.CharField(max_length=250, db_index=True)
    year = models.IntegerField(db_index=True)
    link = models.URLField(blank=True)
    director = models.ForeignKey(
        Director,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='directed_movies',
    )
    outline = models.TextField(blank=True)
    tagline = models.CharField(max_length=350, blank=True)
    image = models.ImageField(upload_to='images/', blank=True, max_length=500)
    imdb_meta = models.IntegerField(blank=True, default=0)
    genres = models.ManyToManyField(Genre, blank=True, related_name='movies')
    stars = models.ManyToManyField(Star, blank=True, related_name='movies')
    primary_genre = models.CharField(max_length=60, blank=True, db_index=True)
    runtime = models.CharField(blank=True, max_length=30)
    runtime_minutes = models.IntegerField(default=100)
    release_date = models.DateField(blank=True, null=True)
    release_month = models.IntegerField(default=6)
    language = models.CharField(max_length=16, default='en', db_index=True)
    budget = models.BigIntegerField(default=0)
    revenue = models.BigIntegerField(default=0)
    roi = models.FloatField(default=0.0)
    popularity = models.FloatField(default=0.0)
    vote_average = models.FloatField(default=0.0)
    vote_count = models.IntegerField(default=0)
    is_sequel = models.BooleanField(default=False)
    production_company = models.CharField(max_length=200, blank=True)
    yt_trailer_title = models.CharField(max_length=250, blank=True)
    yt_trailer_url = models.URLField(blank=True)
    yt_trailer_views = models.BigIntegerField(default=0)
    yt_trailer_like = models.BigIntegerField(default=0)
    yt_trailer_dislike = models.BigIntegerField(default=0)
    yt_trailer_uploader = models.CharField(max_length=200, blank=True)
    ph_credit = models.IntegerField(blank=True, null=True, default=0)
    source = models.CharField(max_length=20, default='legacy', db_index=True)
    predicted_verdict = models.CharField(max_length=30, blank=True, db_index=True)
    predicted_score = models.FloatField(default=0.0)
    predicted_confidence = models.FloatField(default=0.0)
    predicted_revenue = models.BigIntegerField(default=0)
    actual_verdict = models.CharField(max_length=30, blank=True)

    class Meta:
        ordering = ['-popularity', '-year', 'name']
        verbose_name_plural = 'Movies'

    def __str__(self):
        return str(self.name)


class PredictionLog(models.Model):
    title = models.CharField(max_length=200)
    primary_genre = models.CharField(max_length=60)
    budget = models.BigIntegerField()
    runtime_minutes = models.IntegerField(default=110)
    release_month = models.IntegerField(default=6)
    release_year = models.IntegerField(default=2022)
    genre_count = models.IntegerField(default=2)
    language = models.CharField(max_length=16, default='en')
    director_name = models.CharField(max_length=120, blank=True)
    lead_actor_name = models.CharField(max_length=120, blank=True)
    production_company = models.CharField(max_length=200, blank=True)
    is_sequel = models.BooleanField(default=False)
    expected_popularity = models.FloatField(default=25.0)
    expected_rating = models.FloatField(default=6.8)
    expected_votes = models.IntegerField(default=1200)
    predicted_verdict = models.CharField(max_length=30)
    predicted_score = models.FloatField(default=0.0)
    predicted_confidence = models.FloatField(default=0.0)
    predicted_revenue = models.BigIntegerField(default=0)
    predicted_roi = models.FloatField(default=0.0)
    probabilities = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} → {self.predicted_verdict} ({self.predicted_confidence:.1f}%)'
