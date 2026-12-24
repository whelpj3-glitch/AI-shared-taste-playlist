"""양우진 소유. 추천 담당자는 이 함수로 저장하며 community/models.py를 수정하지 않습니다."""
from django.db import transaction
from .models import Playlist, PlaylistTrack

@transaction.atomic
def save_recommendation(*, owner, group_id, title, mood_text, tag_ids, entries):
    # 호출자는 그룹 멤버십, DB 내 track/tag ID, 최대 20곡을 검증한 뒤 전달합니다.
    playlist = Playlist.objects.create(owner=owner, group_id=group_id, title=title, mood_text=mood_text)
    playlist.mood_tags.set(tag_ids)
    PlaylistTrack.objects.bulk_create([
        PlaylistTrack(playlist=playlist, track_id=e['track_id'], order=i+1,
                      reason=e.get('reason', ''), contributors=e.get('contributors', []))
        for i, e in enumerate(entries)
    ])
    return playlist
