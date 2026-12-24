from django.urls import path
from .views import recommend_solo
urlpatterns = [
    path('solo/', recommend_solo, name='recommend-solo'),
]
