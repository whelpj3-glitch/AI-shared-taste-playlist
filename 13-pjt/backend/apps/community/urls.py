from django.urls import path
from . import views
urlpatterns = [
    path('', views.playlist_list, name='playlist-list'),
    path('mine/', views.my_playlists, name='my-playlists'),
    path('<int:playlist_id>/', views.playlist_detail, name='playlist-detail'),
    path('<int:playlist_id>/comments/', views.comments, name='playlist-comments'),
    path('<int:playlist_id>/comments/<int:comment_id>/', views.comment_detail, name='playlist-comment'),
    path('<int:playlist_id>/likes/', views.likes, name='playlist-likes'),
]
