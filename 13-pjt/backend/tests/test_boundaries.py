from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase
from apps.music.models import Artist, Track, Tag
from apps.groups.models import Group, GroupMember, SeedTrack
from apps.groups.selectors import recommendation_context
from apps.community.models import Comment, Playlist, PlaylistTrack
from apps.community.services import save_recommendation

@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'],GMS_API_KEY='')
class BoundaryTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='alice', password='Secret-987!')
        self.other = get_user_model().objects.create_user(username='bob', password='Secret-876!')
        self.token = Token.objects.create(user=self.user)
        artist = Artist.objects.create(name='Demo Artist')
        self.tracks = [Track.objects.create(title=f'Demo {i}', artist=artist) for i in range(6)]
        self.tag, _ = Tag.objects.get_or_create(name='차분')  # 0003 migration이 기본 태그를 만듦
    def auth(self): self.client.credentials(HTTP_AUTHORIZATION='Token '+self.token.key)

    def test_playlist_view_is_saved_per_account(self):
        path = '/api/v1/accounts/me/'
        self.auth()
        self.assertEqual(self.client.get(path).data['playlist_view'], 'cards')
        self.assertEqual(self.client.patch(path, {'playlist_view': 'cds'}).data['playlist_view'], 'cds')
        self.assertEqual(self.client.patch(path, {'playlist_view': 'invalid'}).status_code, 400)
        self.assertEqual(self.client.get(path).data['playlist_view'], 'cds')

        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(path).data['playlist_view'], 'cards')

    def test_design_is_validated_and_saved_per_account(self):
        path = '/api/v1/accounts/me/'
        self.auth()
        self.assertEqual(self.client.get(path).data['design_theme'], 'duotone')
        response = self.client.patch(path, {'design_theme': 'neon', 'design_style': 'wide', 'favorite_genres': ['pop']})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.patch(path, {'design_style': 'calm'}).data['favorite_genres'], ['pop'])
        for invalid in ({'design_theme': 'unknown'}, {'design_style': 'split'}):
            self.assertEqual(self.client.patch(path, invalid).status_code, 400)

        self.client.force_authenticate(self.other)
        other = self.client.get(path).data
        self.assertEqual((other['design_theme'], other['design_style']), ('duotone', 'default'))
        self.assertEqual(self.client.patch(path, {'design_theme': 'pastel'}).status_code, 200)
        self.client.force_authenticate(user=None)
        self.auth()
        saved = self.client.get(path).data
        self.assertEqual((saved['design_theme'], saved['design_style'], saved['favorite_genres']), ('neon', 'calm', ['pop']))

    def test_playlist_delete_uses_visibility_and_preserves_catalog(self):
        group = self.group()
        record = Playlist.objects.create(owner=self.user, group=group, title='Group private')
        hidden = Playlist.objects.create(owner=self.user, title='Owner private')
        public = Playlist.objects.create(owner=self.user, title='Public', is_public=True)
        path = lambda playlist: f'/api/v1/playlists/{playlist.pk}/'
        entry = PlaylistTrack.objects.create(playlist=record, track=self.tracks[0], order=1)
        comment = Comment.objects.create(playlist=record, user=self.other, content='Test')
        self.assertEqual(self.client.delete(path(public)).status_code, 401)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.delete(path(public)).status_code, 403)
        self.assertEqual(self.client.delete(path(record)).status_code, 403)
        self.assertEqual(self.client.delete(path(hidden)).status_code, 404)
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.delete(path(record)).status_code, 204)
        self.assertEqual(self.client.delete(path(record)).status_code, 404)
        self.assertFalse(PlaylistTrack.objects.filter(pk=entry.pk).exists())
        self.assertFalse(Comment.objects.filter(pk=comment.pk).exists())
        self.assertTrue(Track.objects.filter(pk=self.tracks[0].pk).exists())
        self.assertTrue(Group.objects.filter(pk=group.pk).exists())

    def test_comment_delete_is_limited_to_its_author(self):
        public = Playlist.objects.create(owner=self.user, title='Public', is_public=True)
        elsewhere = Playlist.objects.create(owner=self.user, title='Another', is_public=True)
        comment = Comment.objects.create(playlist=public, user=self.other, content='Mine')
        path = lambda playlist: f'/api/v1/playlists/{playlist.pk}/comments/{comment.pk}/'
        self.assertEqual(self.client.delete(path(public)).status_code, 401)
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.delete(path(public)).status_code, 403)  # 플레이리스트 주인도 남의 댓글은 못 지움
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.delete(path(elsewhere)).status_code, 404)
        self.assertTrue(Comment.objects.filter(pk=comment.pk).exists())
        shown = self.client.get(f'/api/v1/playlists/{public.pk}/').data['comments']
        self.assertEqual([row['user_id'] for row in shown], [self.other.pk])
        self.assertEqual(self.client.delete(path(public)).status_code, 204)
        self.assertEqual(self.client.delete(path(public)).status_code, 404)
        self.assertFalse(Comment.objects.exists())

    def test_group_delete_preserves_playlists_for_their_creators(self):
        group = self.group()
        path = f'/api/v1/groups/{group.pk}/'
        owner_playlist = Playlist.objects.create(owner=self.user, group=group, title='Owner list')
        member_playlist = Playlist.objects.create(owner=self.other, group=group, title='Member list')
        entry = PlaylistTrack.objects.create(playlist=member_playlist, track=self.tracks[0], order=1)
        member_ids = list(group.members.values_list('pk', flat=True))
        outsider = get_user_model().objects.create_user(username='outsider')
        self.assertEqual(self.client.delete(path).status_code, 401)
        for user in [self.other, outsider]:
            self.client.force_authenticate(user)
            self.assertEqual(self.client.delete(path).status_code, 403)
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.delete(path).status_code, 204)
        self.assertEqual(self.client.delete(path).status_code, 404)
        self.assertFalse(GroupMember.objects.filter(pk__in=member_ids).exists())
        self.assertFalse(SeedTrack.objects.filter(member_id__in=member_ids).exists())
        self.assertTrue(PlaylistTrack.objects.filter(pk=entry.pk).exists())
        for playlist in [member_playlist, owner_playlist]:
            playlist.refresh_from_db()
            self.assertIsNone(playlist.group_id)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(f'/api/v1/playlists/{member_playlist.pk}/').status_code, 200)
        self.assertEqual(self.client.get(f'/api/v1/playlists/{owner_playlist.pk}/').status_code, 404)

    def group(self):
        group=Group.objects.create(name='Room',owner=self.user)
        for user, tracks in [(self.user,self.tracks[:3]),(self.other,self.tracks[3:])]:
            member=GroupMember.objects.create(group=group,user=user)
            SeedTrack.objects.bulk_create([SeedTrack(member=member,track=t) for t in tracks])
        return group
    def test_auth_signup_login_logout_and_survey(self):
        body={'username':'charlie','nickname':'C','password1':'Creative-928!','password2':'Creative-928!'}
        signup=self.client.post('/api/v1/accounts/signup/',body)
        self.assertEqual(signup.status_code,201)
        self.assertEqual(set(signup.data),{'key'})
        self.client.credentials(HTTP_AUTHORIZATION='Token '+signup.data['key'])
        response=self.client.patch('/api/v1/accounts/me/',{'favorite_genres':['pop']},format='json')
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.data['favorite_genres'],['pop'])
        self.assertEqual(self.client.patch('/api/v1/accounts/me/',{'favorite_genres':[]},format='json').status_code,400)
        self.assertEqual(self.client.post('/api/v1/accounts/logout/').status_code,200)
        self.assertEqual(self.client.get('/api/v1/accounts/me/').status_code,401)
        self.client.credentials()
        self.assertEqual(set(self.client.post('/api/v1/accounts/login/',{'username':'charlie','password':'Creative-928!'}).data),{'key'})
    def test_catalog_contract(self):
        self.assertEqual(self.client.get('/api/v1/tracks/').status_code,400)
        response=self.client.get('/api/v1/tracks/?q=Demo')
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.data['count'],6)
        self.assertEqual(response.data['results'][0]['artist'],'Demo Artist')
        self.assertIn('차분', [t['name'] for t in self.client.get('/api/v1/tags/').data])
    def test_private_endpoints_require_auth(self):
        for path,body in [('/api/v1/groups/',{'name':'Room'}),('/api/v1/groups/members/',{'invite_code':'code'}),('/api/v1/groups/1/recommendations/',{'mood_text':'calm'}),('/api/v1/playlists/1/comments/',{'content':'hello'}),('/api/v1/playlists/1/likes/',{})]:
            self.assertEqual(self.client.post(path,body,format='json').status_code,401)
    def test_group_nonmember_cannot_seed_or_recommend(self):
        group=Group.objects.create(name='Private',owner=self.other)
        GroupMember.objects.create(group=group,user=self.other)
        self.auth()
        self.assertEqual(self.client.put(f'/api/v1/groups/{group.pk}/seeds/',{'track_ids':[t.pk for t in self.tracks[:3]]},format='json').status_code,403)
        self.assertEqual(self.client.post(f'/api/v1/groups/{group.pk}/recommendations/',{'mood_text':'calm'},format='json').status_code,403)
    def test_readiness_and_validation(self):
        group=self.group();self.auth()
        context=recommendation_context(group.pk,self.user)
        self.assertEqual(len(context['members']),2)
        endpoint=f'/api/v1/groups/{group.pk}/recommendations/'
        self.assertEqual(self.client.post(endpoint,{},format='json').status_code,400)
        self.assertEqual(self.client.post(endpoint,{'tags':['unknown']},format='json').status_code,400)
        response=self.client.post(endpoint,{'tags':['차분']},format='json')
        self.assertEqual(response.status_code,400)  # Demo 곡에는 분위기 수치가 없음
        self.assertIn('분위기 수치',response.data['detail'])
        SeedTrack.objects.all().delete()
        self.assertEqual(self.client.post(endpoint,{'mood_text':'calm'},format='json').status_code,400)
    def test_private_playlist_and_ownership(self):
        playlist=Playlist.objects.create(owner=self.other,title='Private')
        path=f'/api/v1/playlists/{playlist.pk}/'
        self.assertEqual(self.client.get(path).status_code,404)
        self.auth();self.assertEqual(self.client.get(path).status_code,404)
        playlist.is_public=True;playlist.save()
        self.assertEqual(self.client.get(path).status_code,200)
        self.assertEqual(self.client.patch(path,{'title':'attack'},format='json').status_code,403)
    def test_group_member_can_view_but_not_edit_private_result(self):
        group=self.group();self.auth()
        playlist=Playlist.objects.create(owner=self.other,title='Group result',group=group)
        path=f'/api/v1/playlists/{playlist.pk}/'
        self.assertEqual(self.client.get(path).status_code,200)
        self.assertEqual(self.client.patch(path,{'title':'attack'},format='json').status_code,403)
        GroupMember.objects.filter(group=group,user=self.user).delete()
        self.assertEqual(self.client.get(path).status_code,404)
    def test_cross_app_save_keeps_order_and_contributors(self):
        group=self.group()
        playlist=save_recommendation(owner=self.user,group_id=group.pk,title='Result',mood_text='night',tag_ids=[self.tag.pk],entries=[{'track_id':t.pk,'reason':'demo','contributors':[self.user.pk]} for t in reversed(self.tracks)])
        self.assertFalse(playlist.is_public)
        self.assertEqual(list(playlist.entries.values_list('track_id',flat=True)),[t.pk for t in reversed(self.tracks)])
        self.assertEqual(playlist.entries.first().contributors,[self.user.pk])
    def test_seed_input_rejects_duplicates_and_wrong_count(self):
        group=self.group();self.auth();path=f'/api/v1/groups/{group.pk}/seeds/'
        self.assertEqual(self.client.put(path,{'track_ids':[self.tracks[0].pk]*3},format='json').status_code,400)
        self.assertEqual(self.client.put(path,{'track_ids':[]},format='json').status_code,400)
        self.assertEqual(self.client.put(path,{'track_ids':[self.tracks[0].pk]},format='json').status_code,200)

    def test_seed_replacement_preserves_other_members_and_request_order(self):
        group = self.group()
        self.auth()
        path = f'/api/v1/groups/{group.pk}/seeds/'
        track_ids = [track.pk for track in reversed(self.tracks[2:])]
        for _ in range(2):
            response = self.client.put(path, {'track_ids': track_ids}, format='json')
            self.assertEqual(response.status_code, 200)
            self.assertEqual([track['id'] for track in response.data['tracks']], track_ids)
        members = self.client.get(f'/api/v1/groups/{group.pk}/').data['members']
        self.assertEqual([track['id'] for track in members[0]['tracks']], track_ids)
        self.assertEqual([track['id'] for track in members[1]['tracks']], [track.pk for track in self.tracks[3:]])

    def test_public_playlist_ordering_pagination_and_reactions(self):
        playlists = [Playlist.objects.create(owner=self.user, title=f'Public {i}', is_public=True) for i in range(11)]
        playlists[0].like_users.add(self.other)
        private = Playlist.objects.create(owner=self.other, title='Private')
        response = self.client.get('/api/v1/playlists/', {'ordering': '-likes'})
        self.assertEqual(response.data['count'], 11)
        self.assertEqual(len(response.data['results']), 10)
        self.assertEqual(response.data['results'][0]['id'], playlists[0].pk)
        self.assertEqual(len(self.client.get('/api/v1/playlists/', {'page': 2}).data['results']), 1)
        path = f'/api/v1/playlists/{playlists[0].pk}/'
        self.assertEqual(self.client.patch(path, {'title': 'Denied'}).status_code, 401)
        self.auth()
        self.assertEqual(self.client.post(f'/api/v1/playlists/{private.pk}/likes/').status_code, 404)
        self.assertEqual(self.client.post(path + 'likes/').data, {'liked': True, 'like_count': 2})
        self.assertEqual(self.client.post(path + 'likes/').data, {'liked': False, 'like_count': 1})
        self.assertEqual(self.client.post(path + 'comments/', {'content': 'a' * 1001}).status_code, 400)
        self.assertEqual(self.client.post(path + 'comments/', {'content': ' Nice! '}).status_code, 201)
        self.assertEqual(self.client.get(path).data['comments'][0]['content'], 'Nice!')
        self.assertEqual(self.client.patch(path, {'title': 'Renamed', 'is_public': False}, format='json').status_code, 200)
        self.client.credentials()
        self.assertEqual(self.client.get(path).status_code, 404)

    def test_public_playlist_mood_filters_before_pagination(self):
        drive = Tag.objects.create(name='테스트 드라이브')
        private_mood = Tag.objects.create(name='비공개 전용 태그')
        matching = Playlist.objects.create(owner=self.user, title='Matching', is_public=True)
        matching.mood_tags.add(self.tag, drive)
        matching.like_users.add(self.other)
        for index in range(10):
            item = Playlist.objects.create(owner=self.user, title=f'Other {index}', is_public=True)
            item.mood_tags.add(self.tag)
        hidden = Playlist.objects.create(owner=self.other, title='Private')
        hidden.mood_tags.add(drive, private_mood)

        response = self.client.get('/api/v1/playlists/', {'mood': drive.name})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual([(item['id'], item['like_count']) for item in response.data['results']], [(matching.pk, 1)])
        self.assertCountEqual(response.data['available_moods'], [self.tag.name, drive.name])
        self.assertEqual(self.client.get('/api/v1/playlists/', {'mood': private_mood.name}).data['results'], [])

    def test_only_comment_author_can_edit_or_delete(self):
        self.user.nickname = self.other.nickname = '같은 닉네임'
        self.user.save(update_fields=['nickname'])
        self.other.save(update_fields=['nickname'])
        playlist = Playlist.objects.create(owner=self.other, title='Public', is_public=True)
        detail = f'/api/v1/playlists/{playlist.pk}/'
        self.auth()
        created = self.client.post(detail + 'comments/', {'content': 'Original'}).data
        self.assertTrue(created['can_edit'])
        path = f"{detail}comments/{created['id']}/"
        self.assertTrue(self.client.get(detail).data['comments'][0]['can_edit'])

        self.client.credentials()
        self.assertFalse(self.client.get(detail).data['comments'][0]['can_edit'])
        self.assertEqual(self.client.patch(path, {'content': 'Anonymous'}).status_code, 401)
        self.assertEqual(self.client.delete(path).status_code, 401)
        self.client.force_authenticate(self.other)
        self.assertFalse(self.client.get(detail).data['comments'][0]['can_edit'])
        self.assertEqual(self.client.patch(path, {'content': 'Playlist owner'}).status_code, 403)
        self.assertEqual(self.client.delete(path).status_code, 403)

        self.client.force_authenticate(self.user)
        for content in ('   ', 'a' * 1001):
            self.assertEqual(self.client.patch(path, {'content': content}, format='json').status_code, 400)
        edited = self.client.patch(path, {'content': ' Updated '})
        self.assertEqual(edited.status_code, 200)
        self.assertEqual(edited.data, {**created, 'content': 'Updated'})
        self.assertEqual(self.client.get(detail).data['comments'][0]['content'], 'Updated')
        self.assertEqual(self.client.delete(path).status_code, 204)
        self.assertEqual(self.client.get(detail).data['comments'], [])
        self.assertTrue(Playlist.objects.filter(pk=playlist.pk).exists())

    def test_comment_edit_respects_playlist_visibility_and_comment_scope(self):
        hidden = Playlist.objects.create(owner=self.other, title='Private')
        public = Playlist.objects.create(owner=self.other, title='Public', is_public=True)
        comment = Comment.objects.create(playlist=hidden, user=self.user, content='Existing')
        self.auth()
        for playlist in (hidden, public):
            path = f'/api/v1/playlists/{playlist.pk}/comments/{comment.pk}/'
            self.assertEqual(self.client.patch(path, {'content': 'Denied'}).status_code, 404)
            self.assertEqual(self.client.delete(path).status_code, 404)
        comment.refresh_from_db()
        self.assertEqual(comment.content, 'Existing')

    def test_home_group_feed_excludes_private_and_individual_playlists(self):
        group = self.group()
        playlist = Playlist.objects.create(owner=self.user, title='Public group', group=group, is_public=True)
        Playlist.objects.create(owner=self.user, title='Private group', group=group)
        Playlist.objects.create(owner=self.user, title='Public solo', is_public=True)
        path = '/api/v1/playlists/?scope=groups'
        rows = self.client.get(path).data['results']
        self.assertEqual(rows, [{
            'id': playlist.pk, 'title': playlist.title, 'mood_tags': [], 'like_count': 0,
            'group_id': group.pk, 'group_name': group.name, 'is_member': False,
        }])
        self.auth()
        self.assertTrue(self.client.get(path).data['results'][0]['is_member'])

    def test_home_join_requires_code_for_selected_group(self):
        first = Group.objects.create(owner=self.other, name='First')
        second = Group.objects.create(owner=self.other, name='Second')
        self.auth()
        url = '/api/v1/groups/members/'
        response = self.client.post(url, {'group_id': first.pk, 'invite_code': second.invite_code})
        self.assertEqual(response.status_code, 404)
        self.assertFalse(GroupMember.objects.filter(user=self.user).exists())
        response = self.client.post(url, {'group_id': first.pk, 'invite_code': first.invite_code})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['group_id'], first.pk)
        self.assertTrue(GroupMember.objects.filter(group=first, user=self.user).exists())

    def test_short_invite_code_retries_collision_and_accepts_lowercase(self):
        self.auth()
        existing = Group.objects.create(owner=self.other, name='Existing', invite_code='ABCD2345')
        with patch('apps.groups.views.invite_code', side_effect=[existing.invite_code, 'WXYZ6789']):
            created = self.client.post('/api/v1/groups/', {'name': 'New room'})
        self.assertEqual(created.status_code, 201)
        self.assertRegex(created.data['invite_code'], r'^[A-HJ-NP-Z2-9]{8}$')
        self.assertEqual(Group.objects.get(pk=existing.pk).invite_code, existing.invite_code)

        self.client.force_authenticate(self.other)
        url = '/api/v1/groups/members/'
        body = {'invite_code': '  ' + created.data['invite_code'].lower() + '  '}
        joined = self.client.post(url, body)
        self.assertEqual(joined.status_code, 201)
        self.assertEqual(joined.data['group_id'], created.data['id'])
        self.assertEqual(self.client.post(url, body).status_code, 200)
        self.assertEqual(GroupMember.objects.filter(group_id=created.data['id']).count(), 2)

    def test_legacy_invite_code_preserves_case(self):
        self.auth()
        code = 'Old_MiXeD-Code12'
        group = Group.objects.create(owner=self.other, name='Legacy', invite_code=code)
        url = '/api/v1/groups/members/'
        self.assertEqual(self.client.post(url, {'invite_code': code.lower()}).status_code, 404)
        joined = self.client.post(url, {'invite_code': code})
        self.assertEqual(joined.status_code, 201)
        self.assertEqual(joined.data['group_id'], group.pk)

    def test_repeated_invite_attempts_are_limited_per_account(self):
        self.auth()
        key = f'throttle_group_join_{self.user.pk}'
        cache.delete(key)
        self.addCleanup(cache.delete, key)
        url = '/api/v1/groups/members/'
        for _ in range(30):
            self.assertEqual(self.client.post(url, {'invite_code': 'INVALID9'}).status_code, 404)
        self.assertEqual(self.client.post(url, {'invite_code': 'INVALID9'}).status_code, 429)

    def test_my_groups_and_playlists_include_private_group_results(self):
        group = self.group()
        others = Group.objects.create(owner=self.other, name='Other group')
        GroupMember.objects.create(group=others, user=self.other)
        my_playlist = Playlist.objects.create(owner=self.user, title='Mine', group=group)
        group_playlist = Playlist.objects.create(owner=self.other, title='Shared with group', group=group)
        Playlist.objects.create(owner=self.other, title='Unrelated public', group=others, is_public=True)

        self.assertEqual(self.client.get('/api/v1/playlists/mine/').status_code, 401)
        self.auth()
        self.assertEqual(self.client.get('/api/v1/groups/').data, [
            {'id': group.pk, 'name': group.name, 'member_count': 2},
        ])
        saved = self.client.get('/api/v1/playlists/mine/').data
        self.assertEqual({item['id'] for item in saved['results']}, {my_playlist.pk, group_playlist.pk})
