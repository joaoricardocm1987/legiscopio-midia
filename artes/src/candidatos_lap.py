# Folha de fotos candidatas para o post sobre a Lei de Alienação Parental
import subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
PASTA = ROOT / "posts" / "avulsos" / "2026-12-lei-alienacao-parental"
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import imagens
    imagens.candidatos([
        "Congresso Nacional Brasília",
        "gavel justice",
        "family silhouette",
        "children toys playroom",
        "Palácio da Justiça Brasília",
        "parents holding hands child silhouette",
    ], PASTA, por_consulta=6)
finally:
    subprocess.run(["git", "add", str(PASTA)], check=False, cwd=ROOT)
    Path(__file__).unlink(missing_ok=True)
