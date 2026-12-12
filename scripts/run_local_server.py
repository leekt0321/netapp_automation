"""netapp_automation 로컬 실행기 (PostgreSQL 없이 SQLite로 실행)

run_local.bat / run_local.sh 가 .venv 를 만든 뒤 이 파일을 실행합니다.

1. requirements.txt 가 바뀌었거나 패키지가 없으면 .venv 에 설치
2. SQLite DB 와 업로드 폴더를 _localdata/ 아래에 준비
3. 서버를 띄우고 브라우저를 엽니다

환경변수 PORT 로 포트를 바꿀 수 있습니다 (기본 8000, 사용 중이면 다음 빈 포트).
관리자 계정 기본값: admin / admin1234 (ADMIN_USERNAME, ADMIN_PASSWORD 로 변경 가능)
"""
import hashlib
import importlib
import os
import socket
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIREMENTS = ROOT / "requirements.txt"
MARKER = Path(sys.prefix) / ".netapp_requirements.sha256"
DATA_DIR = ROOT / "_localdata"
REQUIRED_MODULES = ("fastapi", "uvicorn", "sqlalchemy", "pydantic_settings", "multipart", "alembic")


def requirements_hash() -> str:
    return hashlib.sha256(REQUIREMENTS.read_bytes()).hexdigest()


def modules_available() -> bool:
    for name in REQUIRED_MODULES:
        try:
            importlib.import_module(name)
        except Exception:
            return False
    return True


def ensure_requirements() -> None:
    current = requirements_hash()
    installed = MARKER.read_text(encoding="utf-8").strip() if MARKER.exists() else ""
    if installed == current and modules_available():
        print("[확인] 필요한 패키지가 이미 설치되어 있습니다.")
        return
    print("[설치] 필요한 패키지를 설치합니다. 처음 한 번은 몇 분 걸릴 수 있습니다...")
    command = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "-r", str(REQUIREMENTS)]
    if subprocess.call(command) != 0:
        sys.exit("[오류] 패키지 설치에 실패했습니다. 인터넷 연결을 확인한 뒤 다시 실행해 주세요.")
    importlib.invalidate_caches()
    MARKER.write_text(current, encoding="utf-8")
    print("[완료] 패키지 설치가 끝났습니다.")


def find_free_port(preferred: int) -> int:
    for port in range(preferred, preferred + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            if sock.connect_ex(("127.0.0.1", port)) != 0:
                return port
    sys.exit(f"[오류] {preferred}~{preferred + 19} 포트가 모두 사용 중입니다. PORT 환경변수로 다른 포트를 지정해 주세요.")


def prepare_database() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    os.environ["DATABASE_URL"] = "sqlite+pysqlite:///" + (DATA_DIR / "netapp.db").as_posix()
    os.environ["UPLOAD_DIR"] = str(DATA_DIR / "upload")
    os.environ.setdefault("ADMIN_USERNAME", "admin")
    os.environ.setdefault("ADMIN_PASSWORD", "admin1234")
    os.chdir(ROOT)
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))

    from app.db import engine
    from app.models import Base

    # Alembic 마이그레이션에는 PostgreSQL 전용 구문이 있어 SQLite 에서는 테이블을 직접 만듭니다.
    Base.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.exec_driver_sql("CREATE TABLE IF NOT EXISTS alembic_version (version_num VARCHAR(32) NOT NULL)")
        if connection.exec_driver_sql("SELECT version_num FROM alembic_version LIMIT 1").scalar() is None:
            connection.exec_driver_sql("INSERT INTO alembic_version (version_num) VALUES ('local-sqlite')")


def main() -> None:
    if sys.version_info < (3, 10):
        sys.exit("[오류] Python 3.10 이상이 필요합니다.")
    ensure_requirements()
    prepare_database()

    import uvicorn

    port = find_free_port(int(os.environ.get("PORT", "8000")))
    url = f"http://localhost:{port}"
    print()
    print("=" * 60)
    print(f" 서버 주소 : {url}")
    print(f" 관리자    : {os.environ['ADMIN_USERNAME']} / {os.environ['ADMIN_PASSWORD']}")
    print(f" 데이터    : {DATA_DIR}  (지우면 초기화)")
    print(" 종료      : 이 창에서 Ctrl+C")
    print("=" * 60)
    print()
    if os.environ.get("NO_BROWSER") != "1":
        threading.Timer(2.0, lambda: webbrowser.open(url)).start()
    uvicorn.run("app.main:app", host="127.0.0.1", port=port)


if __name__ == "__main__":
    main()
