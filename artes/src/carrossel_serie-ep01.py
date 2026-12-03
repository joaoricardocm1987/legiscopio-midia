# Carrossel da série Ideias em Debate, Ep. 1 (fila do SUS por gravidade)
import subprocess
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CAR = ROOT / "posts" / "serie-ideias" / "ep01-fila-sus" / "carrossel.json"
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import carrossel  # noqa: E402
    carrossel.gerar(CAR)
    (CAR.parent / "carrossel_erro.txt").unlink(missing_ok=True)
except Exception:
    traceback.print_exc()
    (CAR.parent / "carrossel_erro.txt").write_text(traceback.format_exc(), encoding="utf-8")
subprocess.run(["git", "add", str(CAR.parent)], check=False, cwd=ROOT)
Path(__file__).unlink(missing_ok=True)
