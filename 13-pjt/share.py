"""발표용 임시 공개 주소를 엽니다. 이 창을 닫거나 Ctrl+C를 누르면 주소도 닫힙니다.

    .\\.venv\\Scripts\\python.exe share.py           공개 주소 열기
    .\\.venv\\Scripts\\python.exe share.py --local   이 컴퓨터에서만 시험하기

사용하는 DB는 시작할 때 만든 복사본(backend/share.sqlite3)이라 원본은 바뀌지 않습니다.
다시 시작하면 새로 복사하므로, 공개 중에 생긴 회원과 플레이리스트는 사라집니다.
"""
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND, FRONTEND = ROOT / 'backend', ROOT / 'frontend'
SITE = 'http://127.0.0.1:4180'
VITE = ['node', 'node_modules/vite/bin/vite.js']
CONFIG = ['--config', 'vite.share.config.js']


def copy_db():
    source = BACKEND / 'final.sqlite3'
    if not source.exists():
        source = BACKEND / 'db.sqlite3'
    if not source.exists():
        sys.exit('복사할 DB가 없습니다. README의 실행 방법대로 DB를 먼저 만드세요.')
    before = sqlite3.connect(f'{source.as_uri()}?mode=ro', uri=True)
    after = sqlite3.connect(BACKEND / 'share.sqlite3')
    before.backup(after)
    before.close()
    after.close()


def wait_until_ready(url):
    for _ in range(60):
        try:
            with urllib.request.urlopen(url, timeout=2):
                return
        except OSError:
            time.sleep(0.5)
    sys.exit('사이트가 켜지지 않았습니다. 위 오류를 확인하세요.')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    local = '--local' in sys.argv
    tunnel = shutil.which('cloudflared') or shutil.which('cloudflared', path=str(Path(sys.executable).parent))
    if not local and not tunnel:
        sys.exit('cloudflared가 없습니다. .venv/Scripts 폴더에 cloudflared.exe를 넣으세요.')
    env = {**os.environ, 'DJANGO_SETTINGS_MODULE': 'config.settings_share', 'PYTHONUTF8': '1'}
    manage = [sys.executable, 'manage.py']
    print('1/3 DB를 복사하고 화면을 만드는 중…', flush=True)
    copy_db()
    subprocess.run([*manage, 'migrate', '-v0'], cwd=BACKEND, env=env, check=True)
    subprocess.run([*VITE, 'build', *CONFIG, '--logLevel', 'error'], cwd=FRONTEND, check=True)
    running = []
    try:
        print('2/3 사이트를 켜는 중…', flush=True)
        running.append(subprocess.Popen([*manage, 'runserver', '127.0.0.1:8100', '--noreload'], cwd=BACKEND, env=env,
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        wait_until_ready('http://127.0.0.1:8100/api/v1/health/')
        running.append(subprocess.Popen([*VITE, 'preview', *CONFIG], cwd=FRONTEND, stdout=subprocess.DEVNULL))
        wait_until_ready(SITE)
        if any(process.poll() is not None for process in running):
            sys.exit('이미 다른 창에서 실행 중입니다. 그 창을 먼저 닫으세요.')
        if local:
            print(f'3/3 준비됐습니다: {SITE}', flush=True)
        else:
            print('3/3 공개 주소를 받는 중…', flush=True)
            process = subprocess.Popen([tunnel, 'tunnel', '--no-autoupdate', '--url', SITE], stdout=subprocess.DEVNULL,
                                       stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace')
            running.append(process)
            address = ''
            for line in process.stderr:  # 끝까지 읽어야 cloudflared가 멈추지 않음
                found = re.search(r'https://(?!api\.)[a-z0-9-]+\.trycloudflare\.com', line)
                if found and not address:
                    address = found[0]
                    print(f'\n공개 주소: {address}\n구글 로그인을 쓰려면 이 주소를 구글 클라우드의 '
                          '"승인된 JavaScript 원본"에 추가하세요.\n닫으려면 Ctrl+C를 누르세요.', flush=True)
                elif ' ERR ' in line:
                    print(line.strip(), flush=True)
            print('공개 주소 연결이 끝났습니다.')
        while local:
            time.sleep(1)
    except KeyboardInterrupt:
        print('닫았습니다.')
    finally:
        for process in running:
            process.terminate()


if __name__ == '__main__':
    main()
