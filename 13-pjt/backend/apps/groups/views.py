from django.db import IntegrityError, transaction
from django.db.models import Count, F, Subquery
from rest_framework import status
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.exceptions import APIException, NotFound, PermissionDenied
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from apps.music.serializers import TrackSerializer
from .models import Group, GroupMember, SeedTrack, invite_code
from .selectors import group_for_member, load_group_members
from .serializers import (
    GroupCreateSerializer, GroupDetailSerializer, GroupMemberSerializer,
    GroupSerializer, JoinSerializer, SeedSerializer,
)


MAX_GROUP_MEMBERS = 6


class GroupJoinThrottle(UserRateThrottle):
    scope = 'group_join'
    rate = '30/min'


def create_group(owner, name):
    for _ in range(5):
        code = invite_code()
        try:
            with transaction.atomic():
                group = Group.objects.create(owner=owner, name=name, invite_code=code)
                GroupMember.objects.create(group=group, user=owner)
            return group
        except IntegrityError:
            if not Group.objects.filter(invite_code=code).exists():
                raise
    raise APIException('초대 코드를 만들지 못했습니다. 잠시 후 다시 시도해 주세요.', code='invite_code_unavailable')


@api_view(['GET', 'POST'])
def group_collection(request):
    if request.method == 'GET':
        membership = GroupMember.objects.filter(user=request.user).values('group_id')
        groups = (
            Group.objects.filter(pk__in=Subquery(membership))
            .annotate(member_count=Count('members'))
            .order_by('-created_at', '-pk')
            .values('id', 'name', 'member_count')
        )
        return Response(list(groups))
    serializer = GroupCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    group = create_group(request.user, **serializer.validated_data)
    return Response(GroupSerializer(load_group_members(group)).data, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@throttle_classes([GroupJoinThrottle])
def join_group(request):
    serializer = JoinSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    groups = Group.objects.filter(invite_code=serializer.validated_data['invite_code'])
    selected_group_id = serializer.validated_data.get('group_id')
    if selected_group_id is not None:
        groups = groups.filter(pk=selected_group_id)
    with transaction.atomic():
        # Acquire SQLite's write lock before reading the roster. A row lock
        # via select_for_update() has no effect on SQLite.
        if not groups.update(invite_code=F('invite_code')):
            if selected_group_id is not None:
                raise NotFound('선택한 그룹의 초대 코드를 확인해 주세요.')
            raise NotFound('초대 코드에 해당하는 그룹이 없습니다.')
        group = groups.get()
        members = group.members.all()
        already_joined = members.filter(user=request.user).exists()
        if not already_joined:
            if members.count() >= MAX_GROUP_MEMBERS:
                return Response(
                    {'detail': f'그룹은 최대 {MAX_GROUP_MEMBERS}명까지 참여할 수 있습니다.'},
                    status=status.HTTP_409_CONFLICT,
                )
            GroupMember.objects.create(group=group, user=request.user)

    data = GroupMemberSerializer(load_group_members(group).members.all(), many=True).data
    return Response(
        {'group_id': group.pk, 'members': data},
        status=status.HTTP_200_OK if already_joined else status.HTTP_201_CREATED,
    )


@api_view(['GET', 'DELETE'])
def group_detail(request, group_id):
    if request.method == 'DELETE':
        groups = Group.objects.filter(pk=group_id)
        owned = groups.filter(owner=request.user)
        with transaction.atomic():
            if not owned.update(name=F('name')):
                if not groups.exists():
                    raise NotFound()
                raise PermissionDenied('방장만 그룹을 삭제할 수 있습니다.')
            owned.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    group = group_for_member(group_id, request.user)
    return Response(GroupDetailSerializer(load_group_members(group)).data)


@api_view(['PUT'])
def replace_seeds(request, group_id):
    group = group_for_member(group_id, request.user)
    serializer = SeedSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    tracks = serializer.validated_data['track_ids']

    membership = group.members.filter(user=request.user)
    with transaction.atomic():
        # Use a write lock so simultaneous replacements also serialize on SQLite.
        if not membership.update(joined_at=F('joined_at')):
            raise PermissionDenied('그룹 멤버만 접근할 수 있습니다.')
        member = membership.get()
        member.seeds.all().delete()
        SeedTrack.objects.bulk_create([SeedTrack(member=member, track=track) for track in tracks])

    return Response({
        'member': member.pk,
        'tracks': TrackSerializer(tracks, many=True).data,
    })
