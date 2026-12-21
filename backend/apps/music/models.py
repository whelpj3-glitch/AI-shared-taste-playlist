from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

class Artist(models.Model):
    name = models.CharField(max_length=100, unique=True)
    genre = models.CharField(max_length=50, blank=True)
    def __str__(self): return self.name

class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)
    def __str__(self): return self.name

class Track(models.Model):
    title = models.CharField(max_length=200)
    artist = models.ForeignKey(Artist, on_delete=models.PROTECT, related_name='tracks')
    album = models.CharField(max_length=200, blank=True)
    genre = models.CharField(max_length=50, blank=True)
    release_date = models.DateField(null=True, blank=True)
    energy = models.FloatField(null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(1)])
    valence = models.FloatField(null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(1)])
    tempo = models.FloatField(null=True, blank=True, validators=[MinValueValidator(0)])
    cover_url = models.URLField(blank=True)
    preview_url = models.URLField(blank=True)
    youtube_id = models.CharField(max_length=20, blank=True)
    melon_id = models.BigIntegerField(null=True, blank=True, unique=True)
    tags = models.ManyToManyField(Tag, blank=True)
    class Meta:
        ordering = ['id']
    def __str__(self): return self.title
