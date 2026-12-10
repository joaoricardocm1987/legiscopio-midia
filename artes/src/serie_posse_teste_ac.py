# TESTE da série "Quem toma posse em 2027" (Acre). Rascunho: nada aqui é agendado.
# Lê posts/serie-posse-2027/teste-ac/dados.json e grava na mesma pasta:
#   apuracao.json (propostas individuais e fotos), deputados_*.png, senadores_*.png,
#   yt_*.png (telas do vídeo longo), roteiro_video.md, short_teste.mp4 e log.txt.
# Autocontido: não usa nem altera nada em scripts/.
import hashlib
import html
import json
import subprocess
import sys
import time
import traceback
import shutil
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PASTA = ROOT / "posts" / "serie-posse-2027" / "teste-ac"
VERSAO = "2"
LOG = []
INICIO = time.time()
LIMITE_S = 40 * 60


def log(*a):
    msg = " ".join(str(x) for x in a)
    print(msg)
    LOG.append(msg)


def get(url, binario=False, tentativas=3):
    for t in range(tentativas):
        try:
            req = urllib.request.Request(url, headers={"Accept": "*/*" if binario else "application/json",
                                                       "User-Agent": "Mozilla/5.0 (legiscopio-midia)"})
            with urllib.request.urlopen(req, timeout=40) as r:
                dados = r.read()
            return dados if binario else json.loads(dados.decode("utf-8"))
        except Exception as ex:  # noqa: BLE001
            if t == tentativas - 1:
                raise
            time.sleep(1.5 * (t + 1))
            log("  nova tentativa", url, ex)


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().upper()
    return " ".join(s.replace(".", " ").split())


# ---------------------------------------------------------------- apuração

CAMARA = "https://dadosabertos.camara.leg.br/api/v2"


def propostas_camara(dep_id, anos):
    """PL, PLP e PEC em que o parlamentar é o ÚNICO autor, nos anos dados."""
    res = {"PL": 0, "PLP": 0, "PEC": 0, "total_autor_ou_coautor": 0, "viraram_lei": 0, "anos": anos}
    vistos = set()
    for ano in anos:
        for tipo in ("PL", "PLP", "PEC"):
            pag = 1
            while True:
                if time.time() - INICIO > LIMITE_S:
                    res["parcial"] = True
                    return res
                url = (f"{CAMARA}/proposicoes?idDeputadoAutor={dep_id}&siglaTipo={tipo}&ano={ano}"
                       f"&itens=100&pagina={pag}&ordem=ASC&ordenarPor=id")
                d = get(url).get("dados", [])
                for p in d:
                    if p["id"] in vistos:
                        continue
                    vistos.add(p["id"])
                    res["total_autor_ou_coautor"] += 1
                    autores = get(f"{CAMARA}/proposicoes/{p['id']}/autores").get("dados", [])
                    if len(autores) == 1:
                        res[tipo] += 1
                        try:
                            st = get(f"{CAMARA}/proposicoes/{p['id']}")["dados"].get("statusProposicao") or {}
                            if "norma" in (st.get("descricaoSituacao") or "").lower():
                                res["viraram_lei"] += 1
                        except Exception as ex:  # noqa: BLE001
                            log("  status falhou", p["id"], ex)
                if len(d) < 100:
                    break
                pag += 1
    return res


def propostas_senado(cod):
    """Matérias do senador como autor (PL, PLP, PEC); conta como individual quando só ele assina."""
    res = {"PL": 0, "PLP": 0, "PEC": 0, "total_autor_ou_coautor": 0, "metodo": ""}
    url = f"https://legis.senado.leg.br/dadosabertos/senador/{cod}/autorias.json"
    j = get(url)
    (PASTA / "_senado_autorias_bruto.json").write_text(json.dumps(j, ensure_ascii=False)[:200000], encoding="utf-8")
    parl = j.get("MateriasAutoriaParlamentar", {}).get("Parlamentar", {})
    autorias = (parl.get("Autorias") or {}).get("Autoria") or []
    if isinstance(autorias, dict):
        autorias = [autorias]
    if autorias:
        log("  senado exemplo de autoria:", json.dumps(autorias[0], ensure_ascii=False)[:600])
    for a in autorias:
        m = a.get("Materia", {})
        sigla = m.get("Sigla") or m.get("SiglaSubtipoMateria")
        if sigla not in ("PL", "PLS", "PLP", "PLC", "PEC"):
            continue
        res["total_autor_ou_coautor"] += 1
        principal = (a.get("IndicadorAutorPrincipal") or "").lower() == "sim"
        outros = a.get("IndicadorOutrosAutores")
        individual = principal and (outros is None or str(outros).lower() in ("nao", "não", "false"))
        if individual:
            chave = "PEC" if sigla == "PEC" else ("PLP" if sigla == "PLP" else "PL")
            res[chave] += 1
    res["metodo"] = "autor principal sem outros autores (campo IndicadorOutrosAutores)"
    return res


def tse_eleicao_2026():
    lst = get("https://divulgacandcontas.tse.jus.br/divulga/rest/v1/eleicao/ordinarias")
    for e in lst:
        if str(e.get("ano")) == "2026" and "geral" in (e.get("nomeEleicao") or e.get("descricaoEleicao") or "").lower():
            return e["id"]
    for e in lst:
        if str(e.get("ano")) == "2026":
            return e["id"]
    raise RuntimeError("eleição 2026 não achada no TSE")


def tse_candidato(id_eleicao, cargo, nome_urna, uf="AC"):
    base = "https://divulgacandcontas.tse.jus.br/divulga/rest/v1/candidatura"
    lst = get(f"{base}/listar/2026/{uf}/{id_eleicao}/{cargo}/candidatos").get("candidatos", [])
    alvo = norm(nome_urna)
    achado = [c for c in lst if norm(c.get("nomeUrna")) == alvo]
    if not achado:
        palavras = set(alvo.split()) - {"DR", "DRA", "CORONEL"}
        achado = [c for c in lst if palavras and palavras <= set(norm(c.get("nomeUrna")).split())]
    if not achado:
        raise RuntimeError(f"candidato {nome_urna} não achado no TSE")
    c = achado[0]
    det = get(f"{base}/buscar/2026/{uf}/{id_eleicao}/candidato/{c['id']}")
    return c, det


def tse_resumo(det):
    """Só campos públicos úteis à série (sem CPF, título, bens etc.)."""
    hist = []
    for x in det.get("eleicoesAnteriores") or []:
        hist.append({"ano": x.get("nrAno"), "cargo": x.get("cargo"), "partido": x.get("partido"),
                     "situacao": x.get("situacaoTotalizacao"), "local": x.get("local")})
    hist.sort(key=lambda h: int(h["ano"] or 0))
    return {"nome_completo": det.get("nomeCompleto"), "nascimento": det.get("dataDeNascimento"),
            "naturalidade": det.get("descricaoNaturalidade"), "grau_instrucao": det.get("grauInstrucao"),
            "ocupacao": det.get("ocupacao"), "situacao_2026": det.get("descricaoTotalizacao"),
            "foto_url": det.get("fotoUrl"), "eleicoes": hist}


def baixar_foto(p, id_eleicao):
    destino = PASTA / "fotos" / f"{p['slug']}.jpg"
    destino.parent.mkdir(exist_ok=True)
    f = p.get("foto", {})
    if f.get("camara"):
        url = f"https://www.camara.leg.br/internet/deputado/bandep/{f['camara']}.jpg"
        credito = "Foto: Câmara dos Deputados"
    elif f.get("senado"):
        url = f"https://www.senado.leg.br/senadores/img/fotos-oficiais/senador{f['senado']}.jpg"
        credito = "Foto: Senado Federal"
    elif f.get("tse"):
        if not id_eleicao:
            raise RuntimeError("sem id da eleição no TSE")
        c, det = tse_candidato(id_eleicao, f["tse"]["cargo"], f["tse"]["nome_urna"])
        url = det.get("fotoUrl") or f"https://divulgacandcontas.tse.jus.br/divulga/rest/arquivo/img/{id_eleicao}/{c['id']}/AC"
        credito = "Foto: TSE (DivulgaCand)"
    else:
        raise RuntimeError("sem fonte de foto")
    destino.write_bytes(get(url, binario=True))
    return {"arquivo": f"fotos/{destino.name}", "credito": credito, "url": url}


def apurar(dados):
    antigo = {}
    try:
        antigo = json.loads((PASTA / "apuracao.json").read_text(encoding="utf-8")).get("pessoas", {})
    except Exception:  # noqa: BLE001
        pass
    ap = {"gerado_em": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), "pessoas": {}}
    id_eleicao = None
    try:
        id_eleicao = tse_eleicao_2026()
        log("TSE eleição 2026:", id_eleicao)
    except Exception as ex:  # noqa: BLE001
        log("TSE indisponível:", ex)
    for grupo in ("deputados", "senadores"):
        for p in dados[grupo]:
            r = {}
            velho = antigo.get(p["slug"], {})
            cargo_tse = 5 if grupo == "senadores" else 6
            if velho.get("tse"):
                r["tse"] = velho["tse"]
            elif id_eleicao:
                try:
                    nome_tse = (p.get("foto", {}).get("tse") or {}).get("nome_urna") or p.get("nome_tse") or p["nome"]
                    _, det = tse_candidato(id_eleicao, cargo_tse, nome_tse)
                    r["tse"] = tse_resumo(det)
                    log("tse ok", p["slug"], [(h["ano"], h["partido"]) for h in r["tse"]["eleicoes"]])
                except Exception as ex:  # noqa: BLE001
                    log("tse falhou", p["slug"], ex)
            try:
                r["foto"] = baixar_foto(p, id_eleicao)
                log("foto ok", p["slug"])
            except Exception as ex:  # noqa: BLE001
                log("foto falhou", p["slug"], ex)
            if velho.get("camara") and not velho["camara"].get("parcial"):
                r["camara"] = velho["camara"]
            elif p.get("camara_id") and p.get("anos_camara"):
                try:
                    r["camara"] = propostas_camara(p["camara_id"], p["anos_camara"])
                    log("câmara ok", p["slug"], r["camara"])
                except Exception as ex:  # noqa: BLE001
                    log("câmara falhou", p["slug"], ex)
            if velho.get("senado"):
                r["senado"] = velho["senado"]
            elif p.get("senado_id"):
                try:
                    r["senado"] = propostas_senado(p["senado_id"])
                    log("senado ok", p["slug"], r["senado"])
                except Exception as ex:  # noqa: BLE001
                    log("senado falhou", p["slug"], ex)
            ap["pessoas"][p["slug"]] = r
    return ap


def resumo_propostas(r):
    """Texto curto com as propostas individuais (PL + PLP + PEC)."""
    partes, total, ok, leis = [], 0, False, 0
    for fonte, rot in (("camara", "na Câmara"), ("senado", "no Senado")):
        x = r.get(fonte)
        if not x:
            continue
        ok = True
        n = x.get("PL", 0) + x.get("PLP", 0) + x.get("PEC", 0)
        total += n
        leis += x.get("viraram_lei", 0) or 0
        partes.append(f"{n} {rot}")
    if not ok:
        return None, ""
    det = " · ".join(partes) if len(partes) > 1 else ""
    if leis:
        det = (det + " · " if det else "") + (f"{leis} virou lei" if leis == 1 else f"{leis} viraram lei")
    return total, det


# ---------------------------------------------------------------- render

CSS = """
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Poppins',sans-serif;color:#0f3d24;background:#f4f6f1;position:relative;overflow:hidden}
.faixa{position:absolute;top:0;left:0;right:0;height:14px;display:flex}.faixa div{flex:1}
.topo{position:absolute;top:36px;left:56px;right:56px;display:flex;justify-content:space-between;align-items:center}
.topo .marca{font-weight:900;font-size:30px;color:#0f5a30}.topo .pag{font-weight:700;font-size:24px;color:#5b7a66}
.verde{background:radial-gradient(circle at 80% 70%,#1f8a4c 0%,#16703d 45%,#0f5a30 100%);color:#fff}
.verde .marca,.verde .pag{color:#fff}
.selo{display:inline-block;background:#f7d548;color:#0d3b20;font-weight:800;border-radius:30px;padding:8px 22px}
.foto{background-size:cover;background-position:center top;background-color:#cfd8d2;border-radius:28px}
.ini{display:flex;align-items:center;justify-content:center;font-weight:900;color:#0f5a30;background:#dfe9e2}
h1{font-weight:900;line-height:1.05}
.dado{display:flex;gap:14px;align-items:baseline;font-size:30px;line-height:1.3;margin-bottom:14px}
.dado b{flex:none;width:236px;color:#5b7a66;font-size:24px;text-transform:uppercase;letter-spacing:.5px}
.chips span{display:inline-block;background:#e3f1d3;border-radius:18px;padding:3px 14px;margin:0 6px 6px 0;font-weight:700}
.chips i{font-style:normal;color:#7a8a80;margin-right:6px}
.cred{position:absolute;right:24px;bottom:14px;font-size:16px;color:#7a8a80}
.nota{position:absolute;left:56px;bottom:20px;font-size:18px;color:#7a8a80}
"""


def e(t):
    return html.escape(str(t or ""))


def topo(i, n, serie):
    return ('<div class="faixa"><div style="background:#6a4fb3"></div><div style="background:#2f6fc7"></div>'
            f'<div style="background:#e07a2e"></div></div><div class="topo"><span class="marca">Legiscópio · {e(serie)}</span>'
            f'<span class="pag">{f"{i}/{n}" if i else ""}</span></div>')


def foto_html(p, ap, w, h, raio=28):
    f = ap["pessoas"].get(p["slug"], {}).get("foto")
    if f:
        return f'<div class="foto" style="width:{w}px;height:{h}px;border-radius:{raio}px;background-image:url({f["arquivo"]})"></div>'
    ini = "".join(x[0] for x in p["nome"].replace(".", "").split()[:2]).upper()
    return f'<div class="foto ini" style="width:{w}px;height:{h}px;border-radius:{raio}px;font-size:{int(h/3)}px">{e(ini)}</div>'


CARGOS_CURTOS = {"DEPUTADO FEDERAL": "dep. federal", "DEPUTADO ESTADUAL": "dep. estadual", "SENADOR": "senador(a)",
                 "GOVERNADOR": "governador(a)", "PREFEITO": "prefeito(a)", "VEREADOR": "vereador(a)",
                 "VICE-PREFEITO": "vice-prefeito(a)", "VICE-GOVERNADOR": "vice-governador(a)"}


def fmt_eleicao(h):
    cargo = CARGOS_CURTOS.get(norm(h.get("cargo")), (h.get("cargo") or "").lower())
    sit = (h.get("situacao") or "").lower()
    sit = "eleito(a)" if sit.startswith("eleito") else sit
    return f'{h.get("ano")} · {cargo} · {h.get("partido")} · {sit}'


def bloco_dados(p, ap, casa):
    total, det = resumo_propostas(ap["pessoas"].get(p["slug"], {}))
    if total is None:
        prop = "1º mandato no Congresso" if not p.get("camara_id") and not p.get("senado_id") else "em apuração"
    else:
        prop = f"{total} ({det})" if det else f"{total}"
    partidos = "".join(f'<span>{e(x)}</span>' + ('<i>→</i>' if k < len(p["partidos"]) - 1 else "")
                       for k, x in enumerate(p["partidos"]))
    hist = [h for h in (ap["pessoas"].get(p["slug"], {}).get("tse") or {}).get("eleicoes", []) if str(h.get("ano")) != "2026"]
    disputas = "<br>".join(e(fmt_eleicao(h)) for h in hist[-4:]) if hist else "Primeira eleição registrada no TSE" if ap["pessoas"].get(p["slug"], {}).get("tse") else "a apurar no TSE"
    linhas = [
        ("Votos 2026", f'{p["votos"] + " · " if p.get("votos") else ""}{p["pct"]} · {p["posicao"]}'),
        ("Trajetória", "<br>".join(e(c) for c in p["cargos"])),
        ("Partidos", f'<div class="chips">{partidos}</div>'),
        ("Eleições antes", disputas),
        ("Propostas próprias", f'{e(prop)} <span style="font-size:20px;color:#7a8a80">PL, PLP e PEC só dele(a)</span>'),
        ("Perfil", e(", ".join(x for x in [p.get("profissao"), f'{p["idade_posse"]} anos na posse' if p.get("idade_posse") else ""] if x))),
    ]
    return "".join(f'<div class="dado"><b>{k}</b><div>{v if k in ("Trajetória", "Partidos", "Propostas próprias", "Eleições antes") else e(v)}</div></div>'
                   for k, v in linhas)


def slides_carrossel(dados, ap, grupo):
    pessoas = dados[grupo]
    casa = "Deputados federais" if grupo == "deputados" else "Senadores"
    n = len(pessoas) + 2
    out = []
    # capa com a foto de todos
    cols = 4 if len(pessoas) > 4 else len(pessoas)
    w = 222 if len(pessoas) > 4 else 380
    h = int(w * 1.25)
    grade = "".join(f'<div style="text-align:center;width:{w}px">{foto_html(p, ap, w, h, 22)}'
                    f'<div style="font-size:{22 if w < 300 else 30}px;font-weight:800;margin-top:8px;color:#fff">{e(p["nome"])}</div></div>'
                    for p in pessoas)
    out.append(("verde", 1080, 1350, topo(1, n, dados["serie"]) + (
        f'<div style="position:absolute;left:56px;right:56px;top:120px">'
        f'<span class="selo" style="font-size:28px">{e(dados["estado"])} · posse em {e(dados["posse"])}</span>'
        f'<h1 style="font-size:66px;margin:22px 0 30px">{e(casa)} eleitos pelo {e(dados["estado"])}</h1>'
        f'<div style="display:grid;grid-template-columns:repeat({cols},{w}px);gap:22px;justify-content:center">{grade}</div>'
        f'<p style="font-size:28px;font-weight:700;margin-top:26px">Arraste e conheça a trajetória de cada um →</p></div>')))
    for i, p in enumerate(pessoas, 2):
        cred = ap["pessoas"].get(p["slug"], {}).get("foto", {}).get("credito", "")
        out.append(("", 1080, 1350, topo(i, n, dados["serie"]) + (
            f'<div style="position:absolute;left:56px;right:56px;top:110px;display:flex;gap:34px;align-items:flex-end">'
            f'{foto_html(p, ap, 330, 410)}<div><span class="selo" style="font-size:24px">{e(p["situacao"])}</span>'
            f'<h1 style="font-size:62px;margin:16px 0 8px">{e(p["nome"])}</h1>'
            f'<div style="font-size:34px;font-weight:800;color:#16703d">{e(p["partido"])} · {e(dados["uf"])}</div>'
            f'<div style="font-size:22px;color:#5b7a66;margin-top:6px">{e(p.get("nome_civil"))}</div></div></div>'
            f'<div style="position:absolute;left:56px;right:56px;top:560px">{bloco_dados(p, ap, grupo)}</div>'
            f'<div class="nota">Fontes: {e("; ".join(p["fontes"]))}</div><div class="cred">{e(cred)}</div>')))
    out.append(("verde", 1080, 1350, topo(n, n, dados["serie"]) + (
        '<div style="position:absolute;left:56px;right:56px;top:200px">'
        '<h1 style="font-size:60px;margin-bottom:36px">Acompanhe o mandato de cada um a partir de 1º de fevereiro</h1>'
        '<div style="background:#fff;color:#0f3d24;border-radius:30px;padding:34px 38px;font-size:36px;font-weight:700;line-height:1.4">'
        'No app do Legiscópio: votos, propostas e presença.<br><b style="color:#0f5a30">www.legiscopio.com.br/baixar</b><br>'
        '<span style="font-size:28px">Grátis · Android e iPhone</span></div>'
        '<p style="font-size:34px;font-weight:800;margin-top:40px">Quem você conhece dessa lista? Comenta aqui 👇</p>'
        '<p style="font-size:28px;font-weight:700;margin-top:26px">Apoie: apoia.se/legiscopio</p>'
        '<p style="font-size:22px;margin-top:40px;color:#d7ecdc">Dados: Câmara dos Deputados, Senado Federal, TSE e imprensa. '
        'Propostas próprias: PL, PLP e PEC em que o parlamentar é o único autor (cálculo do Legiscópio).</p></div>')))
    return out


def telas_youtube(dados, ap):
    todos = [(p, "Deputado(a) federal") for p in dados["deputados"]] + [(p, "Senador(a)") for p in dados["senadores"]]
    out = []
    grade = "".join(f'<div style="text-align:center;width:150px">{foto_html(p, ap, 150, 188, 18)}'
                    f'<div style="font-size:18px;font-weight:800;color:#fff;margin-top:6px">{e(p["nome"])}</div></div>'
                    for p, _ in todos)
    out.append(("verde", 1920, 1080, topo(0, len(todos), dados["serie"]) + (
        f'<div style="position:absolute;left:80px;right:80px;top:130px;text-align:center">'
        f'<span class="selo" style="font-size:30px">Posse em {e(dados["posse"])}</span>'
        f'<h1 style="font-size:84px;margin:26px 0 40px">Quem toma posse pelo {e(dados["estado"])}</h1>'
        f'<div style="display:flex;flex-wrap:wrap;gap:26px;justify-content:center">{grade}</div></div>')))
    for i, (p, cargo) in enumerate(todos, 1):
        cred = ap["pessoas"].get(p["slug"], {}).get("foto", {}).get("credito", "")
        out.append(("", 1920, 1080, topo(i, len(todos), dados["serie"]) + (
            f'<div style="position:absolute;left:80px;top:120px">{foto_html(p, ap, 560, 700)}</div>'
            f'<div style="position:absolute;left:720px;right:80px;top:120px">'
            f'<span class="selo" style="font-size:26px">{e(cargo)} · {e(p["situacao"])}</span>'
            f'<h1 style="font-size:78px;margin:18px 0 6px">{e(p["nome"])}</h1>'
            f'<div style="font-size:40px;font-weight:800;color:#16703d;margin-bottom:28px">{e(p["partido"])} · {e(dados["uf"])}</div>'
            f'{bloco_dados(p, ap, "")}</div><div class="cred">{e(cred)}</div>')))
    return out


def frames_short(dados, ap):
    todos = dados["deputados"] + dados["senadores"]
    out = [("verde", 1080, 1920, (
        '<div style="position:absolute;left:70px;right:70px;top:520px;text-align:center">'
        '<span class="selo" style="font-size:40px">Posse em 1º de fevereiro</span>'
        f'<h1 style="font-size:96px;margin-top:40px">Vamos relembrar quem toma posse no Congresso</h1>'
        f'<p style="font-size:54px;font-weight:800;margin-top:40px">Hoje: {e(dados["estado"])}</p></div>'))]
    for p in todos:
        cargo = "Senado" if p in dados["senadores"] else "Câmara"
        out.append(("verde", 1080, 1920, (
            f'<div style="position:absolute;left:140px;top:300px">{foto_html(p, ap, 800, 1000, 40)}</div>'
            f'<div style="position:absolute;left:60px;right:60px;top:1360px;text-align:center">'
            f'<h1 style="font-size:92px">{e(p["nome"])}</h1>'
            f'<p style="font-size:52px;font-weight:800;margin-top:18px">{e(p["partido"])} · {e(dados["uf"])} · {cargo}</p></div>')))
    out.append(("verde", 1080, 1920, (
        '<div style="position:absolute;left:70px;right:70px;top:600px;text-align:center">'
        '<h1 style="font-size:84px">A história de cada um está no vídeo completo</h1>'
        '<p style="font-size:54px;font-weight:800;margin-top:50px">YouTube: Legiscópio</p>'
        '<p style="font-size:44px;margin-top:40px">App: www.legiscopio.com.br/baixar</p></div>')))
    return out


def renderizar(paginas, prefixo, ext="png"):
    from playwright.sync_api import sync_playwright
    arquivos = []
    for velho in PASTA.glob(f"{prefixo}_*.{ext}"):
        velho.unlink()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for k, (cls, w, h, corpo) in enumerate(paginas, 1):
            pg = b.new_page(viewport={"width": w, "height": h})
            doc = ('<!doctype html><html><head><meta charset="utf-8">'
                   '<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700;800;900&display=swap" rel="stylesheet">'
                   f'<style>{CSS} body{{width:{w}px;height:{h}px}}</style></head><body class="{cls}">{corpo}</body></html>')
            tmp = PASTA / f"_tmp_{prefixo}_{k}.html"
            tmp.write_text(doc, encoding="utf-8")
            pg.goto(tmp.as_uri())
            pg.wait_for_timeout(1200)
            nome = PASTA / f"{prefixo}_{k:02d}.png"
            pg.screenshot(path=str(nome))
            tmp.unlink()
            pg.close()
            arquivos.append(nome)
        b.close()
    return arquivos


def montar_short(frames):
    durs = [3.0] + [2.2] * (len(frames) - 2) + [3.5]
    lista = PASTA / "_short_lista.txt"
    linhas = []
    for f, d in zip(frames, durs):
        linhas += [f"file '{f.name}'", f"duration {d}"]
    linhas.append(f"file '{frames[-1].name}'")
    lista.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    exe = shutil.which("ffmpeg")
    if not exe:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "imageio-ffmpeg"], check=False)
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [exe, "-y", "-f", "concat", "-safe", "0", "-i", lista.name, "-vf", "fps=30,format=yuv420p",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "short_teste.mp4"]
    r = subprocess.run(cmd, cwd=PASTA, capture_output=True, text=True)
    lista.unlink(missing_ok=True)
    log("ffmpeg short:", r.returncode, r.stderr[-400:] if r.returncode else "")


def roteiro(dados, ap):
    L = [f"# Roteiro do vídeo longo (TESTE) — Quem toma posse pelo {dados['estado']}", "",
         "Formato: você narra com a sua voz, sem aparecer. Na tela: a foto e os tópicos de cada parlamentar (arquivos yt_*.png, na ordem).",
         "Tempo sugerido: 30 a 40 s por pessoa. Leia em tom de apresentação, sem opinião. Os números entre colchetes são para conferir.", "",
         "## Abertura (tela yt_01) — ~20 s", "",
         f"\"No dia {dados['posse']}, começa um novo ciclo no Congresso. Neste mês, o Legiscópio vai apresentar, estado por estado, "
         f"quem são os deputados e senadores eleitos que tomam posse. Hoje é a vez do {dados['estado']}: oito deputados federais e dois senadores. "
         "Para cada um, você vai ver a trajetória, os partidos por onde passou e quantas propostas próprias já apresentou no Congresso.\"", ""]
    todos = [(p, "deputado(a) federal") for p in dados["deputados"]] + [(p, "senador(a)") for p in dados["senadores"]]
    for i, (p, cargo) in enumerate(todos, 2):
        total, det = resumo_propostas(ap["pessoas"].get(p["slug"], {}))
        L += [f"## {p['nome']} — {p['partido']} (tela yt_{i:02d})", "",
              f"- **Situação:** {p['situacao']} · {cargo}",
              f"- **Votos em 2026:** {(p['votos'] + ' · ') if p['votos'] else ''}{p['pct']} · {p['posicao']}",
              f"- **Trajetória:** " + "; ".join(p["cargos"]),
              f"- **Partidos:** " + " → ".join(p["partidos"]),
              f"- **Eleições no TSE:** " + ("; ".join(fmt_eleicao(h) for h in (ap["pessoas"].get(p["slug"], {}).get("tse") or {}).get("eleicoes", [])) or "[a apurar]"),
              f"- **Propostas próprias (PL, PLP e PEC só dele/dela):** " + (f"{total}" + (f" ({det})" if det else "") if total is not None else "sem mandato anterior no Congresso / em apuração"),
              f"- **Perfil:** {p.get('profissao') or '[a completar]'}, {p['idade_posse']} anos na posse", "",
              "Sugestão de fala:", "",
              f"\"{p['nome']}, do {p['partido']}, {p['situacao'].lower()}. Teve {p['pct']} dos votos válidos, {p['posicao']}. "
              f"Na trajetória: {'; '.join(p['cargos'])}. "
              + (f"Já passou por {len(p['partidos'])} partidos: {', '.join(p['partidos'])}. " if len(p["partidos"]) > 1 else f"Partido: {p['partidos'][0]}. ")
              + (f"No Congresso, apresentou {total} propostas como único autor.\"" if total is not None else "Vai estrear no Congresso.\""), ""]
    L += ["## Fechamento — ~20 s", "",
          "\"Esses são os parlamentares do Acre que tomam posse em primeiro de fevereiro. A partir daí, dá para acompanhar os votos, "
          "as propostas e a presença de cada um no aplicativo do Legiscópio, de graça, em legiscopio ponto com ponto br barra baixar. "
          "Amanhã tem mais um estado. Se inscreva no canal para não perder. Até a próxima!\"", ""]
    (PASTA / "roteiro_video.md").write_text("\n".join(L), encoding="utf-8")


def main():
    dados_bytes = (PASTA / "dados.json").read_bytes()
    assinatura = hashlib.sha256(dados_bytes + Path(__file__).read_bytes() + VERSAO.encode()).hexdigest()
    marca = PASTA / ".teste_render"
    if marca.exists() and marca.read_text().strip() == assinatura:
        print("série posse: sem mudanças")
        return
    dados = json.loads(dados_bytes.decode("utf-8"))
    try:
        ap = apurar(dados)
    except Exception:  # noqa: BLE001
        log(traceback.format_exc())
        ap = {"pessoas": {}}
    (PASTA / "apuracao.json").write_text(json.dumps(ap, ensure_ascii=False, indent=1), encoding="utf-8")
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "playwright"], check=True)
    subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"], check=False)
    renderizar(slides_carrossel(dados, ap, "deputados"), "deputados")
    renderizar(slides_carrossel(dados, ap, "senadores"), "senadores")
    renderizar(telas_youtube(dados, ap), "yt")
    frames = renderizar(frames_short(dados, ap), "short")
    roteiro(dados, ap)
    try:
        montar_short(frames)
    except Exception as ex:  # noqa: BLE001
        log("short falhou", ex)
    marca.write_text(assinatura + "\n")


try:
    main()
    (PASTA / "erro.txt").unlink(missing_ok=True)
except Exception:  # noqa: BLE001
    traceback.print_exc()
    PASTA.mkdir(parents=True, exist_ok=True)
    (PASTA / "erro.txt").write_text(traceback.format_exc(), encoding="utf-8")
finally:
    if LOG:
        (PASTA / "log.txt").write_text("\n".join(LOG), encoding="utf-8")
    subprocess.run(["git", "add", "-A", str(PASTA)], check=False, cwd=ROOT)
