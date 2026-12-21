# 정진혁 소유: F03/F09 및 데이터

Track·Artist·Tag와 fixture는 이 앱에서만 변경합니다. 현재 demo.json은 가상20곡이며 실제 데이터 수집을 대신하지 않습니다.
TODO: 데이터셋 라이선스·매칭건수 확인 → pandas 정제 → 실제500곡 이상(목표2000) fixture → 커버/preview URL 보강.
외부 API 어댑터는 이 폴더의 integrations/에 추가하고 키는 backend/.env에서만 읽으세요.
다른 앱은 'music.Track' 문자열 FK 및 공개 TrackSerializer 계약을 사용합니다.
