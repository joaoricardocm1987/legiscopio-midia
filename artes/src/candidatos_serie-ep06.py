# Fotos candidatas para a série Ideias em Debate, Ep. 6
import subprocess, sys, traceback
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
PASTA = ROOT / "posts" / "serie-ideias" / "ep06-bolsa-familia" / "candidatos"
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import imagens
    imagens.candidatos([
        "Bolsa Família",
        "Cadastro Único atendimento",
        "carteira de trabalho Brasil",
        "trabalhadores limpeza urbana Brasil",
        "gari Brasil",
        "mutirão trabalhadores obra Agência Brasil",
    ], PASTA, por_consulta=6)
except Exception:
    PASTA.mkdir(parents=True, exist_ok=True)
    (PASTA / "erro.txt").write_text(traceback.format_exc(), encoding="utf-8")
subprocess.run(["git", "add", str(PASTA)], check=False, cwd=ROOT)
Path(__file__).unlink(missing_ok=True)
