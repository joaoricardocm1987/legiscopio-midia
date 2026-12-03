"""Carrossel do tema do dia e das séries (Instagram/Facebook, 1080x1350).

Lê posts/<pasta>/carrossel.json e grava carrossel_1.png … carrossel_N.png na mesma pasta.

Formato do JSON (v2, com fotos):
{
  "serie": "IDEIAS EM DEBATE · EP. 1",          # opcional: selo da série na capa e no rodapé
  "slides": [
    {"tipo": "capa", "rotulo": "...", "titulo": "...", "destaque": "...", "subtitulo": "...",
     "imagem": {"busca": "..."} | {"commons": "File:X.jpg"} | {"url": "...", "credito": "Foto: ..."} | {"local": "foto.jpg", "credito": "..."}},
    {"tipo": "numero", "valor": "57 dias", "rotulo": "...", "fonte": "...", "imagem": {...}},   # dado de impacto
    {"tipo": "texto", "titulo": "...", "itens": ["...", "..."], "nota": "...", "imagem": {...}},
    {"tipo": "jogo", "titulo": "O que está em jogo", "sim_rotulo": "...", "sim": [...], "nao_rotulo": "...", "nao": [...]},
    {"tipo": "visoes", "titulo": "O que dizem especialistas", "itens": [{"lado", "quem", "cargo", "texto", "onde"}]},
    {"tipo": "final", "pergunta": "...", "fonte": "Fontes: ..."}
  ]
}
A imagem é opcional em capa, numero, texto e jogo. Fotos só de bancos livres (ver scripts/imagens.py),
com crédito impresso no slide; nunca foto que identifique parlamentar.

REGRA OBRIGATÓRIA PARA TODOS OS CARROSSÉIS (decisão do João, 03/12/2026 — vale também para o
carrossel do tema do dia da rotina diária, PASSO 3e):
- Todo carrossel usa FOTOS ligadas ao tema: a "capa" SEMPRE tem "imagem", e pelo menos um slide
  "texto" (ex.: "Como é hoje") também. Quando houver um número forte com fonte, inclua logo após a
  capa um slide {"tipo": "numero", "valor": "...", "rotulo": "...", "fonte": "...", "imagem": {...}}.
- Como achar a foto: WebSearch com site:commons.wikimedia.org e termos da cena (lugar, objeto ou
  serviço: "Agência Brasil hospital", "sala de aula", "rodovia caminhão"); licença CC BY, CC BY-SA,
  CC0 ou domínio público; use {"commons": "File:<título exato>"}. Se não achar, {"busca": "termos"}.
- Nunca político identificável (nem Plenário com parlamentares reconhecíveis) e nunca pessoas em
  situação vexatória.
- Títulos curtos (capa até ~60 caracteres, de preferência em pergunta ou gancho); itens até ~110.
- O workflow grava creditos_imagens.json: a LEGENDA do post deve ter a linha
  "Fotos: <créditos separados por ponto e vírgula> / Wikimedia Commons".
Modelo pronto: posts/serie-ideias/ep01-fila-sus/carrossel.json.
"""
import hashlib
import html
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSAO = "2"

CSS = """
*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1350px;overflow:hidden;font-family:'Poppins',sans-serif;background:#f4f6f1;color:#0f3d24;position:relative}
.faixa{position:absolute;top:0;left:0;right:0;height:14px;display:flex;z-index:5}.faixa div{flex:1}
.topo{position:absolute;top:40px;left:64px;right:64px;display:flex;align-items:center;justify-content:space-between;z-index:5}
.topo img{height:66px}
.pag{font-size:26px;font-weight:700;color:#5b7a66}
.verde{background:radial-gradient(circle at 80% 70%,#1f8a4c 0%,#16703d 45%,#0f5a30 100%);color:#fff}
.foto{color:#fff;background:#0b2416}
.verde .pag,.foto .pag{color:#e8f5e9}
.com-banda .pag{color:#fff;text-shadow:0 2px 8px rgba(0,0,0,.6)}
.bg{position:absolute;inset:0;background-size:cover;background-position:center}
.veu{position:absolute;inset:0;background:linear-gradient(180deg,rgba(4,20,12,.55) 0%,rgba(4,20,12,.05) 28%,rgba(4,20,12,.55) 55%,rgba(4,20,12,.96) 100%)}
.cred{position:absolute;right:26px;bottom:18px;font-size:17px;color:rgba(255,255,255,.8);max-width:700px;text-align:right;z-index:6}
.cred.esc{color:#7a8a80}
.serie{display:inline-block;background:#fff;color:#0f5a30;font-weight:800;font-size:26px;padding:8px 22px;border-radius:30px;letter-spacing:.5px}
.rot{display:inline-block;background:#f7d548;color:#0d3b20;font-weight:800;font-size:30px;padding:10px 24px;border-radius:40px}
h1{font-weight:900;line-height:1.04;letter-spacing:-.5px}
.dest{display:inline-block;background:#bfe06a;color:#0d3b20;font-weight:900;border-radius:26px;padding:4px 26px 8px}
.arrasta{position:absolute;bottom:56px;right:64px;font-size:30px;font-weight:800;color:#fff;background:rgba(0,0,0,.35);padding:10px 22px;border-radius:30px;z-index:6}
.capa .box{position:absolute;left:64px;right:64px;bottom:150px;z-index:5;display:flex;flex-direction:column;gap:26px;align-items:flex-start}
.box{position:absolute;left:64px;right:64px;top:160px;bottom:100px;display:flex;flex-direction:column}
.banda{position:absolute;left:0;right:0;top:0;height:480px;background-size:cover;background-position:center}
.banda:after{content:'';position:absolute;inset:0;background:linear-gradient(180deg,rgba(4,20,12,.45) 0%,rgba(4,20,12,0) 30%,rgba(244,246,241,0) 70%,#f4f6f1 100%)}
.com-banda .box{top:470px}
h2{font-size:62px;font-weight:900;color:#0f5a30;line-height:1.08;margin-bottom:30px}
.it{display:flex;gap:22px;align-items:flex-start;margin-bottom:28px;font-size:38px;font-weight:600;line-height:1.28;color:#173d27}
.it b{flex:none;width:52px;height:52px;border-radius:50%;background:#0f5a30;color:#fff;display:flex;align-items:center;justify-content:center;font-size:28px;margin-top:2px}
.col{border-radius:28px;padding:30px 36px;margin-bottom:26px}
.col h3{font-size:42px;font-weight:900;margin-bottom:12px}
.col li{font-size:35px;font-weight:600;line-height:1.28;margin:0 0 8px 30px}
.sim{background:#e3f1d3;border-left:14px solid #6aa83a}
.nao{background:#eceff1;border-left:14px solid #7b8a93}
.vis{background:#fff;border-radius:24px;padding:24px 30px;margin-bottom:20px;box-shadow:0 4px 14px rgba(0,0,0,.06)}
.vis .lado{display:inline-block;font-size:24px;font-weight:800;color:#fff;background:#0f5a30;border-radius:20px;padding:4px 16px;margin-bottom:10px}
.vis .lado.c{background:#5a6b74}
.vis .quem{font-size:31px;font-weight:800}
.vis .cargo{font-size:24px;font-weight:600;color:#5b7a66}
.vis p{font-size:30px;font-weight:500;line-height:1.32;margin-top:8px}
.vis .onde{font-size:22px;color:#7a8a80;margin-top:6px}
.nota{font-size:22px;color:#6b7c72;margin-top:auto}
.num .box{justify-content:center;gap:24px}
.num .valor{font-size:190px;font-weight:900;line-height:.95;color:#f7d548;letter-spacing:-3px}
.num .rotulo{font-size:50px;font-weight:800;line-height:1.15;color:#fff}
.num .fonte{font-size:24px;color:#d7ecdc;margin-top:20px}
.fim .perg{font-size:54px;font-weight:900;line-height:1.18;margin-bottom:50px}
.fim .app{background:#fff;color:#0f3d24;border-radius:30px;padding:34px 38px;display:flex;align-items:center;gap:30px}
.fim .app img{height:140px}
.fim .app div{font-size:33px;font-weight:700;line-height:1.35}
.fim .app b{font-size:39px;color:#0f5a30}
.fim .acoes{display:flex;gap:18px;margin-top:36px}
.fim .acoes span{background:rgba(255,255,255,.16);border-radius:30px;padding:12px 24px;font-size:30px;font-weight:800}
.fim .fonte{font-size:23px;color:#d7ecdc;margin-top:auto;line-height:1.35}
.rodserie{position:absolute;left:64px;bottom:40px;font-size:22px;font-weight:800;color:#5b7a66;letter-spacing:.5px;z-index:6}
.verde .rodserie,.foto .rodserie{color:#cfe8d6}
"""


def e(t):
    return html.escape(str(t or ""))


def topo(i, n, logo):
    return (f'<div class="faixa"><div style="background:#6a4fb3"></div><div style="background:#2f6fc7"></div>'
            f'<div style="background:#e07a2e"></div></div><div class="topo"><img src="{logo}"><span class="pag">@legiscopio · {i}/{n}</span></div>')


def slide(s, i, n, logo, logo_branco, img=None, serie=""):
    """Devolve (classe do body, html). img = (nome do arquivo, crédito) ou None."""
    t = s.get("tipo")
    foto, cred = (img or (None, ""))
    rod = f'<div class="rodserie">{e(serie)}</div>' if serie and t not in ("capa",) else ""
    if t == "capa":
        sel = f'<span class="serie">{e(serie)}</span>' if serie else ""
        corpo = (f'<span class="rot">{e(s.get("rotulo"))}</span>' if s.get("rotulo") else "")
        corpo += f'<h1 style="font-size:{s.get("tamanho", 88)}px">{e(s.get("titulo"))}</h1>'
        if s.get("destaque"):
            corpo += f'<span class="dest" style="font-size:56px">{e(s.get("destaque"))}</span>'
        if s.get("subtitulo"):
            corpo += f'<p style="font-size:36px;font-weight:600;color:#e8f5e9;line-height:1.3">{e(s.get("subtitulo"))}</p>'
        if foto:
            fundo = f'<div class="bg" style="background-image:url({foto})"></div><div class="veu"></div>'
            cls = "foto capa"
        else:
            fundo, cls = "", "verde capa"
        return cls, (fundo + topo(i, n, logo_branco)
                     + f'<div class="box">{sel}{corpo}</div><div class="arrasta">Arraste →</div>'
                     + (f'<div class="cred">{e(cred)}</div>' if cred else ""))
    if t == "numero":
        fundo = (f'<div class="bg" style="background-image:url({foto})"></div>'
                 f'<div class="veu" style="background:rgba(4,20,12,.78)"></div>') if foto else ""
        return ("foto num" if foto else "verde num"), (
            fundo + topo(i, n, logo_branco)
            + f'<div class="box" style="z-index:5"><div class="valor">{e(s.get("valor"))}</div>'
              f'<div class="rotulo">{e(s.get("rotulo"))}</div><div class="fonte">{e(s.get("fonte"))}</div></div>'
            + rod + (f'<div class="cred">{e(cred)}</div>' if cred else ""))
    banda = f'<div class="banda" style="background-image:url({foto})"></div>' if foto else ""
    cls = "com-banda" if foto else ""
    credhtml = f'<div class="cred esc">{e(cred)}</div>' if cred else ""
    logo_topo = logo_branco if foto else logo
    if t == "texto":
        its = "".join(f'<div class="it"><b>{k + 1}</b><span>{e(x)}</span></div>' for k, x in enumerate(s.get("itens", [])))
        nota = f'<div class="nota">{e(s.get("nota"))}</div>' if s.get("nota") else ""
        return cls, banda + topo(i, n, logo_topo) + f'<div class="box"><h2>{e(s.get("titulo"))}</h2>{its}{nota}</div>' + rod + credhtml
    if t == "jogo":
        sim = "".join(f"<li>{e(x)}</li>" for x in s.get("sim", []))
        nao = "".join(f"<li>{e(x)}</li>" for x in s.get("nao", []))
        nota = f'<div class="nota">{e(s.get("nota"))}</div>' if s.get("nota") else ""
        return cls, banda + topo(i, n, logo_topo) + (
            f'<div class="box"><h2>{e(s.get("titulo") or "O que está em jogo")}</h2>'
            f'<div class="col sim"><h3>{e(s.get("sim_rotulo") or "Se aprovar")}</h3><ul>{sim}</ul></div>'
            f'<div class="col nao"><h3>{e(s.get("nao_rotulo") or "Se não aprovar")}</h3><ul>{nao}</ul></div>{nota}</div>') + rod + credhtml
    if t == "visoes":
        vs = ""
        for v in s.get("itens", []):
            critico = any(w in (v.get("lado") or "").lower() for w in ("crít", "crit", "contra", "ressalva", "atenção"))
            vs += (f'<div class="vis"><span class="lado{" c" if critico else ""}">{e(v.get("lado"))}</span>'
                   f'<div class="quem">{e(v.get("quem"))}</div><div class="cargo">{e(v.get("cargo"))}</div>'
                   f'<p>{e(v.get("texto"))}</p><div class="onde">{e(v.get("onde"))}</div></div>')
        nota = s.get("nota") or "Opiniões resumidas pelo Legiscópio; links na legenda."
        return "", topo(i, n, logo) + (f'<div class="box"><h2>{e(s.get("titulo") or "O que dizem especialistas")}</h2>'
                                       f'{vs}<div class="nota">{e(nota)}</div></div>') + rod
    if t == "final":
        return "verde fim", topo(i, n, logo_branco) + (
            f'<div class="box" style="top:200px"><div class="perg">{e(s.get("pergunta") or "E você, o que acha? Comenta aí.")}</div>'
            f'<div class="app"><img src="{logo}"><div><b>{e(s.get("app_titulo") or "Acompanhe essa proposta no app")}</b><br>'
            f'Grátis · Android e iPhone<br>www.legiscopio.com.br/baixar</div></div>'
            f'<div class="acoes"><span>💬 Comente</span><span>🔖 Salve</span><span>↗ Envie</span></div>'
            f'<p style="font-size:30px;font-weight:700;margin-top:34px">Apoie o Legiscópio: apoia.se/legiscopio</p>'
            f'<div class="fonte">{e(s.get("fonte"))}</div></div>') + rod
    raise ValueError(f"tipo de slide desconhecido: {t}")


def _imagens(slides, pasta):
    """Baixa as fotos pedidas e devolve {indice: (arquivo, crédito)} + lista de créditos."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import imagens
    res, creditos = {}, []
    for i, s in enumerate(slides, 1):
        spec = s.get("imagem")
        if not spec:
            continue
        try:
            if spec.get("local"):
                arq, cred = pasta / spec["local"], spec.get("credito", "")
            else:
                info = imagens.obter(spec, pasta / f"_img_{i}.jpg")
                arq, cred = info["arquivo"], info["credito"]
                creditos.append({"slide": i, "credito": cred, "pagina": info.get("pagina")})
            res[i] = (arq.name, cred)
        except Exception as ex:  # noqa: BLE001
            print("imagem falhou no slide", i, ex)
    return res, creditos


def gerar(caminho_json):
    p = Path(caminho_json)
    pasta = p.parent
    bruto = p.read_bytes()
    cfg = json.loads(bruto.decode("utf-8"))
    slides = cfg["slides"]
    assinatura = hashlib.sha256(bruto + VERSAO.encode()).hexdigest()
    marca = pasta / ".carrossel_render"
    if marca.exists() and marca.read_text().strip() == assinatura and (pasta / "carrossel_1.png").exists():
        print("carrossel sem mudanças", pasta)
        return
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "playwright"], check=True)
    subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"], check=False)
    from playwright.sync_api import sync_playwright
    from PIL import Image
    lg = Image.open(ROOT / "artes" / "logo-legiscopio.png")
    lg = lg.crop(lg.getbbox())
    tmp = pasta / "_logo_c.png"
    lg.save(tmp)
    lb = Image.new("RGBA", (lg.width + 80, lg.height + 60), (255, 255, 255, 255))
    lb.paste(lg, (40, 30), lg)
    tmpb = pasta / "_logo_b.png"
    lb.save(tmpb)
    fotos, creditos = _imagens(slides, pasta)
    for velho in pasta.glob("carrossel_*.png"):
        velho.unlink()
    n = len(slides)
    serie = cfg.get("serie", "")
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1350})
        for i, s in enumerate(slides, 1):
            classe, corpo = slide(s, i, n, tmp.name, tmpb.name, fotos.get(i), serie)
            doc = ('<!doctype html><html><head><meta charset="utf-8">'
                   '<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700;800;900&display=swap" rel="stylesheet">'
                   f'<style>{CSS}</style></head><body class="{classe}">{corpo}</body></html>')
            arq = pasta / f"_slide_{i}.html"
            arq.write_text(doc, encoding="utf-8")
            pg.goto(arq.as_uri())
            pg.wait_for_timeout(1500)
            pg.screenshot(path=str(pasta / f"carrossel_{i}.png"))
            arq.unlink()
        b.close()
    for f in [tmp, tmpb] + list(pasta.glob("_img_*.jpg")):
        f.unlink(missing_ok=True)
    if creditos:
        (pasta / "creditos_imagens.json").write_text(json.dumps(creditos, ensure_ascii=False, indent=1), encoding="utf-8")
    marca.write_text(assinatura + "\n")
    print(f"ok {n} slides em {pasta}")


if __name__ == "__main__":
    for a in sys.argv[1:]:
        gerar(a)
