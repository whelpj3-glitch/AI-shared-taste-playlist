from django.urls import path
from .views import GeniusAddView, TrackListView, TrackPreviewView
urlpatterns = [
    path('', TrackListView.as_view(), name='track-list'),
    path('genius/', GeniusAddView.as_view(), name='track-genius-add'),
    path('<int:track_id>/preview/', TrackPreviewView.as_view(), name='track-preview'),
]
