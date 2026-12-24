from rest_framework.throttling import SimpleRateThrottle


class SharedAIThrottle(SimpleRateThrottle):
    """공개 주소에서 AI 사용량이 과하게 나가지 않도록, 추천 요청을 방문자 모두 합쳐 제한합니다."""
    scope = 'shared-ai'
    rate = '60/hour'

    def get_cache_key(self, request, view):
        if request.method == 'POST' and '/recommendations/' in request.path:
            return 'share-ai-total'
        return None
