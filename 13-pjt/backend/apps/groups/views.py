from rest_framework.decorators import api_view
from rest_framework.response import Response
from .serializers import GroupCreateSerializer, JoinSerializer, SeedSerializer
from .selectors import group_for_member
from apps.common import not_implemented

@api_view(['POST'])
def create_group(request):
    data = GroupCreateSerializer(data=request.data); data.is_valid(raise_exception=True)
    # TODO(양우진/F04): transaction 안에서 Group + 방장 GroupMember 생성.
    return not_implemented('F04', '양우진')
@api_view(['POST'])
def join_group(request):
    data = JoinSerializer(data=request.data); data.is_valid(raise_exception=True)
    # TODO(양우진/F04): 중복 참여 방지, 정원 6명, 동시 참여 경쟁 제어.
    return not_implemented('F04', '양우진')
@api_view(['GET'])
def group_detail(request, group_id):
    group_for_member(group_id, request.user)
    return not_implemented('F04', '양우진')
@api_view(['PUT'])
def replace_seeds(request, group_id):
    group_for_member(group_id, request.user)
    data = SeedSerializer(data=request.data); data.is_valid(raise_exception=True)
    # TODO(양우진/F05): 현재 요청자 멤버의 씨드만 atomic 교체.
    return not_implemented('F05', '양우진')
