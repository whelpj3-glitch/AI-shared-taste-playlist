from collections import Counter

from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.music.serializers import TrackSerializer
from .models import Comment, Playlist, PlaylistTrack


class PlaylistSummarySerializer(serializers.ModelSerializer):
    mood_tags = serializers.SlugRelatedField(many=True, read_only=True, slug_field='name')
    like_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Playlist
        fields = ['id', 'title', 'mood_tags', 'like_count']


class PublicGroupPlaylistSerializer(PlaylistSummarySerializer):
    group_id = serializers.IntegerField(read_only=True)
    group_name = serializers.CharField(source='group.name', read_only=True)
    is_member = serializers.BooleanField(read_only=True)

    class Meta(PlaylistSummarySerializer.Meta):
        fields = PlaylistSummarySerializer.Meta.fields + ['group_id', 'group_name', 'is_member']


class PlaylistTrackSerializer(serializers.ModelSerializer):
    track = TrackSerializer(read_only=True)

    class Meta:
        model = PlaylistTrack
        fields = ['track', 'reason', 'contributors']


class CommentSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()
    can_edit = serializers.SerializerMethodField()
    content = serializers.CharField(max_length=1000)

    class Meta:
        model = Comment
        fields = ['id', 'user', 'user_id', 'content', 'created_at', 'can_edit']

    def get_user(self, comment):
        return comment.user.nickname or comment.user.username

    def get_can_edit(self, comment):
        user = self.context.get('user')
        return bool(user and user.is_authenticated and comment.user_id == user.pk)


class PlaylistDetailSerializer(PlaylistSummarySerializer):
    tracks = PlaylistTrackSerializer(source='entries', many=True, read_only=True)
    comments = CommentSerializer(many=True, read_only=True)
    liked = serializers.SerializerMethodField()
    member_ratio = serializers.SerializerMethodField()

    class Meta(PlaylistSummarySerializer.Meta):
        fields = PlaylistSummarySerializer.Meta.fields + [
            'owner_id', 'is_public', 'tracks', 'comments', 'liked', 'member_ratio',
        ]

    def get_liked(self, playlist):
        user = self.context['user']
        return user.is_authenticated and playlist.like_users.filter(pk=user.pk).exists()

    def get_member_ratio(self, playlist):
        contributions = Counter()
        for entry in playlist.entries.all():
            contributors = set(entry.contributors)
            for user_id in contributors:
                contributions[user_id] += 1 / len(contributors)

        if not contributions:
            return []

        total = contributions.total()
        users = get_user_model().objects.in_bulk(contributions)
        return [
            {
                'user_id': user_id,
                'nickname': (users[user_id].nickname or users[user_id].username) if user_id in users else '',
                'ratio': score / total,
            }
            for user_id, score in sorted(contributions.items())
        ]


class PlaylistUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Playlist
        fields = ['title', 'is_public']

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if validated_data:
            instance.save(update_fields=validated_data.keys())
        return instance
