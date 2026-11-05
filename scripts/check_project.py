"""독립 검사 결과를 모두 보여주고 하나라도 실패하면 실패로 종료한다."""
import subprocess
import sys

checks = [
    ([sys.executable, "-m", "pytest"], "."),
    ([sys.executable, "-m", "ruff", "check", "backend/app", "backend/tests", "evaluation",
      "scripts/check_project.py", "scripts/run_evaluation.py", "scripts/smoke_api.py", "demo/record.py", "demo/render.py", "demo/compare.py", "scripts/check_notebook.py"], "."),
    ([sys.executable, "-m", "mypy"], "backend"),
]
failed = False
for command, directory in checks:
    print("CHECK:", " ".join(command), flush=True)
    result = subprocess.run(command, cwd=directory, check=False)
    failed |= result.returncode != 0
raise SystemExit(1 if failed else 0)
