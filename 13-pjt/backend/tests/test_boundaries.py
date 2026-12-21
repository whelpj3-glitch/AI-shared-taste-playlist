from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase
from apps.music.models import Artist, Track, Tag
from apps.groups.models import Group, GroupMember, SeedTrack
from apps.groups.selectors import recommendation_context
from apps.community.models import Playlist
from apps.community.services import save_recommendation

@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class BoundaryTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='alice', password='Secret-987!')
        self.other = get_user_model().objects.create_user(username='bob', password='Secret-876!')
        self.token = Token.objects.create(user=self.user)
        artist = Artist.objects.create(name='Demo Artist')
        self.tracks = [Track.objects.create(title=f'Demo {i}', artist=artist) for i in range(6)]
        self.tag = Tag.objects.create(name='차분')
    def auth(self): self.client.credentials(HTTP_AUTHORIZATION='Token '+self.token.key)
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
        self.assertEqual(self.client.get('/api/v1/tags/').data[0]['name'],'차분')
    def test_private_endpoints_require_auth(self):
        for path,body in [('/api/v1/groups/',{'name':'Room'}),('/api/v1/groups/members/',{'invite_code':'code'}),('/api/v1/groups/1/recommendations/',{'mood_text':'calm'}),('/api/v1/playlists/1/comments/',{'content':'hello'}),('/api/v1/playlists/1/likes/',{})]:
            self.assertEqual(self.client.post(path,body,format='json').status_code,401)
    def test_group_nonmember_cannot_seed_or_recommend(self):
        group=Group.objects.create(name='Private',owner=self.other)
        GroupMember.objects.create(group=group,user=self.other)
        self.auth()
        self.assertEqual(self.client.put(f'/api/v1/groups/{group.pk}/seeds/',{'track_ids':[t.pk for t in self.tracks[:3]]},format='json').status_code,403)
        self.assertEqual(self.client.post(f'/api/v1/groups/{group.pk}/recommendations/',{'mood_text':'calm'},format='json').status_code,403)
    def test_readiness_and_validation_before_stub(self):
        group=self.group();self.auth()
        context=recommendation_context(group.pk,self.user)
        self.assertEqual(len(context['members']),2)
        endpoint=f'/api/v1/groups/{group.pk}/recommendations/'
        self.assertEqual(self.client.post(endpoint,{},format='json').status_code,400)
        self.assertEqual(self.client.post(endpoint,{'tags':['unknown']},format='json').status_code,400)
        response=self.client.post(endpoint,{'tags':['차분']},format='json')
        self.assertEqual(response.status_code,501)
        self.assertEqual(response.data['feature'],'F07')
        SeedTrack.objects.all().delete()
        self.assertEqual(self.client.post(endpoint,{'mood_text':'calm'},format='json').status_code,400)
    def test_private_playlist_and_ownership(self):
        playlist=Playlist.objects.create(owner=self.other,title='Private')
        path=f'/api/v1/playlists/{playlist.pk}/'
        self.assertEqual(self.client.get(path).status_code,404)
        self.auth();self.assertEqual(self.client.get(path).status_code,404)
        playlist.is_public=True;playlist.save()
        self.assertEqual(self.client.get(path).status_code,501)
        self.assertEqual(self.client.patch(path,{'title':'attack'},format='json').status_code,403)
    def test_cross_app_save_keeps_order_and_contributors(self):
        group=self.group()
        playlist=save_recommendation(owner=self.user,group_id=group.pk,title='Result',mood_text='night',tag_ids=[self.tag.pk],entries=[{'track_id':t.pk,'reason':'demo','contributors':[self.user.pk]} for t in reversed(self.tracks)])
        self.assertFalse(playlist.is_public)
        self.assertEqual(list(playlist.entries.values_list('track_id',flat=True)),[t.pk for t in reversed(self.tracks)])
        self.assertEqual(playlist.entries.first().contributors,[self.user.pk])
    def test_seed_input_rejects_duplicates_and_wrong_count(self):
        group=self.group();self.auth();path=f'/api/v1/groups/{group.pk}/seeds/'
        self.assertEqual(self.client.put(path,{'track_ids':[self.tracks[0].pk]*3},format='json').status_code,400)
        self.assertEqual(self.client.put(path,{'track_ids':[self.tracks[0].pk]},format='json').status_code,400)
