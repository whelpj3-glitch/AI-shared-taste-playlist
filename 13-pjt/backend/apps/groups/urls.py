from django.urls import path
from . import views
from apps.recommendations.views import recommend, recommend_local_group
urlpatterns = [
    path('', views.group_collection, name='group-collection'),
    path('members/', views.join_group, name='group-join'),
    path('<int:group_id>/', views.group_detail, name='group-detail'),
    path('<int:group_id>/seeds/', views.replace_seeds, name='group-seeds'),
    path('<int:group_id>/recommendations/', recommend, name='group-recommend'),
    path('<int:group_id>/recommendations/local/', recommend_local_group, name='group-recommend-local'),
]
