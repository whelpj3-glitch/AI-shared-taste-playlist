"""외부 API 공통 JSON GET. 표준 라이브러리만 사용해 추가 설치가 필요 없습니다."""
import json
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class IntegrationError(Exception):
    """키 누락·네트워크·응답 오류. 메시지에 키나 요청 주소를 넣지 않습니다."""


def get_json(url, params, *, name, timeout=10, authorization=None):
    request = Request(f'{url}?{urlencode(params)}', headers={'Accept': 'application/json', 'User-Agent': 'python-client'})
    if authorization:
        request.add_unredirected_header('Authorization', authorization)
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except HTTPError as error:
        hint = ' (호출 제한일 수 있으니 잠시 후 다시 실행)' if error.code in (403, 429) else ''
        raise IntegrationError(f'{name} 응답 오류 {error.code}{hint}') from None
    except (OSError, ValueError) as error:
        raise IntegrationError(f'{name} 연결 또는 응답 해석 실패: {type(error).__name__}') from None
