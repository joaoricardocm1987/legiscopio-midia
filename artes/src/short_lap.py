# Short avulso: Lei da Alienação Parental
import subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
SHORT = ROOT / "posts" / "avulsos" / "2026-12-lei-alienacao-parental" / "short.json"
sys.path.insert(0, str(ROOT / "scripts"))
try:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "numpy", "edge-tts"], check=True)
    import short_video
    short_video.gerar(SHORT)
finally:
    subprocess.run(["git", "add", str(SHORT.parent)], check=False, cwd=ROOT)
    Path(__file__).unlink(missing_ok=True)
