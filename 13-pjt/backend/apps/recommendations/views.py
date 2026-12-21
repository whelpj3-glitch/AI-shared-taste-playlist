from rest_framework.decorators import api_view
from apps.groups.selectors import recommendation_context
from apps.common import not_implemented
from .serializers import RecommendationInputSerializer

@api_view(['POST'])
def recommend(request, group_id):
    serializer = RecommendationInputSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    context = recommendation_context(group_id, request.user)
    # TODO(정진혁/F06-F08): services.generate_playlist(context, serializer.validated_data)
    # 완료 전 데모를 실제 AI 결과로 오인하지 않도록 501을 명시합니다.
    return not_implemented('F07', '정진혁')
