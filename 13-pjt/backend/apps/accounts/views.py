from django.conf import settings
from django.db import transaction
from rest_framework import generics, status
from rest_framework.exceptions import NotFound
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from . import google
from .serializers import GoogleLoginSerializer, SignupSerializer, MeSerializer

class SignupView(generics.CreateAPIView):
    permission_classes = [AllowAny]
    serializer_class = SignupSerializer
    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)
        return Response({'key': token.key}, status=status.HTTP_201_CREATED)

class GoogleLoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response({'client_id': settings.GOOGLE_CLIENT_ID})  # 공개해도 되는 값. 비어 있으면 화면에서 버튼을 숨김

    def post(self, request):
        if not settings.GOOGLE_CLIENT_ID:
            raise NotFound('구글 로그인이 설정되지 않았습니다.')
        serializer = GoogleLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user, created = google.sign_in(serializer.validated_data['credential'])
        token, _ = Token.objects.get_or_create(user=user)
        return Response({'key': token.key, 'created': created},
                        status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = MeSerializer
    http_method_names = ['get', 'patch', 'head', 'options']
    def get_object(self):
        return self.request.user
