# Busca imagens livres (Wikimedia Commons) para o Ep. 1 da série Ideias em Debate (fila do SUS)
import sys
import traceback
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "posts" / "serie-ideias" / "ep01-fila-sus"
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import imagens
    imagens.candidatos([
        "Unidade de Pronto Atendimento Brasil",
        "hospital Agência Brasil pacientes",
        "sala de espera hospital Brasil",
        "Sistema Único de Saúde atendimento",
        "pronto-socorro fila pacientes",
        "telemedicina consulta médico computador",
        "triagem enfermagem classificação de risco",
    ], P)
    (P / "erro.txt").unlink(missing_ok=True)
except Exception:
    P.mkdir(parents=True, exist_ok=True)
    (P / "erro.txt").write_text(traceback.format_exc(), encoding="utf-8")
subprocess.run(["git", "add", str(P)], check=False, cwd=ROOT)
Path(__file__).unlink(missing_ok=True)
