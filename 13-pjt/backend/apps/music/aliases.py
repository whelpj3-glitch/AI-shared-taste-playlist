"""한글 검색어 → 데이터에 저장된 이름 (F03). 정진혁 소유.

Kaggle 데이터는 K-pop도 이름이 거의 영어라서 '아이유'로 찾을 수 있게 연결합니다.
- 실제 데이터에 있는 이름만 적습니다. 검색할 때 띄어쓰기는 무시하고, 두 글자부터 앞부분만 적어도 찾습니다.
"""

ARTISTS = {
    # K-pop
    '아이들': '(G)I-DLE', '여자아이들': '(G)I-DLE', '에일리': 'AILEE', '에이티즈': 'ATEEZ', '알렉사': 'AleXa', '비아이': 'B.I',
    '백현': 'BAEKHYUN', '비비': 'BIBI', '빅뱅': 'BIGBANG', '블랙핑크': 'BLACKPINK', '블핑': 'BLACKPINK', '볼빨간사춘기': 'BOL4',
    '볼빨간': 'BOL4', '방탄소년단': 'BTS', '방탄': 'BTS', '비티에스': 'BTS', '브레이브걸스': 'Brave Girls', '찬열': 'CHANYEOL',
    '첸': 'CHEN', '씨엘': 'CL', '크러쉬': 'Crush', '디오': 'D.O.', '도경수': 'D.O.', '다비치': 'DAVICHI', '드림캐쳐': 'Dreamcatcher',
    '엔하이픈': 'ENHYPEN', '에버글로우': 'EVERGLOW', '이엑스아이디': 'EXID', '엑소': 'EXO', '지드래곤': 'G-DRAGON', '권지용': 'G-DRAGON',
    '여자친구': 'GFRIEND', '가호': 'Gaho', '소녀시대': "Girls' Generation", '거미': 'Gummy', '헤이즈': 'HEIZE', '헨리': 'Henry',
    '화사': 'Hwa Sa', '현아': 'HyunA', '있지': 'ITZY', '아이유': 'IU', '아이브': 'IVE', '아이즈원': 'IZ*ONE', '제니': 'JENNIE',
    '전소미': 'JEON SOMI', '소미': 'JEON SOMI', '진': 'JIN', '박재범': 'Jay Park', '제시': 'Jessi', '케이윌': 'K.Will', '카이': 'KAI',
    '김세정': 'KIMSEJEONG', '세정': 'KIMSEJEONG', '케플러': 'Kep1er', '르세라핌': 'LE SSERAFIM', '리사': 'LISA', '이달의소녀': 'LOONA',
    '이하이': 'LeeHi', '로꼬': 'Loco', '마마무': 'MAMAMOO', '송민호': 'MINO', '민호': 'MINO', '모모랜드': 'MOMOLAND',
    '멜로망스': 'MeloMance', '몬스타엑스': 'Monsta X', '엔시티': 'NCT', '엔시티127': 'NCT 127', '엔시티드림': 'NCT DREAM',
    '엔시티유': 'NCT U', '엔믹스': 'NMIXX', '오마이걸': 'OH MY GIRL', '원어스': 'ONEUS', '펜타곤': 'PENTAGON', '싸이': 'PSY',
    '펀치': 'Punch', '로제': 'ROSÉ', '레드벨벳': 'Red Velvet', '시크릿넘버': 'SECRET NUMBER', '슬기': 'SEULGI', '세븐틴': 'SEVENTEEN',
    '숀': 'SHAUN', '소유': 'SOYOU', '스테이씨': 'STAYC', '슈가': 'SUGA', '선미': 'SUNMI', '수란': 'SURAN', '샘김': 'Sam Kim',
    '서리': 'Seori', '스텔라장': 'Stella Jang', '스트레이키즈': 'Stray Kids', '스키즈': 'Stray Kids', '수지': 'Suzy', '태일': 'TAEIL',
    '태연': 'TAEYEON', '태용': 'TAEYONG', '투모로우바이투게더': 'TOMORROW X TOGETHER', '투바투': 'TOMORROW X TOGETHER',
    '트와이스': 'TWICE', '더로즈': 'The Rose', '위너': 'WINNER', '위클리': 'Weeekly', '원슈타인': 'Wonstein', '시우민': 'XIUMIN',
    '윤미래': 'Yoon Mirae', '윤하': 'Younha', '지코': 'ZICO', '에스파': 'aespa', '아이콘': 'iKON', '제이홉': 'j-hope',
    '이루마': 'Yiruma', '에디킴': 'Eddy Kim', '이소라': 'Lee So Ra',
    # 해외
    '빌리아일리시': 'Billie Eilish', '아리아나그란데': 'Ariana Grande', '테일러스위프트': 'Taylor Swift', '에드시런': 'Ed Sheeran',
    '브루노마스': 'Bruno Mars', '저스틴비버': 'Justin Bieber', '찰리푸스': 'Charlie Puth', '샘스미스': 'Sam Smith', '아델': 'Adele',
    '두아리파': 'Dua Lipa', '위켄드': 'The Weeknd', '더위켄드': 'The Weeknd', '도자캣': 'Doja Cat', '에미넴': 'Eminem',
    '비틀즈': 'The Beatles', '퀸': 'Queen', '콜드플레이': 'Coldplay', '마룬파이브': 'Maroon 5', '마룬5': 'Maroon 5',
    '이매진드래곤스': 'Imagine Dragons', '원리퍼블릭': 'OneRepublic', '원디렉션': 'One Direction', '린킨파크': 'Linkin Park',
    '라디오헤드': 'Radiohead', '너바나': 'Nirvana', '그린데이': 'Green Day', '악틱몽키즈': 'Arctic Monkeys', '아바': 'ABBA',
    '체인스모커스': 'The Chainsmokers', '숀멘데스': 'Shawn Mendes', '카밀라카베요': 'Camila Cabello', '셀레나고메즈': 'Selena Gomez',
    '올리비아로드리고': 'Olivia Rodrigo', '앤마리': 'Anne-Marie', '트로이시반': 'Troye Sivan', '존메이어': 'John Mayer',
    '프랭크오션': 'Frank Ocean', '켄드릭라마': 'Kendrick Lamar', '트래비스스캇': 'Travis Scott', '드레이크': 'Drake',
    '앨런워커': 'Alan Walker', '캘빈해리스': 'Calvin Harris', '아비치': 'Avicii', '마이클부블레': 'Michael Bublé',
    '엘튼존': 'Elton John', '시아': 'Sia', '라우브': 'Lauv', '할시': 'Halsey',
}

# 한글 제목이 널리 쓰이는 곡: 한글 → (데이터의 제목 앞부분, 가수)
TITLES = {
    '봄날': ('Spring Day', 'BTS'), '작은것들을위한시': ('Boy With Luv', 'BTS'), '피땀눈물': ('Blood Sweat & Tears', 'BTS'),
    '불타오르네': ('Burning Up (Fire)', 'BTS'), '상남자': ('Boy in Luv', 'BTS'), '쩔어': ('Dope', 'BTS'),
    '전하지못한진심': ('The Truth Untold', 'BTS'), '소우주': ('Mikrokosmos', 'BTS'), '고민보다고': ('Go Go', 'BTS'),
    '다이너마이트': ('Dynamite', 'BTS'), '버터': ('Butter', 'BTS'),
    '라일락': ('LILAC', 'IU'), '에잇': ('eight', 'IU'), '블루밍': ('Blueming', 'IU'), '삐삐': ('BBIBBI', 'IU'), '셀러브리티': ('Celebrity', 'IU'),
    '휘파람': ('WHISTLE', 'BLACKPINK'), '붐바야': ('BOOMBAYAH', 'BLACKPINK'), '뚜두뚜두': ('DDU-DU DDU-DU', 'BLACKPINK'),
    '불장난': ('PLAYING WITH FIRE', 'BLACKPINK'), '마지막처럼': ("As If It's Your Last", 'BLACKPINK'),
    '뱅뱅뱅': ('BANG BANG BANG', 'BIGBANG'), '사랑을했다': ('LOVE SCENARIO', 'iKON'), '아무노래': ('Any song', 'ZICO'),
    '썸탈거야': ('Some', 'BOL4'), '썸탈꺼야': ('Some', 'BOL4'), '나의사춘기에게': ('To My Youth', 'BOL4'),
    '울고싶지않아': ("Don't Wanna Cry", 'SEVENTEEN'), '아주나이스': ('VERY NICE', 'SEVENTEEN'), '달라달라': ('DALLA DALLA', 'ITZY'),
    '신메뉴': ('God’s Menu', 'Stray Kids'), '소리꾼': ('Thunderous', 'Stray Kids'), '눈누난나': ('NUNU NANA', 'Jessi'),
    '넥스트레벨': ('Next Level', 'aespa'), '러브다이브': ('LOVE DIVE', 'IVE'), '일레븐': ('ELEVEN', 'IVE'), '애프터라이크': ('After LIKE', 'IVE'),
    '톰보이': ('TOMBOY', '(G)I-DLE'), '몸매': ('MOMMAE', 'Jay Park'), '강남스타일': ('Gangnam Style', 'PSY'),
}


def lookup(query):
    """(가수 이름 집합, (제목 앞부분, 가수) 집합). 한 글자는 완전히 같을 때만."""
    key = ''.join(query.split()).casefold()
    if not key:
        return set(), set()

    def matches(alias):
        return alias == key or (len(key) >= 2 and alias.startswith(key))
    return {name for alias, name in ARTISTS.items() if matches(alias)}, {song for alias, song in TITLES.items() if matches(alias)}
