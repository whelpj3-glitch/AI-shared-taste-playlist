from django.contrib import admin
from .models import Group, GroupMember, SeedTrack

admin.site.register(Group)
admin.site.register(GroupMember)
admin.site.register(SeedTrack)
