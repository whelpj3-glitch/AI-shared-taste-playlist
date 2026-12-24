from django.conf import settings
from django.db import models
class Playlist(models.Model):
    title = models.CharField(max_length=100)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='playlists')
    group = models.ForeignKey('groups.Group', on_delete=models.SET_NULL, null=True, blank=True)
    mood_text = models.CharField(max_length=100, blank=True)
    mood_tags = models.ManyToManyField('music.Tag', blank=True)
    is_public = models.BooleanField(default=False)
    like_users = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='liked_playlists', blank=True)
    tracks = models.ManyToManyField('music.Track', through='PlaylistTrack')
    created_at = models.DateTimeField(auto_now_add=True)
class PlaylistTrack(models.Model):
    playlist = models.ForeignKey(Playlist, on_delete=models.CASCADE, related_name='entries')
    track = models.ForeignKey('music.Track', on_delete=models.PROTECT)
    order = models.PositiveSmallIntegerField()
    reason = models.TextField(blank=True)
    contributors = models.JSONField(default=list)
    class Meta:
        ordering = ['order']
        constraints = [models.UniqueConstraint(fields=['playlist','order'], name='unique_playlist_order'),
                       models.UniqueConstraint(fields=['playlist','track'], name='unique_playlist_track')]
class Comment(models.Model):
    playlist = models.ForeignKey(Playlist, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
