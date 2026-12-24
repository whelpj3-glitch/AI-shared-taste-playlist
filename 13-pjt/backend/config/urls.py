from django.contrib import admin
from django.urls import include, path
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from apps.music.views import GenreListView, TagListView
@api_view(['GET'])
@permission_classes([AllowAny])
def health(request): return Response({'status': 'ok'})
urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/health/', health),
    path('api/v1/accounts/', include('apps.accounts.urls')),
    path('api/v1/tracks/', include('apps.music.urls')),
    path('api/v1/tags/', TagListView.as_view(), name='tag-list'),
    path('api/v1/genres/', GenreListView.as_view(), name='genre-list'),
    path('api/v1/groups/', include('apps.groups.urls')),
    path('api/v1/recommendations/', include('apps.recommendations.urls')),
    path('api/v1/playlists/', include('apps.community.urls')),
]
