# Avulso 2026-12-21: novidades do app (aba e-Cidadania e emendas coletivas).
# Carrossel: posts/avulsos/2026-12-21-app-ecidadania/carrossel.json -> carrossel_N.png
# Short: videos/app-ecidadania/short.json (capturas em telas/, narração da Lupa) -> short.mp4
import subprocess
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
CAR = ROOT / "posts" / "avulsos" / "2026-12-21-app-ecidadania" / "carrossel.json"
VID = ROOT / "videos" / "app-ecidadania"
# telas: réplicas HTML das capturas (scripts/app_telas_ecidadania.py) + a tela inicial do tutorial
import shutil  # noqa: E402
import app_telas_ecidadania  # noqa: E402
app_telas_ecidadania.gerar(VID / "telas")
shutil.copy(ROOT / "videos" / "tutorial-app-v3" / "telas" / "feed.png", VID / "telas" / "feed.png")
for n in ("ecidadania.png", "emendas_bancadas.png"):
    shutil.copy(VID / "telas" / n, CAR.parent / n)
try:
    import carrossel  # noqa: E402
    carrossel.gerar(CAR)
except Exception:
    (CAR.parent / "carrossel_erro.txt").write_text(traceback.format_exc(), encoding="utf-8")
try:
    import tutorial_app  # noqa: E402
    tutorial_app.gerar(VID, so_short=True)
except Exception:
    (VID / "erro.txt").write_text(traceback.format_exc(), encoding="utf-8")
subprocess.run(["git", "add", str(CAR.parent), str(VID)], check=False, cwd=ROOT)
