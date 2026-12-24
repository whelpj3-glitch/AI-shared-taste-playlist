from hashlib import sha256

from django.conf import settings
from django.core.cache import caches
from django.db.models import Case, F, IntegerField, Q, Value, When
from django.shortcuts import get_object_or_404
from rest_framework import generics, serializers
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView
from .aliases import lookup
from .genres import SURVEY_GENRES
from .catalog import AnalysisUnavailable, add_from_genius
from .integrations.client import IntegrationError
from .integrations.genius import search_tracks
from .integrations.youtube import VIDEO_ID, YouTubeQuotaExceeded, YouTubeRateLimited, find_video_ids
from .models import Track, Tag
from .serializers import TrackSerializer, TagSerializer
# 우리 곡이 이보다 적게 나오면 Genius에서도 찾음 (사용자가 추가한 곡은 세지 않음)
FEW_RESULTS = 5


def video_cache_key(track):
    """공개용 서버는 DB가 달라 같은 번호가 다른 곡일 수 있으므로, 번호 대신 곡명과 가수로 구분합니다."""
    return 'music:youtube:mv-first:' + sha256(f'{track.title}\0{track.artist.name}'.encode()).hexdigest()


class TrackPreviewThrottle(UserRateThrottle):
    scope = 'track_preview'
    rate = '30/min'


class TrackPreviewView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [TrackPreviewThrottle]

    def get(self, request, track_id):
        track = get_object_or_404(Track.objects.select_related('artist'), pk=track_id)
        expanded = request.query_params.get('more') == '1'
        saved_id = track.youtube_id if not expanded and VIDEO_ID.fullmatch(track.youtube_id) else ''
        cache = caches['youtube']
        initial_key = video_cache_key(track)
        key = f'{initial_key}:expanded' if expanded else initial_key
        candidates = cache.get(key)
        if candidates is None:
            if not settings.YOUTUBE_API_KEY.strip():
                return Response({'youtube_id': saved_id, 'youtube_status': 'available' if saved_id else 'not_configured'})
            if cache.get('music:youtube:quota'):
                return Response({'youtube_id': saved_id, 'youtube_status': 'available' if saved_id else 'quota_exceeded'})
            if cache.get('music:youtube:rate-limited'):
                return Response({'youtube_id': saved_id, 'youtube_status': 'available' if saved_id else 'rate_limited'})
            try:
                if expanded:
                    exclude = {track.youtube_id, *(cache.get(initial_key) or [])}
                    candidates = find_video_ids(track.title, track.artist.name, expanded=True, exclude=exclude)
                else:
                    candidates = find_video_ids(track.title, track.artist.name)
            except YouTubeQuotaExceeded:
                cache.set('music:youtube:quota', True, timeout=60 * 15)
                return Response({'youtube_id': saved_id, 'youtube_status': 'available' if saved_id else 'quota_exceeded'})
            except YouTubeRateLimited as error:
                cache.set('music:youtube:rate-limited', True, timeout=error.retry_after)
                return Response({'youtube_id': saved_id, 'youtube_status': 'available' if saved_id else 'rate_limited'})
            except IntegrationError:
                return Response({'detail': 'YouTube 검색에 실패했습니다. 잠시 후 다시 시도해 주세요.'}, status=503)
            cache.set(key, candidates, timeout=60 * 60 * (24 * 7 if candidates else 6))

        if saved_id and saved_id not in candidates:
            candidates = [*candidates, saved_id]
        if not candidates:
            return Response({'youtube_id': '', 'youtube_status': 'not_found'})
        return Response({
            'youtube_id': candidates[0], 'youtube_alternates': candidates[1:], 'youtube_status': 'available',
        })


def by_artist(name):
    """'IU'가 'Julius'에 걸리지 않게, `A, B`로 저장된 가수 중 한 명의 이름이 정확히 같은 곡만."""
    field = 'artist__name'
    return (Q(**{f'{field}__iexact': name}) | Q(**{f'{field}__istartswith': f'{name}, '})
            | Q(**{f'{field}__iendswith': f', {name}'}) | Q(**{f'{field}__icontains': f', {name}, '}))
class TrackPagination(PageNumberPagination):
    page_size = 20
class TrackListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = TrackSerializer
    pagination_class = TrackPagination

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        query = request.query_params.get('q', '').strip()
        if (request.query_params.get('include_genius') == '1'
                and request.query_params.get('page', '1') == '1'
                and request.user.is_authenticated and len(query) >= 2
                and self.get_queryset().exclude(source=Track.Source.GENIUS).count() < FEW_RESULTS):
            try:
                shown = {track['genius_url'] for track in response.data['results']}
                response.data['genius_results'] = [s for s in search_tracks(query) if s['genius_url'] not in shown]
            except IntegrationError:
                response.data['genius_unavailable'] = True
        return response
    def get_queryset(self):
        q = self.request.query_params.get('q', '').strip()
        if not q or len(q) > 100:
            raise serializers.ValidationError({'q': '검색어는 1~100자입니다.'})
        artists, songs = lookup(q)
        korean = Q(pk__in=[])
        for name in artists:
            korean |= by_artist(name)
        for title, name in songs:
            korean |= Q(title__istartswith=title) & by_artist(name)
        # 한글 이름으로 찾은 것과 정확히 같은 가수·곡명 → 앞부분이 같은 것 → 포함하는 것 순서, 같은 순위 안에서는 인기순
        rank = Case(
            When(korean | Q(artist__name__iexact=q) | Q(title__iexact=q), then=Value(0)),
            When(Q(artist__name__istartswith=q) | Q(title__istartswith=q), then=Value(1)),
            default=Value(2), output_field=IntegerField())
        return (Track.objects.select_related('artist').prefetch_related('tags')
                .filter(korean | Q(title__icontains=q) | Q(artist__name__icontains=q))
                .order_by(rank, F('popularity').desc(nulls_last=True), 'id'))
class GeniusAddThrottle(UserRateThrottle):
    """iTunes 제한(분당 약 20회)과 AI 사용량 보호."""
    scope = 'genius_add'
    rate = '15/minute'


class GeniusAddView(APIView):
    """Genius 검색 결과를 우리 곡으로 추가. 이미 있는 곡이면 그 곡을 돌려줍니다."""
    permission_classes = [IsAuthenticated]
    throttle_classes = [GeniusAddThrottle]

    def post(self, request):
        genius_id = serializers.IntegerField(min_value=1, max_value=10 ** 12)
        try:
            value = genius_id.run_validation(request.data.get('genius_id'))
        except serializers.ValidationError as error:
            raise serializers.ValidationError({'genius_id': error.detail}) from None
        try:
            track, created = add_from_genius(value, user=request.user)
        except IntegrationError:
            return Response({'detail': 'Genius에서 곡 정보를 가져오지 못했어요. 잠시 뒤 다시 담아 주세요.'}, status=503)
        except AnalysisUnavailable:
            return Response({'detail': '곡의 분위기를 분석하지 못해 담지 못했어요. 잠시 뒤 다시 담아 주세요.'}, status=503)
        return Response(TrackSerializer(track).data, status=201 if created else 200)


class TagListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = TagSerializer
    queryset = Tag.objects.order_by('name')
class GenreListView(APIView):
    """설문(F02) 선택지. genres.SURVEY_GENRES 중 실제 곡이 있는 장르만 그 순서대로 줍니다."""
    permission_classes = [AllowAny]
    def get(self, request):
        present = set(Track.objects.filter(genre__in=SURVEY_GENRES).values_list('genre', flat=True).distinct())
        return Response([genre for genre in SURVEY_GENRES if genre in present])
