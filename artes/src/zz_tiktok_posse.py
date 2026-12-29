"""Série "Quem toma posse em 2027": vídeo do TikTok com os cards do carrossel.

Para cada dia em posts/serie-posse-2027/dias/<pasta>/ gera tiktok.mp4 (1080x1920):
abertura (short_01.png), cada card de parlamentar do carrossel (dep*_NN.png e sen_NN.png,
sem a capa e sem o slide final) por 5 s, e o encerramento (último short_NN.png).
Só refaz o vídeo quando os PNGs de origem mudam (hash em .tiktok_hash).
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DIAS = RAIZ / "posts" / "serie-posse-2027" / "dias"
SEG_CARD = 5.0
SEG_ABERTURA = 3.0
SEG_FIM = 3.5

CSS = """
*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1920px;font-family:Poppins,sans-serif;overflow:hidden;
 background:radial-gradient(circle at 80% 70%,#1f8a4c 0%,#16703d 45%,#0f5a30 100%);color:#fff;position:relative}
.topo{position:absolute;left:0;right:0;top:0;height:14px;
 background:linear-gradient(90deg,#6c4bb5 0 33.3%,#2f6fcf 33.3% 66.6%,#e07b2c 66.6% 100%)}
.cab{position:absolute;left:56px;right:56px;top:56px}
.selo{display:inline-block;background:#f6d743;color:#0f3d22;font-weight:800;font-size:32px;padding:8px 28px;border-radius:40px}
.tit{font-weight:900;font-size:52px;line-height:1.12;margin-top:18px}
.card{position:absolute;left:0;top:300px;width:1080px;height:1350px}
.card img{width:1080px;height:1350px;display:block}
.cont{position:absolute;right:44px;top:328px;width:150px;height:62px;background:#f3f5f0}
.rod{position:absolute;left:56px;right:56px;top:1710px;text-align:center;font-weight:800;font-size:38px;line-height:1.35}
.rod small{display:block;font-weight:600;font-size:32px;opacity:.9}
"""


def ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "imageio-ffmpeg"], check=False)
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def playwright():
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "playwright"], check=True)
    subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"], check=False)
    from playwright.sync_api import sync_playwright
    return sync_playwright


def num(f):
    return int(re.search(r"_(\d+)\.png$", f.name).group(1))


def cards(pasta):
    """Cards de parlamentar, na ordem: dep1, dep2, dep3..., depois sen. Sem capa e sem slide final."""
    out = []
    for pref in sorted({f.name.split("_")[0] for f in pasta.glob("dep*_*.png")}) + ["sen"]:
        fs = sorted(pasta.glob(f"{pref}_*.png"), key=num)
        if len(fs) >= 3:
            out += fs[1:-1]
    return out


def estado(pasta):
    try:
        d = json.loads((pasta / "dados.json").read_text(encoding="utf-8"))
        nome = d.get("estado", "")
        if d.get("parte"):
            nome += f" · parte {d['parte'][0]} de {d['parte'][1]}"
        return nome
    except Exception:  # noqa: BLE001
        return ""


def gerar(pasta, sp, exe):
    shorts = sorted(pasta.glob("short_*.png"), key=num)
    cs = cards(pasta)
    if not shorts or not cs:
        return False
    fontes = [shorts[0]] + cs + [shorts[-1]]
    h = hashlib.sha256(b"v3" + b"".join(f.name.encode() + f.read_bytes() for f in fontes)).hexdigest()
    marca = pasta / ".tiktok_hash"
    if (pasta / "tiktok.mp4").exists() and marca.exists() and marca.read_text().strip() == h:
        return False
    uf = estado(pasta)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        frames = []
        with sp() as pw:
            b = pw.chromium.launch()
            pg = b.new_page(viewport={"width": 1080, "height": 1920})
            for k, c in enumerate(cs, 1):
                html = ('<!doctype html><html><head><meta charset="utf-8">'
                        '<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@600;800;900&display=swap" rel="stylesheet">'
                        f'<style>{CSS}</style></head><body><div class="topo"></div>'
                        f'<div class="cab"><span class="selo">Posse em 1º de fevereiro</span>'
                        f'<div class="tit">Quem toma posse em 2027<br>{uf}</div></div>'
                        f'<div class="card"><img src="{c.as_uri()}"></div><div class="cont"></div>'
                        '<div class="rod">App: www.legiscopio.com.br/baixar</div></body></html>')
                arq = tmp / f"f{k:03d}.html"
                arq.write_text(html, encoding="utf-8")
                pg.goto(arq.as_uri())
                pg.wait_for_timeout(700)
                png = tmp / f"f{k:03d}.png"
                pg.screenshot(path=str(png))
                frames.append(png)
            fim = tmp / "fim.html"
            fim.write_text('<!doctype html><html><head><meta charset="utf-8">'
                           '<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@600;800;900&display=swap" rel="stylesheet">'
                           f'<style>{CSS}</style></head><body><div class="topo"></div>'
                           '<div style="position:absolute;left:70px;right:70px;top:640px;text-align:center">'
                           '<div class="tit" style="font-size:80px">Acompanhe o mandato de cada um</div>'
                           '<p style="font-size:50px;font-weight:800;margin-top:50px">No app do Legiscópio: votos, propostas e presença</p>'
                           '<p style="font-size:46px;font-weight:800;margin-top:40px">www.legiscopio.com.br/baixar</p>'
                           '<p style="font-size:38px;font-weight:600;margin-top:30px">Grátis · Android e iOS</p></div></body></html>',
                           encoding="utf-8")
            pg.goto(fim.as_uri())
            pg.wait_for_timeout(700)
            png_fim = tmp / "fim.png"
            pg.screenshot(path=str(png_fim))
            b.close()
        seq = [(shorts[0], SEG_ABERTURA)] + [(f, SEG_CARD) for f in frames] + [(png_fim, SEG_FIM)]
        lista = tmp / "lista.txt"
        linhas = []
        for f, d in seq:
            linhas += [f"file '{f}'", f"duration {d}"]
        linhas.append(f"file '{seq[-1][0]}'")
        lista.write_text("\n".join(linhas) + "\n", encoding="utf-8")
        saida = tmp / "tiktok.mp4"
        r = subprocess.run([exe, "-y", "-f", "concat", "-safe", "0", "-i", str(lista),
                            "-vf", "scale=1080:1920,fps=30,format=yuv420p", "-c:v", "libx264",
                            "-preset", "veryfast", "-crf", "22", "-movflags", "+faststart", str(saida)],
                           capture_output=True, text=True)
        if r.returncode != 0:
            print(pasta.name, "ffmpeg falhou:", r.stderr[-500:])
            return False
        shutil.copy(saida, pasta / "tiktok.mp4")
    marca.write_text(h + "\n")
    print(pasta.name, "tiktok.mp4 ok:", len(cs), "cards")
    return True


def main():
    if not DIAS.exists():
        return
    pastas = sorted(p for p in DIAS.iterdir() if p.is_dir() and (p / "pronto.txt").exists())
    if len(sys.argv) > 1:
        pastas = [p for p in pastas if p.name in sys.argv[1:]]
    pend = []
    for p in pastas:
        shorts = sorted(p.glob("short_*.png"), key=num)
        cs = cards(p)
        if not shorts or not cs:
            continue
        fontes = [shorts[0]] + cs + [shorts[-1]]
        h = hashlib.sha256(b"v3" + b"".join(f.name.encode() + f.read_bytes() for f in fontes)).hexdigest()
        marca = p / ".tiktok_hash"
        if not ((p / "tiktok.mp4").exists() and marca.exists() and marca.read_text().strip() == h):
            pend.append(p)
    if not pend:
        print("tiktok posse: nada a fazer")
        return
    sp = playwright()
    exe = ffmpeg()
    for p in pend:
        try:
            gerar(p, sp, exe)
        except Exception as ex:  # noqa: BLE001
            print(p.name, "erro:", ex)


if __name__ == "__main__":
    main()
