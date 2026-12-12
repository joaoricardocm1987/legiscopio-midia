# Carrossel da série Ideias em Debate, Ep. 5
import subprocess, sys, traceback
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
CAR = ROOT / "posts" / "serie-ideias" / "ep05-salario-minimo" / "carrossel.json"
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import carrossel
    carrossel.gerar(CAR)
    (CAR.parent / "carrossel_erro.txt").unlink(missing_ok=True)
except Exception:
    traceback.print_exc()
    (CAR.parent / "carrossel_erro.txt").write_text(traceback.format_exc(), encoding="utf-8")
subprocess.run(["git", "add", str(CAR.parent)], check=False, cwd=ROOT)
Path(__file__).unlink(missing_ok=True)
