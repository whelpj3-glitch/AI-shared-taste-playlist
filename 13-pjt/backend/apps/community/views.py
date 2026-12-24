from django.db import transaction
from django.db.models import Count, Exists, F, OuterRef, Prefetch, Value, prefetch_related_objects
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import NotAuthenticated, NotFound, PermissionDenied, ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from apps.groups.models import GroupMember
from apps.music.models import Tag

from .models import Comment, Playlist, PlaylistTrack
from .selectors import own_or_group_playlists, visible_playlist, visible_playlists
from .serializers import (
    CommentSerializer, PlaylistDetailSerializer, PlaylistSummarySerializer, PlaylistUpdateSerializer,
    PublicGroupPlaylistSerializer,
)


class PlaylistPagination(PageNumberPagination):
    page_size = 10


def playlist_page(request, queryset, serializer=PlaylistSummarySerializer):
    ordering = request.query_params.get('ordering', '-created_at')
    if ordering not in ('-created_at', '-likes'):
        raise ValidationError({'ordering': '정렬은 -created_at 또는 -likes를 사용하세요.'})

    queryset = queryset.annotate(like_count=Count('like_users')).prefetch_related('mood_tags')
    order = ['-like_count', '-created_at', '-pk'] if ordering == '-likes' else ['-created_at', '-pk']
    pagination = PlaylistPagination()
    page = pagination.paginate_queryset(queryset.order_by(*order), request)
    return pagination.get_paginated_response(serializer(page, many=True).data)


def lock_visible_playlist(playlist_id, user):
    # The first database statement is a write so SQLite can serialize like toggles.
    visible = visible_playlists(user).filter(pk=playlist_id)
    if not visible.update(title=F('title')):
        raise NotFound()
    return visible.get()


@api_view(['GET'])
@permission_classes([AllowAny])
def playlist_list(request):
    public = Playlist.objects.filter(is_public=True)
    mood = request.query_params.get('mood', '').strip()
    filtered = public.filter(mood_tags__name=mood) if mood else public
    if request.query_params.get('scope') == 'groups':
        membership = Value(False)
        if request.user.is_authenticated:
            membership = Exists(GroupMember.objects.filter(user=request.user, group_id=OuterRef('group_id')))
        public_groups = filtered.filter(group__isnull=False).select_related('group').annotate(is_member=membership)
        return playlist_page(request, public_groups, PublicGroupPlaylistSerializer)
    response = playlist_page(request, filtered)
    response.data['available_moods'] = list(
        Tag.objects.filter(playlist__is_public=True).order_by('name').values_list('name', flat=True).distinct()
    )
    return response


@api_view(['GET'])
def my_playlists(request):
    return playlist_page(request, Playlist.objects.filter(own_or_group_playlists(request.user)))


@api_view(['GET', 'PATCH', 'DELETE'])
@permission_classes([AllowAny])
def playlist_detail(request, playlist_id):
    if request.method != 'GET' and not request.user.is_authenticated:
        raise NotAuthenticated()

    if request.method == 'DELETE':
        with transaction.atomic():
            playlist = lock_visible_playlist(playlist_id, request.user)
            if playlist.owner_id != request.user.pk:
                raise PermissionDenied('작성자만 삭제할 수 있습니다.')
            playlist.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    playlist = visible_playlist(playlist_id, request.user)
    if request.method == 'PATCH':
        if playlist.owner_id != request.user.pk:
            raise PermissionDenied('작성자만 수정할 수 있습니다.')
        serializer = PlaylistUpdateSerializer(playlist, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

    prefetch_related_objects(
        [playlist],
        'mood_tags',
        Prefetch('entries', queryset=PlaylistTrack.objects.select_related('track__artist').prefetch_related('track__tags')),
        Prefetch('comments', queryset=Comment.objects.select_related('user').order_by('created_at', 'pk')),
    )
    playlist.like_count = playlist.like_users.count()
    return Response(PlaylistDetailSerializer(playlist, context={'user': request.user}).data)


@api_view(['POST'])
def comments(request, playlist_id):
    with transaction.atomic():
        playlist = lock_visible_playlist(playlist_id, request.user)
        serializer = CommentSerializer(data=request.data, context={'user': request.user})
        serializer.is_valid(raise_exception=True)
        serializer.save(playlist=playlist, user=request.user)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(['PATCH', 'DELETE'])
def comment_detail(request, playlist_id, comment_id):
    with transaction.atomic():
        playlist = lock_visible_playlist(playlist_id, request.user)
        comment = get_object_or_404(Comment.objects.select_related('user'), pk=comment_id, playlist=playlist)
        if comment.user_id != request.user.pk:
            raise PermissionDenied('댓글 작성자만 수정하거나 삭제할 수 있습니다.')
        if request.method == 'DELETE':
            comment.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        serializer = CommentSerializer(comment, data=request.data, context={'user': request.user})
        serializer.is_valid(raise_exception=True)
        serializer.save()
    return Response(serializer.data)


@api_view(['POST'])
def likes(request, playlist_id):
    with transaction.atomic():
        playlist = lock_visible_playlist(playlist_id, request.user)
        liked = not playlist.like_users.filter(pk=request.user.pk).exists()
        if liked:
            playlist.like_users.add(request.user)
        else:
            playlist.like_users.remove(request.user)
        count = playlist.like_users.count()
    return Response({'liked': liked, 'like_count': count})
