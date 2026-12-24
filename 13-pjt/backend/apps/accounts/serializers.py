from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from rest_framework import serializers
from .models import User

class SignupSerializer(serializers.ModelSerializer):
    password1 = serializers.CharField(write_only=True, trim_whitespace=False)
    password2 = serializers.CharField(write_only=True, trim_whitespace=False)
    class Meta:
        model = User
        fields = ['username', 'nickname', 'password1', 'password2']
    def validate(self, attrs):
        if attrs['password1'] != attrs['password2']:
            raise serializers.ValidationError({'password2': '비밀번호가 일치하지 않습니다.'})
        try:
            validate_password(attrs['password1'], User(username=attrs['username']))
        except ValidationError as error:
            raise serializers.ValidationError({'password1': error.messages})
        return attrs
    def create(self, validated_data):
        validated_data.pop('password2')
        password = validated_data.pop('password1')
        return User.objects.create_user(password=password, **validated_data)

class GoogleLoginSerializer(serializers.Serializer):
    credential = serializers.CharField(max_length=4096)

class MeSerializer(serializers.ModelSerializer):
    favorite_genres = serializers.ListField(child=serializers.CharField(max_length=50), min_length=1, max_length=3, required=False)
    class Meta:
        model = User
        fields = ['id', 'username', 'nickname', 'favorite_genres', 'design_theme', 'design_style', 'playlist_view']
        read_only_fields = ['id', 'username']

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save(update_fields=validated_data.keys())
        return instance
