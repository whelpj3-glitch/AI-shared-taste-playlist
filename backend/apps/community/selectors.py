from django.db.models import Q
from django.shortcuts import get_object_or_404
from .models import Playlist

def visible_playlist(playlist_id, user):
    visible = Q(is_public=True)
    if user.is_authenticated:
        visible |= Q(owner=user)
    return get_object_or_404(Playlist.objects.filter(visible), pk=playlist_id)
