from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, ValidationError
from .selectors import visible_playlist
from apps.common import not_implemented

@api_view(['GET'])
@permission_classes([AllowAny])
def playlist_list(request):
    # TODO(양우진/F10): 공개 목록만, ordering=-likes/-created_at, 10개 페이지네이션.
    return not_implemented('F10', '양우진')
@api_view(['GET', 'PATCH'])
@permission_classes([AllowAny])
def playlist_detail(request, playlist_id):
    if request.method == 'PATCH':
        for permission in [IsAuthenticated()]:
            if not permission.has_permission(request, None):
                from rest_framework.exceptions import NotAuthenticated
                raise NotAuthenticated()
    playlist = visible_playlist(playlist_id, request.user)
    if request.method == 'PATCH' and playlist.owner_id != request.user.pk:
        raise PermissionDenied('작성자만 수정할 수 있습니다.')
    return not_implemented('F10', '양우진')
@api_view(['POST'])
def comments(request, playlist_id):
    visible_playlist(playlist_id, request.user)
    if not str(request.data.get('content', '')).strip():
        raise ValidationError({'content': '댓글을 입력하세요.'})
    return not_implemented('F11', '양우진')
@api_view(['POST'])
def likes(request, playlist_id):
    visible_playlist(playlist_id, request.user)
    return not_implemented('F11', '양우진')
