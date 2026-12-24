from django.db.models import Exists, OuterRef, Q
from django.shortcuts import get_object_or_404
from apps.groups.models import GroupMember
from .models import Playlist


def own_or_group_playlists(user):
    membership = GroupMember.objects.filter(group_id=OuterRef('group_id'), user=user)
    return Q(owner=user) | Q(Exists(membership))


def visible_playlists(user):
    visible = Q(is_public=True)
    if user.is_authenticated:
        visible |= own_or_group_playlists(user)
    return Playlist.objects.filter(visible)


def visible_playlist(playlist_id, user):
    return get_object_or_404(visible_playlists(user), pk=playlist_id)
