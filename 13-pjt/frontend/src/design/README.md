# 디자인

부드러운 바탕 위에 유리판과 입체 부품이 떠 있고, 따뜻한 빛과 긴 그림자가 지는 화면입니다.

- `themes.css`: 색감 8가지의 색·모서리·글꼴 변수. 입체감은 `--glow`(새어 나오는 빛), `--shade`(그림자 색), `--hi`(윗면 반사광), `--key`(튀어나온 부품 색)에서 만들고, 부품에는 `--shadow`(떠 있는 판), `--raise`(튀어나온 단추), `--sink`(파인 홈)를 씁니다.
- `../shared/style.css`: 버튼·카드·입력칸·조절 막대(`.glow-range`)·재생 막대 같은 공통 부품.
- `layouts.css`: 페이지별 배치. `[data-page][data-layout]`로 구분합니다.
- `options.js`: 색감과 기본·차분하게·펼쳐보기 스타일의 이름. id는 계정에 저장되므로 바꾸지 않습니다.
- `store.js`: 고른 색과 스타일을 모든 페이지에 적용합니다. 로그인하면 `/accounts/me/`에, 아니면 브라우저의 `mood-design`에 저장합니다. 계정 저장에 실패해도 화면의 선택은 유지하고 오류를 표시합니다.
- `Art.vue`, `Mascot.vue`: 3D 그림. `tilt.js`의 `v-tilt`는 마우스를 따라 판을 기울입니다.

색을 직접 쓰지 말고 변수를 쓰면 모든 색감에 자동으로 맞습니다.
움직임을 줄인 기기에서는 이모지가 멈춘 그림으로 바뀌고 나머지 움직임도 꺼집니다.
글꼴은 인터넷(jsDelivr, Google Fonts)에서 받으며, 연결이 없으면 PC 기본 글꼴로 보입니다.

## 3D 그림 다시 만들기

`art/*.webp`는 Blender로 직접 만든 그림입니다. 모양·재질·조명은 `art/scene.py`에 있습니다.
`pip install bpy pillow`(Python 3.11) 뒤에 출력 폴더를 **절대 경로로** 줘서 실행합니다.

    python scene.py C:/렌더폴더                 # 아이콘과 표정 전부
    python scene.py C:/렌더폴더 loop 0 1 32     # 고개를 흔드는 32장
    python post.py C:/렌더폴더 C:/결과폴더      # 빛 번짐 합성, 자르기, webp 저장
