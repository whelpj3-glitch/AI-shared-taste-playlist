import secrets
from django.conf import settings
from django.db import models

INVITE_CODE_LENGTH = 8
INVITE_CODE_ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'


def invite_code():
    return ''.join(secrets.choice(INVITE_CODE_ALPHABET) for _ in range(INVITE_CODE_LENGTH))


class Group(models.Model):
    name = models.CharField(max_length=100)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='owned_groups')
    invite_code = models.CharField(max_length=32, unique=True, default=invite_code, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
class GroupMember(models.Model):
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='members')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='group_memberships')
    joined_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['group','user'], name='unique_group_user')]
class SeedTrack(models.Model):
    member = models.ForeignKey(GroupMember, on_delete=models.CASCADE, related_name='seeds')
    track = models.ForeignKey('music.Track', on_delete=models.CASCADE)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['member','track'], name='unique_member_track')]
