from django.db.models import Q
from rest_framework import generics, serializers
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from .models import Track, Tag
from .serializers import TrackSerializer, TagSerializer
class TrackPagination(PageNumberPagination):
    page_size = 20
class TrackListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = TrackSerializer
    pagination_class = TrackPagination
    def get_queryset(self):
        q = self.request.query_params.get('q', '').strip()
        if not q or len(q) > 100:
            raise serializers.ValidationError({'q': '검색어는 1~100자입니다.'})
        return Track.objects.select_related('artist').prefetch_related('tags').filter(Q(title__icontains=q) | Q(artist__name__icontains=q)).order_by('id')
class TagListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = TagSerializer
    queryset = Tag.objects.order_by('name')
