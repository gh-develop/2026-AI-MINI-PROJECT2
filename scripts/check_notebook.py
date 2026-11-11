"""노트북의 복사본을 실제 커널에서 검증한다. 사용자 출력/원본을 변경하지 않는다."""
import argparse
import os
import sys
from pathlib import Path

import nbformat
from jupyter_client import KernelManager
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--source", type=Path, default=ROOT / "notebooks/local_demo.ipynb")
parser.add_argument("--live", action="store_true", help="프로젝트 .env로 실제 API까지 검증")
args = parser.parse_args()
source = args.source.resolve()
notebook = nbformat.read(source, as_version=4)
nbformat.validate(notebook)
for cell in notebook.cells:
    if cell.cell_type != "code":
        continue
    cell.outputs = []
    cell.execution_count = None
manager = KernelManager(kernel_name="python3")
manager.kernel_spec.argv = [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"]
target = ROOT / "evaluation/results/local-demo.executed.ipynb"
try:
    NotebookClient(notebook, km=manager, timeout=7200 if args.live else 180,
                   resources={"metadata": {"path": str(ROOT)}}).execute(
                       env={**os.environ, "PATCHLENS_NOTEBOOK_OFFLINE": "0" if args.live else "1"})
finally:
    if manager.has_kernel:
        manager.shutdown_kernel(now=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    nbformat.write(notebook, target)
print("NOTEBOOK_RUN_PASSED: " + ("실제 API 검증" if args.live else "오프라인 검증, 실제 모델 평가 생략")
      + ". 원본 파일 보존")
