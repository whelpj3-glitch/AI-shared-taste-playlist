// 색감·레이아웃 선택지. 색 값은 themes.css, 배치는 layouts.css에 같은 id로 있습니다.
export const THEMES = [
  { id: 'duotone', name: '노을 유리', note: '유리판과 따뜻한 빛', colors: ['#CDD3E6', '#14141C', '#FF8A4A'] },
  { id: 'pastel', name: '파스텔 다이어리', note: '둥글고 다정하게', colors: ['#FFF1F5', '#C8F0DF', '#FFB3CB'] },
  { id: 'pop', name: '네오 팝', note: '굵은 테두리, 쨍한 색', colors: ['#FFE04A', '#FF7DB8', '#7FD6FF'] },
  { id: 'aurora', name: '오로라 유리', note: '비치는 카드', colors: ['#F6C9EC', '#BFDcFF', '#BFF3DC'] },
  { id: 'mono', name: '모노 + 레드', note: '흑백에 빨강 하나', colors: ['#FFFFFF', '#161616', '#FF3B30'] },
  { id: 'earth', name: '어스톤', note: '차분한 명조 제목', colors: ['#EFE8DA', '#5B6B34', '#D9A441'] },
  { id: 'neon', name: '다크 네온', note: '밤에 보기 편하게', colors: ['#0B0B12', '#39FF14', '#FF2BD6'], dark: true },
  { id: 'winter', name: '겨울밤', note: '진초록과 금색', colors: ['#10332A', '#E0BC55', '#D8344A'], dark: true },
]

// thumb: 48×32 미리보기 그림의 [x, y, 너비, 높이, 강조 여부]
export const PAGES = {
  home: { name: '홈', layouts: [
    { id: 'hero', name: '큰 첫 화면', thumb: [[3, 3, 25, 5, 1], [3, 11, 23, 18], [28, 11, 17, 18]] },
    { id: 'bento', name: '벤토', thumb: [[3, 3, 25, 5, 1], [3, 11, 27, 18], [32, 11, 13, 18]] },
    { id: 'focus', name: '가운데 집중', thumb: [[13, 3, 22, 5, 1], [7, 11, 34, 8], [7, 21, 34, 8]] },
  ] },
  auth: { name: '로그인·가입', layouts: [
    { id: 'card', name: '가운데 카드', thumb: [[14, 5, 20, 22, 1]] },
    { id: 'split', name: '좌우 분할', thumb: [[3, 3, 20, 26, 1], [26, 7, 19, 18]] },
    { id: 'plain', name: '넉넉한 여백', thumb: [[5, 5, 22, 5, 1], [5, 14, 16, 3], [5, 20, 16, 3]] },
  ] },
  solo: { name: '노래 추천받기', layouts: [
    { id: 'desk', name: '작업대', thumb: [[3, 3, 25, 16, 1], [31, 3, 14, 16], [3, 22, 42, 7]] },
    { id: 'flow', name: '위에서 아래로', thumb: [[3, 3, 42, 9, 1], [3, 14, 20, 6], [25, 14, 20, 6], [3, 22, 42, 7]] },
    { id: 'rail', name: '옆으로 넘기기', thumb: [[3, 3, 42, 11, 1], [3, 17, 18, 12], [23, 17, 18, 12], [43, 17, 5, 12]] },
  ] },
  group: { name: '그룹 방', layouts: [
    { id: 'two', name: '두 칸', thumb: [[3, 3, 42, 6, 1], [3, 12, 20, 17], [25, 12, 20, 17]] },
    { id: 'side', name: '멤버를 옆에', thumb: [[3, 3, 12, 26, 1], [18, 3, 27, 12], [18, 17, 27, 12]] },
    { id: 'rail', name: '옆으로 넘기기', thumb: [[3, 3, 42, 6, 1], [3, 12, 18, 17], [23, 12, 18, 17], [43, 12, 5, 17]] },
  ] },
  playlists: { name: '공유 플레이리스트', layouts: [
    { id: 'grid', name: '카드', thumb: [[3, 3, 12, 12, 1], [18, 3, 12, 12], [33, 3, 12, 12], [3, 17, 12, 12], [18, 17, 12, 12], [33, 17, 12, 12]] },
    { id: 'list', name: '목록', thumb: [[3, 3, 42, 5, 1], [3, 10, 42, 5], [3, 17, 42, 5], [3, 24, 42, 5]] },
    { id: 'feature', name: '첫 번째 크게', thumb: [[3, 3, 27, 26, 1], [32, 3, 13, 12], [32, 17, 13, 12]] },
  ] },
  playlist: { name: '플레이리스트 상세', layouts: [
    { id: 'split', name: '좌우 분할', thumb: [[3, 3, 15, 26, 1], [21, 3, 24, 5], [21, 10, 24, 5], [21, 17, 24, 5], [21, 24, 24, 5]] },
    { id: 'list', name: '한 줄로', thumb: [[3, 3, 42, 9, 1], [3, 15, 42, 4], [3, 21, 42, 4], [3, 27, 42, 3]] },
    { id: 'grid', name: '앨범 벽', thumb: [[3, 3, 42, 6, 1], [3, 12, 9, 8], [14, 12, 9, 8], [25, 12, 9, 8], [36, 12, 9, 8], [3, 22, 9, 8], [14, 22, 9, 8], [25, 22, 9, 8]] },
  ] },
  me: { name: '마이페이지', layouts: [
    { id: 'side', name: '왼쪽 메뉴', thumb: [[3, 3, 11, 16, 1], [17, 3, 28, 26]] },
    { id: 'tabs', name: '위쪽 탭', thumb: [[3, 3, 12, 4, 1], [17, 3, 12, 4], [31, 3, 12, 4], [3, 10, 42, 19]] },
    { id: 'narrow', name: '가운데 집중', thumb: [[13, 3, 22, 4, 1], [13, 10, 22, 19]] },
  ] },
}

export const STYLES = [
  { id: 'default', name: '기본', layouts: { home: 'hero', auth: 'card', solo: 'desk', group: 'two', playlists: 'grid', playlist: 'split', me: 'side' } },
  { id: 'calm', name: '차분하게', layouts: { home: 'focus', auth: 'plain', solo: 'flow', group: 'side', playlists: 'list', playlist: 'list', me: 'narrow' } },
  { id: 'wide', name: '펼쳐보기', layouts: { home: 'bento', auth: 'split', solo: 'rail', group: 'rail', playlists: 'feature', playlist: 'grid', me: 'tabs' } },
]

export const layoutFor = (style, page) => PAGES[page].layouts.find(layout => layout.id === style.layouts[page])

// 라우트 이름 → 디자인을 함께 쓰는 페이지
export const pageOf = name => ['login', 'signup'].includes(name) ? 'auth' : PAGES[name] ? name : 'home'
