# Teste: vídeo longo do Acre narrado pela Lupa (série posse 2027). Roda uma vez e se apaga.
# 1) acrescenta o visual "imagem" ao scripts/video_longo.py (artes/patches/video_longo_imagem.py)
# 2) gera a capa nova (capa_video.png e thumb.jpg) com scripts/capa_posse.py
# 3) gera o vídeo a partir de posts/serie-posse-2027/teste-ac/lupa/video.json
import subprocess, sys, traceback
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
PASTA = ROOT / "posts" / "serie-posse-2027" / "teste-ac"
sys.path.insert(0, str(ROOT / "scripts"))
try:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "numpy", "edge-tts", "playwright"], check=True)
    subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"], check=False)
    subprocess.run([sys.executable, str(ROOT / "artes" / "patches" / "video_longo_imagem.py"),
                    str(ROOT / "scripts" / "video_longo.py")], check=True)
    import capa_posse
    capa_posse.gerar(PASTA)
    import video_longo
    video_longo.gerar(PASTA / "lupa" / "video.json")
    (PASTA / "lupa" / "erro.txt").unlink(missing_ok=True)
except Exception:
    traceback.print_exc()
    (PASTA / "lupa").mkdir(parents=True, exist_ok=True)
    (PASTA / "lupa" / "erro.txt").write_text(traceback.format_exc(), encoding="utf-8")
finally:
    Path(__file__).unlink(missing_ok=True)
    subprocess.run(["git", "add", "-A", str(PASTA), str(ROOT / "scripts"), str(Path(__file__))], check=False, cwd=ROOT)
