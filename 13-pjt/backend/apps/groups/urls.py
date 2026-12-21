from django.urls import path
from . import views
from apps.recommendations.views import recommend
urlpatterns = [
    path('', views.create_group, name='group-create'),
    path('members/', views.join_group, name='group-join'),
    path('<int:group_id>/', views.group_detail, name='group-detail'),
    path('<int:group_id>/seeds/', views.replace_seeds, name='group-seeds'),
    path('<int:group_id>/recommendations/', recommend, name='group-recommend'),
]
