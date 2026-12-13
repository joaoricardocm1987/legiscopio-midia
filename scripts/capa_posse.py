"""Capa da série "Quem toma posse em 2027": tela de abertura do vídeo longo (1920x1080) e miniatura (1280x720).

Uso: python scripts/capa_posse.py posts/serie-posse-2027/<pasta>
Lê dados.json e fotos/ da pasta e grava capa_video.png e thumb.jpg.
"""
import base64
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

FOTO_FUNDO = {"commons": "File:Congresso Nacional, Brasília-DF, Brasil.jpg"}


def b64(p):
    p = Path(p)
    tipo = "png" if p.suffix.lower() == ".png" else "jpeg"
    return f"data:image/{tipo};base64," + base64.b64encode(p.read_bytes()).decode()


def fundo(pasta):
    destino = pasta / "fotos" / "_fundo_capa.jpg"
    credito = ""
    if not destino.exists():
        try:
            import imagens
            info = imagens.obter(FOTO_FUNDO, destino)
            credito = info.get("credito", "")
            (pasta / "fotos" / "_fundo_capa.txt").write_text(credito, encoding="utf-8")
        except Exception as ex:  # noqa: BLE001
            print("fundo da capa falhou:", ex)
            return None, ""
    else:
        t = pasta / "fotos" / "_fundo_capa.txt"
        credito = t.read_text(encoding="utf-8") if t.exists() else ""
    return destino, credito


CSS = """
*{margin:0;padding:0;box-sizing:border-box}
body{width:%(w)dpx;height:%(h)dpx;overflow:hidden;font-family:'Poppins',sans-serif;background:#062a17;position:relative;color:#fff}
.bg{position:absolute;inset:0;background-size:cover;background-position:%(bgpos)s;filter:saturate(.85)}
.veu{position:absolute;inset:0;background:
  linear-gradient(90deg,rgba(4,38,21,.97) 0%%,rgba(4,38,21,.93) 38%%,rgba(4,38,21,.55) 70%%,rgba(4,38,21,.35) 100%%),
  linear-gradient(0deg,rgba(4,38,21,.95) 0%%,rgba(4,38,21,0) 45%%)}
.faixa{position:absolute;top:0;left:0;right:0;height:%(fx)dpx;display:flex}.faixa div{flex:1}
.topo{position:absolute;top:%(tt)dpx;left:%(m)dpx;display:flex;align-items:center;gap:%(g)dpx}
.logo{background:#fff;border-radius:%(lr)dpx;padding:%(lp)dpx %(lp2)dpx;display:flex}
.logo img{height:%(lh)dpx}
.serie{font-weight:700;letter-spacing:.18em;font-size:%(fs)dpx;color:#b9d86a;text-transform:uppercase}
.bloco{position:absolute;left:%(m)dpx;top:%(bt)dpx;width:%(bw)dpx}
.kicker{display:inline-block;background:#f5c518;color:#0b2a17;font-weight:800;font-size:%(kf)dpx;padding:%(kp)dpx %(kp2)dpx;border-radius:999px;letter-spacing:.04em}
h1{font-weight:900;font-size:%(h1)dpx;line-height:.98;margin-top:%(h1m)dpx;letter-spacing:-.02em;text-transform:uppercase}
h1 span{color:#f5c518}
.uf{display:flex;align-items:center;gap:%(g)dpx;margin-top:%(ufm)dpx}
.uf b{font-weight:900;font-size:%(uff)dpx;line-height:1;letter-spacing:-.01em;text-transform:uppercase;
  -webkit-text-stroke:%(st)dpx #fff;color:transparent}
.uf i{font-style:normal;font-weight:600;font-size:%(uis)dpx;color:#e6f0d2;line-height:1.25;border-left:%(bl)dpx solid #b9d86a;padding-left:%(g)dpx}
.fotos{position:absolute;left:%(m)dpx;bottom:%(fb)dpx;display:flex;gap:%(fg)dpx;align-items:flex-end}
.f{width:%(fw)dpx;height:%(fw)dpx;border-radius:50%%;background-size:cover;background-position:center 18%%;
  border:%(fbw)dpx solid #fff;box-shadow:0 %(sh)dpx %(sh2)dpx rgba(0,0,0,.45)}
.f.sen{border-color:#f5c518}
.leg{position:absolute;left:%(m)dpx;bottom:%(lb)dpx;font-size:%(lf)dpx;font-weight:600;color:#cfe3b8;display:flex;gap:%(g)dpx;align-items:center}
.leg em{font-style:normal;display:inline-flex;align-items:center;gap:8px}
.dot{width:%(dw)dpx;height:%(dw)dpx;border-radius:50%%;display:inline-block;border:3px solid #fff}
.dot.s{border-color:#f5c518}
.cred{position:absolute;right:%(m2)dpx;bottom:10px;font-size:%(cf)dpx;color:rgba(255,255,255,.6)}
"""


def html(dados, pasta, w, h, lupa_espaco):
    escala = h / 1080
    s = lambda v: round(v * escala)  # noqa: E731
    bg, credito = fundo(pasta)
    pessoas = [(p, "dep") for p in dados["deputados"]] + [(p, "sen") for p in dados["senadores"]]
    fw = s(116) if len(pessoas) <= 10 else s(92)
    vals = dict(w=w, h=h, fx=s(16), tt=s(60), m=s(96), m2=s(24), g=s(22), lr=s(16), lp=s(10), lp2=s(18), lh=s(58),
                fs=s(26), bt=s(190), bw=w - s(96) - (s(560) if lupa_espaco else s(380)), kf=s(30), kp=s(10), kp2=s(26),
                h1=s(150), h1m=s(26), ufm=s(26), uff=s(132), st=max(2, s(4)), uis=s(36), bl=s(6),
                fb=s(118), fg=s(18), fw=fw, fbw=max(3, s(6)), sh=s(8), sh2=s(24), lb=s(58), lf=s(26), dw=s(22), cf=s(16),
                bgpos="70% 40%")
    if len(dados["estado"]) > 9:
        vals["uff"] = max(s(64), round(s(132) * 9 / len(dados["estado"])))
    cores = ["#7b4fd6", "#2f6fd6", "#f08a24", "#1f9d55", "#e8b100"]
    fotos = []
    MAX = 12
    extra = max(0, len(pessoas) - MAX)
    if extra:
        pessoas = pessoas[:MAX - 1]
        fw = s(104)
        vals["fw"] = fw
    for p, tipo in pessoas:
        arq = pasta / "fotos" / f"{p['slug']}.jpg"
        if arq.exists():
            fotos.append(f'<div class="f {tipo}" style="background-image:url({b64(arq)})"></div>')
    if extra:
        fotos.append(f'<div class="f" style="display:flex;align-items:center;justify-content:center;background:#f5c518;'
                     f'color:#0b2a17;font-weight:900;font-size:{s(38)}px">+{extra + 1}</div>')
    n_dep, n_sen = len(dados["deputados"]), len(dados["senadores"])
    if dados.get("parte"):
        a, b = dados.get("faixa", [1, n_dep])
        info = f"Parte {dados['parte'][0]} de {dados['parte'][1]}<br>{a}º ao {b}º deputados" + (f" + {n_sen} senadores" if n_sen else "")
    else:
        info = f"{n_dep} deputados federais" + (f"<br>{n_sen} senadores" if n_sen else "")
    corpo = (
        f'<div class="bg" style="background-image:url({b64(bg)})"></div>' if bg else ""
    ) + '<div class="veu"></div>' + \
        '<div class="faixa">' + "".join(f'<div style="background:{c}"></div>' for c in cores) + "</div>" + \
        f'<div class="topo"><div class="logo"><img src="{b64(ROOT / "artes" / "logo-legiscopio.png")}"></div>' \
        f'<div class="serie">Série especial · Congresso 2027</div></div>' + \
        '<div class="bloco"><span class="kicker">POSSE EM 1º DE FEVEREIRO</span>' \
        '<h1>Quem toma<br><span>posse</span> em 2027</h1>' + \
        f'<div class="uf"><b>{dados["estado"]}</b><i>{info}</i></div></div>' + \
        '<div class="fotos">' + "".join(fotos) + "</div>" + \
        '<div class="leg"><em><span class="dot"></span>Câmara dos Deputados</em><em><span class="dot s"></span>Senado Federal</em></div>' + \
        (f'<div class="cred">{credito}</div>' if credito else "")
    fonte = '<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700;800;900&display=swap" rel="stylesheet">'
    return f"<!doctype html><html><head><meta charset='utf-8'>{fonte}<style>{CSS % vals}</style></head><body>{corpo}</body></html>"


def gerar(pasta):
    pasta = Path(pasta)
    dados = json.loads((pasta / "dados.json").read_text(encoding="utf-8"))
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        for nome, w, h, lupa in [("capa_video.png", 1920, 1080, True), ("thumb.png", 1280, 720, False)]:
            pg = nav.new_page(viewport={"width": w, "height": h})
            (pasta / "_capa.html").write_text(html(dados, pasta, w, h, lupa), encoding="utf-8")
            pg.goto((pasta / "_capa.html").resolve().as_uri())
            pg.wait_for_timeout(1500)
            pg.screenshot(path=str(pasta / nome))
            pg.close()
        nav.close()
    (pasta / "_capa.html").unlink(missing_ok=True)
    from PIL import Image
    Image.open(pasta / "thumb.png").convert("RGB").save(pasta / "thumb.jpg", quality=92)
    (pasta / "thumb.png").unlink(missing_ok=True)
    print("capa ok", pasta)


if __name__ == "__main__":
    gerar(sys.argv[1])
