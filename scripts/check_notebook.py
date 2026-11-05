"""기본 노트북을 실제 커널에서 실행한다. 유료 시연 플래그는 기본 False다."""
from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / "notebooks/local_demo.ipynb"
notebook = nbformat.read(source, as_version=4)
nbformat.validate(notebook)
if any(cell.get("outputs") or cell.get("execution_count") is not None
       for cell in notebook.cells if cell.cell_type == "code"):
    raise RuntimeError("COMMITTED_NOTEBOOK_OUTPUTS")
NotebookClient(notebook, timeout=180, kernel_name="python3",
               resources={"metadata": {"path": str(ROOT)}}).execute()
target = ROOT / "evaluation/results/local-demo.executed.ipynb"
target.parent.mkdir(parents=True, exist_ok=True)
nbformat.write(notebook, target)
print("NOTEBOOK_DEFAULT_RUN_PASSED: 단일 에이전트 준비 확인 + 모의 정책 20개, 유료 API 0회")
