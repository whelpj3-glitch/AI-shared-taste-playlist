"""정진혁 소유. 아래 각 단계를 교체해도 groups/community 화면 파일은 수정하지 않습니다."""
from apps.community.services import save_recommendation

def generate_playlist(context, mood):
    # TODO(F06): AI 문장 -> 허용 태그 + energy/tempo. 실패하면 선택 태그 사용.
    # TODO(F07): ORM 후보 <=300 -> 멤버별 코사인 유사도/공동 등장/좋아요.
    # TODO(F07): 평균 - 0.5*표준편차, 가중치 .4/.4/.1/.1, 멤버별 최소 3곡, 최종 20곡.
    # TODO(F08): 20곡 이유를 AI에 한 번 요청; track_id/길이 검증; 실패 시 fallback=True.
    # TODO: AI 로그 캐시 hash에 모델/프롬프트 버전, 태그 목록을 포함. timeout/재시도 1회.
    # TODO: save_recommendation(...)으로 저장 후 contracts/examples.json 형태 응답.
    raise NotImplementedError('F06-F08: 정진혁 구현 영역')
