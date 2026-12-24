from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

class Artist(models.Model):
    name = models.CharField(max_length=200, unique=True)
    genre = models.CharField(max_length=50, blank=True)
    def __str__(self): return self.name

class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)
    def __str__(self): return self.name

class Track(models.Model):
    class Source(models.TextChoices):
        KAGGLE = 'kaggle', 'Kaggle'
        JAMENDO = 'jamendo', 'Jamendo'
        GENIUS = 'genius', 'Genius'  # 사용자가 검색해 추가한 곡. 분위기 수치는 AI 추정값

    title = models.CharField(max_length=200)
    artist = models.ForeignKey(Artist, on_delete=models.PROTECT, related_name='tracks')
    album = models.CharField(max_length=200, blank=True)
    genre = models.CharField(max_length=50, blank=True)
    release_date = models.DateField(null=True, blank=True)
    energy = models.FloatField(null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(1)])
    valence = models.FloatField(null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(1)])
    tempo = models.FloatField(null=True, blank=True, validators=[MinValueValidator(0)])
    # 비슷한 느낌 계산용 수치 (Kaggle·Spotify 기준). loudness는 dB라 음수.
    danceability = models.FloatField(null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(1)])
    acousticness = models.FloatField(null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(1)])
    instrumentalness = models.FloatField(null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(1)])
    speechiness = models.FloatField(null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(1)])
    loudness = models.FloatField(null=True, blank=True)
    popularity = models.PositiveSmallIntegerField(null=True, blank=True, db_index=True, validators=[MaxValueValidator(100)])
    cover_url = models.URLField(max_length=500, blank=True)
    genius_url = models.URLField(max_length=500, blank=True)
    preview_url = models.URLField(max_length=500, blank=True)  # iTunes 미리듣기
    audio_url = models.URLField(max_length=500, blank=True)  # Jamendo 전체 듣기
    youtube_id = models.CharField(max_length=20, blank=True)
    # 곡 정보의 출처. 데모 곡처럼 출처가 없으면 빈 값.
    source = models.CharField(max_length=20, choices=Source.choices, blank=True)
    external_id = models.CharField(max_length=64, null=True, blank=True)
    license = models.CharField(max_length=200, blank=True)
    tags = models.ManyToManyField(Tag, blank=True)
    class Meta:
        ordering = ['id']
        constraints = [models.UniqueConstraint(fields=['source', 'external_id'], name='unique_track_source')]
    def __str__(self): return self.title
