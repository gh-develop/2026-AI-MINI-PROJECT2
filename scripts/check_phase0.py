"""초기 명령 호환용. 현재 프로젝트 검증기로 위임한다."""
import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).with_name("check_project.py")), run_name="__main__")
