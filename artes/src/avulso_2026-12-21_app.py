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
for n in ("ecidadania_topo.png", "emendas_topo.png"):
    shutil.move(str(VID / "telas" / n), str(CAR.parent / n))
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
# entrega no dia 21/12: a rotina diária encontra o post pronto e não troca o tema
import json  # noqa: E402
DIA_P = ROOT / "posts" / "2026-12-21"
DIA_V = ROOT / "videos" / "2026-12-21"
DIA_P.mkdir(parents=True, exist_ok=True)
DIA_V.mkdir(parents=True, exist_ok=True)
for f in sorted(CAR.parent.glob("carrossel_*.png")):
    shutil.copy(f, DIA_P / f.name)
shutil.copy(CAR, DIA_P / "carrossel.json")
if (VID / "short.mp4").exists():
    shutil.copy(VID / "short.mp4", DIA_V / "short.mp4")
    sh = json.loads((VID / "short.json").read_text(encoding="utf-8"))
    sh["youtube"] = {
        "titulo": "Novidade no app: as consultas públicas do Senado #Shorts",
        "descricao": ("Sabia que dá pra votar SIM ou NÃO em projetos que estão no Senado?\n"
                      "A nova aba e-Cidadania do Legiscópio mostra as matérias em tramitação e leva você à consulta "
                      "pública no site oficial do Senado. O app não registra votos.\n"
                      "Comenta aqui embaixo: você já votou numa consulta pública?\n\n"
                      "Fonte: Senado Federal (e-Cidadania) — https://www12.senado.leg.br/ecidadania\n"
                      "Baixe o app do Legiscópio (Android e iOS): www.legiscopio.com.br/baixar\n"
                      "Apoie o Legiscópio: https://apoia.se/legiscopio\n#Legiscópio #Política #Brasil #SenadoFederal"),
        "tags": ["shorts", "e-Cidadania", "consulta pública Senado", "Legiscópio", "app Legiscópio"]}
    (DIA_V / "short.json").write_text(json.dumps(sh, ensure_ascii=False, indent=1), encoding="utf-8")
subprocess.run(["git", "add", str(CAR.parent), str(VID), str(DIA_P), str(DIA_V)], check=False, cwd=ROOT)
# rodada 2 (reenvio)
