from rest_framework import serializers
from apps.music.models import Track
from apps.music.serializers import TrackSerializer
from .models import Group, GroupMember, INVITE_CODE_ALPHABET, INVITE_CODE_LENGTH


class GroupCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)


class JoinSerializer(serializers.Serializer):
    invite_code = serializers.CharField(max_length=32)
    group_id = serializers.IntegerField(required=False, min_value=1)

    def validate_invite_code(self, value):
        normalized = value.upper()
        if len(value) == INVITE_CODE_LENGTH and value.isascii() and all(
            character in INVITE_CODE_ALPHABET for character in normalized
        ):
            return normalized
        return value


class GroupMemberSerializer(serializers.ModelSerializer):
    nickname = serializers.SerializerMethodField()
    tracks = serializers.SerializerMethodField()

    class Meta:
        model = GroupMember
        fields = ['user_id', 'nickname', 'tracks']

    def get_nickname(self, member):
        return member.user.nickname or member.user.username

    def get_tracks(self, member):
        return TrackSerializer([seed.track for seed in member.seeds.all()], many=True).data


class GroupSerializer(serializers.ModelSerializer):
    members = GroupMemberSerializer(many=True)

    class Meta:
        model = Group
        fields = ['id', 'name', 'invite_code', 'members']


class GroupDetailSerializer(GroupSerializer):
    class Meta(GroupSerializer.Meta):
        fields = GroupSerializer.Meta.fields + ['owner_id']


class SeedSerializer(serializers.Serializer):
    track_ids = serializers.ListField(
        child=serializers.PrimaryKeyRelatedField(queryset=Track.objects.all()),
        min_length=1, max_length=5,
    )
    def validate_track_ids(self, tracks):
        if len({t.pk for t in tracks}) != len(tracks):
            raise serializers.ValidationError('중복 곡은 담을 수 없습니다.')
        return tracks
