from django.contrib import admin
from .models import Artist, Tag, Track

admin.site.register(Artist)
admin.site.register(Tag)
admin.site.register(Track)
