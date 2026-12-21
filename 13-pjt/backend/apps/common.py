from rest_framework.response import Response

def not_implemented(feature, owner):
    return Response({'detail': f'{feature} 구현 예정', 'code': 'NOT_IMPLEMENTED', 'feature': feature, 'owner': owner}, status=501)
