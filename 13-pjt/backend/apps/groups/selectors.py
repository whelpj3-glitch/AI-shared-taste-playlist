"""양우진 소유: 추천은 이 경계만 호출. 그룹 모델을 직접 수정하지 않습니다."""
from django.db.models import Prefetch, prefetch_related_objects
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied, ValidationError
from .models import Group, GroupMember, SeedTrack


def load_group_members(group):
    seeds = SeedTrack.objects.select_related('track__artist').prefetch_related('track__tags').order_by('pk')
    members = (
        GroupMember.objects.select_related('user')
        .prefetch_related(Prefetch('seeds', queryset=seeds))
        .order_by('pk')
    )
    prefetch_related_objects([group], Prefetch('members', queryset=members))
    return group

def group_for_member(group_id, user):
    group = get_object_or_404(Group, pk=group_id)
    if not group.members.filter(user=user).exists():
        raise PermissionDenied('그룹 멤버만 접근할 수 있습니다.')
    return group

def recommendation_context(group_id, user):
    group = group_for_member(group_id, user)
    members = list(group.members.select_related('user').prefetch_related('seeds__track'))
    if not 2 <= len(members) <= 6 or any(not m.seeds.all() for m in members):
        raise ValidationError({'detail': '2~6명 모두 좋아하는 곡을 1개 이상 담아야 합니다.'})
    return {'group_id': group.pk, 'members': [
        {'user_id': m.user_id, 'nickname': m.user.nickname or m.user.username,
         'favorite_genres': m.user.favorite_genres, 'track_ids': [s.track_id for s in m.seeds.all()]}
        for m in members
    ]}
