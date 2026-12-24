from rest_framework.decorators import api_view
from rest_framework.response import Response
from apps.groups.selectors import group_for_member, recommendation_context
from apps.community.serializers import PlaylistDetailSerializer
from apps.music.serializers import TrackSerializer
from . import services
from .serializers import (
    GroupInputSerializer, LocalGroupInputSerializer, SharedSoloInputSerializer, SoloInputSerializer,
)

@api_view(['POST'])
def recommend(request, group_id):
    """그룹 멤버들의 씨드곡 + 분위기 → 최대 20곡을 그룹 플레이리스트로 저장."""
    serializer = GroupInputSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    context = recommendation_context(group_id, request.user)
    return playlist_response(*services.group_playlist(context, serializer.validated_data, request.user))


@api_view(['POST'])
def recommend_solo(request):
    if 'people' in request.data:
        serializer = SharedSoloInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return playlist_response(*services.shared_solo_playlist(serializer.validated_data, request.user))
    serializer = SoloInputSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return playlist_response(*services.solo_playlist(serializer.validated_data, request.user))


@api_view(['POST'])
def recommend_local_group(request, group_id):
    group = group_for_member(group_id, request.user)
    serializer = LocalGroupInputSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return playlist_response(*services.local_group_playlist(group.pk, serializer.validated_data, request.user))


def playlist_response(playlist, tags, entries, fallback, member_ratio=None):
    return Response({
        'playlist_id': playlist.pk, 'title': playlist.title, 'mood_tags': tags, 'fallback': fallback,
        # AI가 상황을 어떻게 이해했는지. 수치 기반으로 골랐으면 빈 값
        'understood': getattr(playlist, 'understood', ''),
        # 상세 화면(F10)과 같은 비율이 나오도록 같은 계산을 사용
        'member_ratio': PlaylistDetailSerializer().get_member_ratio(playlist) if member_ratio is None else member_ratio,
        'tracks': [{**entry, 'track': TrackSerializer(entry['track']).data} for entry in entries],
    }, status=201)
