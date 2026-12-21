from django.contrib import admin
from .models import Playlist, PlaylistTrack, Comment

admin.site.register(Playlist)
admin.site.register(PlaylistTrack)
admin.site.register(Comment)
