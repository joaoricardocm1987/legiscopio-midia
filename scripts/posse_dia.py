"""Série "Quem toma posse em 2027": gera tudo de UM dia do calendário (config/serie_posse_2027.json).

Uso: python scripts/posse_dia.py 05            (dia de janeiro)   ou   python scripts/posse_dia.py --proximos 3
Grava em posts/serie-posse-2027/dias/<DD>-<uf>[-<parte>]/:
  dados.json, apuracao.json, fotos/, carrossel de deputados (dep<k>_NN.png, até 20 slides cada),
  carrossel de senadores (sen_NN.png, no último dia do estado), telas do vídeo (yt_NN.png), capa_video.png,
  thumb.jpg, lupa/video.json (+ video.mp4 narrado pela Lupa), short.mp4, legendas.json e pronto.txt.

Reaproveita as funções testadas no gerador do Acre (artes/src/serie_posse_teste_ac.py).
"""
import json
import subprocess
import sys
import time
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
BASE = ROOT / "posts" / "serie-posse-2027"
CAL = ROOT / "config" / "serie_posse_2027.json"

PREP = {"AC": "pelo", "AL": "por", "AP": "pelo", "AM": "pelo", "BA": "pela", "CE": "pelo", "DF": "pelo",
        "ES": "pelo", "GO": "por", "MA": "pelo", "MT": "pelo", "MS": "pelo", "MG": "por", "PA": "pelo",
        "PB": "pela", "PR": "pelo", "PE": "por", "PI": "pelo", "RJ": "pelo", "RN": "pelo", "RS": "pelo",
        "RO": "por", "RR": "por", "SC": "por", "SP": "por", "SE": "por", "TO": "pelo"}
ART = {"pelo": "do", "pela": "da", "por": "de"}
FALADO = {"PCdoB": "PC do B", "UNIÃO": "União Brasil", "REPUBLICANOS": "Republicanos", "PODE": "Podemos",
          "CIDADANIA": "Cidadania", "SOLIDARIEDADE": "Solidariedade", "AVANTE": "Avante", "NOVO": "Novo",
          "PATRIOTA": "Patriota", "MOBILIZA": "Mobiliza", "AGIR": "Agir", "REDE": "Rede"}


def falado(sigla):
    return FALADO.get(sigla, sigla)


GENERO_ELEICAO = '''sit = ("eleita" if fem else "eleito") if sit.startswith("eleito") else sit
    if fem:
        sit = sit.replace("não eleito", "não eleita")
    cargo = cargo.replace("o(a)", "a" if fem else "o").replace("(a)", "a" if fem else "")'''


def base_gerador():
    """Carrega as funções do gerador do Acre sem executar o main dele."""
    src = (ROOT / "artes" / "src" / "serie_posse_teste_ac.py").read_text(encoding="utf-8")
    src = src[: src.index("\ntry:\n    main()")]
    src = src.replace('eleitos pelo {e(dados["estado"])}', 'eleitos {e(dados["estado_prep"])}')
    src = src.replace('Quem toma posse pelo {e(dados["estado"])}', 'Quem toma posse {e(dados["estado_prep"])}')
    # concordância de gênero (p["fem"] é preenchido em dados_do_dia)
    src = src.replace("def fmt_eleicao(h):", "def fmt_eleicao(h, fem=False):")
    src = src.replace('sit = "eleito(a)" if sit.startswith("eleito") else sit', GENERO_ELEICAO)
    src = src.replace("e(fmt_eleicao(h)) for h in hist[-4:]", "e(fmt_eleicao(h, p.get('fem'))) for h in hist[-4:]")
    src = src.replace("PL, PLP e PEC só dele(a)", '{"PL, PLP e PEC só dela" if p.get("fem") else "PL, PLP e PEC só dele"}')
    g = types.ModuleType("posse_base")
    g.__file__ = str(ROOT / "artes" / "src" / "serie_posse_teste_ac.py")
    exec(compile(src, "posse_base", "exec"), g.__dict__)
    return g


G = base_gerador()
_fmt_orig = G.fmt_eleicao


def _fmt(h, fem=False):
    h = dict(h)
    st = (h.get("situacao") or "").lower()
    if st in ("média", "media", "qp") or st.startswith("eleito"):
        h["situacao"] = "Eleito"
    return _fmt_orig(h, fem)


G.fmt_eleicao = _fmt


# ---------------------------------------------------------------- dados do dia

def dados_do_dia(item):
    uf = item["uf"]
    est = json.loads((BASE / "estados" / uf / "dados.json").read_text(encoding="utf-8"))
    ini, fim = item["deputados"]
    prep = PREP[uf]
    d = {k: v for k, v in est.items() if k not in ("deputados", "senadores", "totais")}
    d["estado_prep"] = f"{prep} {est['estado']}"
    d["estado_art"] = f"{ART[prep]} {est['estado']}"
    d["deputados"] = est["deputados"][ini:fim]
    d["senadores"] = est["senadores"] if item.get("senadores") else []
    em = {"do": "no", "da": "na", "de": "em"}[ART[prep]] + " " + est["estado"]
    for p in d["deputados"] + d["senadores"]:
        p["fem"] = p.get("posicao", "").split(" ")[0].endswith("ª")
        p["posicao"] = p.get("posicao", "").replace(f" ao Senado no {uf}", f" ao Senado {em}").replace(f" do {uf}", f" {d['estado_art']}")
        p["fontes"] = ["TSE"] + (["Câmara dos Deputados"] if p.get("camara_id") else []) + (["Senado Federal"] if p.get("senado_id") else [])
    for p in d["senadores"]:
        if any(a >= 2023 for a in p.get("anos_camara", [])) and not p.get("senado_id"):
            p["situacao"] = "Vai da Câmara para o Senado"
    d["parte"] = item.get("parte")
    d["n_deputados_estado"] = len(est["deputados"])
    d["faixa"] = [ini + 1, min(fim, len(est["deputados"]))]
    return d


_ID_2026 = None


def foto_tse(p, uf, cargo):
    """Foto da candidatura de 2026 no TSE (usada quando a foto oficial da Câmara é de um mandato antigo)."""
    global _ID_2026
    if _ID_2026 is None:
        _ID_2026 = G.tse_eleicao_2026()
    c, det = G.tse_candidato(_ID_2026, cargo, p["nome"], uf)
    return det.get("fotoUrl") or f"https://divulgacandcontas.tse.jus.br/divulga/rest/arquivo/img/{_ID_2026}/{c['id']}/{uf}"


def baixar_foto(p, pasta, uf=None, cargo=6):
    destino = pasta / "fotos" / f"{p['slug']}.jpg"
    destino.parent.mkdir(exist_ok=True)
    f = dict(p.get("foto") or {})
    antigo = f.get("camara") and max(p.get("anos_camara") or [0]) < 2023
    if antigo and uf:
        try:
            f = {"url": foto_tse(p, uf, cargo)}
        except Exception as ex:  # noqa: BLE001
            G.log("foto TSE falhou; fica a da Câmara", p["slug"], ex)
    if f.get("camara"):
        url, cred = f"https://www.camara.leg.br/internet/deputado/bandep/{f['camara']}.jpg", "Foto: Câmara dos Deputados"
    elif f.get("senado"):
        url, cred = f"https://www.senado.leg.br/senadores/img/fotos-oficiais/senador{f['senado']}.jpg", "Foto: Senado Federal"
    elif f.get("url"):
        url, cred = f["url"], "Foto: TSE (DivulgaCandContas)"
    else:
        raise RuntimeError("sem fonte de foto")
    if not destino.exists():
        destino.write_bytes(G.get(url, binario=True))
    return {"arquivo": f"fotos/{destino.name}", "credito": cred, "url": url}


def ultimo_mandato(anos):
    """Só os anos da legislatura mais recente (limita a contagem de propostas a 4 anos)."""
    if not anos:
        return []
    fim = max(anos)
    ini = 2023 if fim >= 2023 else fim - (fim - 1999) % 4
    return [a for a in anos if a >= ini]


def apurar(dados, pasta):
    antigo = {}
    try:
        antigo = json.loads((pasta / "apuracao.json").read_text(encoding="utf-8")).get("pessoas", {})
    except Exception:  # noqa: BLE001
        pass
    ap = {"gerado_em": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), "pessoas": {}}
    for p in dados["deputados"] + dados["senadores"]:
        velho = antigo.get(p["slug"], {})
        r = {"tse": {"eleicoes": p.get("eleicoes_tse", [])}}
        try:
            cargo = 5 if p in dados["senadores"] else 6
            r["foto"] = velho.get("foto") if velho.get("foto") and (pasta / velho["foto"]["arquivo"]).exists() else baixar_foto(p, pasta, dados["uf"], cargo)
        except Exception as ex:  # noqa: BLE001
            G.log("foto falhou", p["slug"], ex)
        anos = ultimo_mandato(p.get("anos_camara", []))
        if velho.get("camara") and not velho["camara"].get("parcial"):
            r["camara"] = velho["camara"]
        elif p.get("camara_id") and anos:
            try:
                r["camara"] = G.propostas_camara(p["camara_id"], anos)
            except Exception as ex:  # noqa: BLE001
                G.log("câmara falhou", p["slug"], ex)
        if velho.get("senado"):
            r["senado"] = velho["senado"]
        elif p.get("senado_id"):
            try:
                r["senado"] = G.propostas_senado(p["senado_id"])
            except Exception as ex:  # noqa: BLE001
                G.log("senado falhou", p["slug"], ex)
        ap["pessoas"][p["slug"]] = r
        # salva a cada pessoa: se o dia for interrompido, a próxima tentativa continua daqui
        parcial = dict(ap, pessoas={**antigo, **ap["pessoas"]})
        (pasta / "apuracao.json").write_text(json.dumps(parcial, ensure_ascii=False, indent=1), encoding="utf-8")
    (pasta / "_senado_autorias_bruto.json").unlink(missing_ok=True)
    return ap


# ---------------------------------------------------------------- artes

def carrosseis(dados, ap):
    """Deputados em blocos iguais de até 18 pessoas (capa + 18 + final = 20 slides, limite do Instagram).
    Ex.: 39 deputados -> 13 + 13 + 13, em vez de 18 + 18 + 3."""
    blocos = []
    deps = dados["deputados"]
    qtd = max(1, -(-len(deps) // 18))
    tam = -(-len(deps) // qtd) if deps else 0
    for k in range(0, len(deps), tam or 1):
        sub = dict(dados, deputados=deps[k:k + tam])
        blocos.append((f"dep{len(blocos) + 1}", G.slides_carrossel(ajustar_capa(sub), ap, "deputados"), len(sub["deputados"])))
    if dados["senadores"]:
        blocos.append(("sen", G.slides_carrossel(dados, ap, "senadores"), len(dados["senadores"])))
    return blocos


def ajustar_capa(sub):
    return sub


def _grade_capa(slides, n):
    """Ajusta a grade de fotos da capa do carrossel ao número de pessoas, com linhas equilibradas e centralizadas
    (ex.: 13 pessoas = 5 + 5 + 3, em vez de 6 + 6 + 1)."""
    if n <= 4:
        return slides
    maxcols = 4 if n <= 12 else 6
    linhas = -(-n // maxcols)
    cols = -(-n // linhas)
    w = {3: 222, 4: 190, 5: 165, 6: 150}.get(cols, 150)
    cls, ww, hh, corpo = slides[0]
    corpo = corpo.replace("display:grid;grid-template-columns:repeat(4,222px);gap:22px;justify-content:center",
                          f"display:flex;flex-wrap:wrap;gap:22px;justify-content:center;max-width:{cols * w + (cols - 1) * 22}px;margin:0 auto")
    corpo = corpo.replace("width:222px;height:277px", f"width:{w}px;height:{int(w * 1.25)}px")
    corpo = corpo.replace('style="text-align:center;width:222px"', f'style="text-align:center;width:{w}px"')
    if w < 190:
        corpo = corpo.replace("font-size:22px;font-weight:800;margin-top:8px", "font-size:17px;font-weight:800;margin-top:4px")
    slides[0] = (cls, ww, hh, corpo)
    return slides


def falas(dados, ap):
    total = len(dados["deputados"]) + len(dados["senadores"])
    parte = dados.get("parte")
    if parte:
        a, b = dados["faixa"]
        hoje = (f"Hoje é a vez {dados['estado_art']}, parte {parte[0]} de {parte[1]}: "
                f"os deputados federais do {a}º ao {b}º mais votados"
                + (", e os dois senadores eleitos." if dados["senadores"] else "."))
    else:
        hoje = (f"Hoje é a vez {dados['estado_art']}: {len(dados['deputados'])} deputados federais"
                + (f" e {len(dados['senadores'])} senadores." if dados["senadores"] else "."))
    abertura = ("No dia primeiro de fevereiro de 2027, começa um novo ciclo no Congresso Nacional. Durante este mês, "
                "o Legiscópio apresenta, estado por estado, quem são os deputados federais e os senadores eleitos que tomam posse. "
                + hoje)
    out = [(abertura, "capa"), ("Eu sou a Lupa, do Legiscópio. Para cada um, você vai ver a trajetória, os partidos por onde passou "
                                "e quantas propostas próprias apresentou no último mandato no Congresso. Vamos lá.", "yt_01.png")]
    todos = [(p, "dep") for p in dados["deputados"]] + [(p, "sen") for p in dados["senadores"]]
    for i, (p, casa) in enumerate(todos, 2):
        fem = p["posicao"].split(" ")[0].endswith("ª")
        o, a_ = ("a", "a") if fem else ("o", "o")
        partes = []
        pre = "Agora, o Senado. " if casa == "sen" and (i == len(dados["deputados"]) + 2) else ""
        sit = p["situacao"].lower()
        if casa == "dep":
            verbo = {"reeleito": "foi reeleito", "reeleita": "foi reeleita"}.get(sit)
            if verbo:
                partes.append(f"{pre}{p['nome']}, do {falado(p['partido'])}, {verbo} com {p['votos']} votos.")
            elif sit.startswith("era suplente"):
                partes.append(f"{pre}{p['nome']}, do {falado(p['partido'])}, exerceu o mandato atual como suplente e agora foi eleit{o} com {p['votos']} votos.")
            elif sit.startswith("volta"):
                partes.append(f"{pre}{p['nome']}, do {falado(p['partido'])}, volta à Câmara com {p['votos']} votos.")
            else:
                partes.append(f"{pre}{p['nome']}, do {falado(p['partido'])}, teve {p['votos']} votos e vai estrear na Câmara.")
        else:
            cargo = "senadora" if fem else "senador"
            if sit.startswith("vai da câmara"):
                partes.append(f"{pre}{p['nome']}, do {falado(p['partido'])}, deixa a Câmara: foi eleit{o} {cargo} com {p['votos']} votos.")
            else:
                partes.append(f"{pre}{p['nome']}, do {falado(p['partido'])}, foi {'reeleit' + o + ' ' if sit.startswith('reeleit') else 'eleit' + o + ' '}{cargo} com {p['votos']} votos.")
        if p.get("profissao"):
            partes.append(f"Profissão declarada à Justiça Eleitoral: {p['profissao'].lower()}.")
        cargos = [c for c in p.get("cargos", []) if not c.lower().startswith(("deputado federal (2023", "deputada federal (2023"))]
        if cargos:
            partes.append("Na trajetória: " + "; ".join(cargos) + ".")
        ps = p.get("partidos", [])
        if len(ps) > 1:
            antes = [falado(x) for x in ps[:-1]][-3:]
            partes.append(f"Antes do {falado(ps[-1])}, passou por " + (antes[0] if len(antes) == 1 else ", ".join(antes[:-1]) + " e " + antes[-1]) + ".")
        total_p, _ = G.resumo_propostas(ap["pessoas"].get(p["slug"], {}))
        if total_p is None:
            if not p.get("camara_id") and not p.get("senado_id"):
                partes.append("Como ainda não teve mandato no Congresso, não tem propostas por lá.")
        else:
            partes.append(f"No último mandato, apresentou {total_p} {'proposta' if total_p == 1 else 'propostas'} como únic{a_} autor{'a' if fem else ''}.")
        out.append((" ".join(partes), f"yt_{i:02d}.png"))
    fecho = (f"Esses são os eleitos {dados['estado_art']} que tomam posse em primeiro de fevereiro. A partir daí, você acompanha os votos, "
             "as propostas e a presença de cada um no aplicativo do Legiscópio, de graça, para Android e iPhone: é só acessar "
             "legiscopio ponto com ponto br barra baixar.")
    return out, fecho, total


def video_json(dados, ap, pasta):
    rel = pasta.relative_to(ROOT).as_posix()
    cenas_txt, fecho, _ = falas(dados, ap)
    cenas = []
    for fala, tela in cenas_txt:
        if tela == "capa":
            cenas.append({"fala": fala, "visual": {"tipo": "imagem", "arquivo": f"{rel}/capa_video.png", "tela_cheia": True}})
        else:
            cenas.append({"fala": fala, "visual": {"tipo": "imagem", "arquivo": f"{rel}/{tela}"}})
    cenas.append({"fala": fecho, "visual": {"tipo": "redes", "titulo": "Siga o Legiscópio",
                  "itens": [["Instagram", "@legiscopio"], ["TikTok", "@legiscopio"], ["Site", "legiscopio.com.br"]],
                  "app": True, "app_texto": "Baixe: www.legiscopio.com.br/baixar"}})
    cenas.append({"fala": "Amanhã tem mais. Se você gostou, se inscreve no canal e compartilha com quem também quer saber quem "
                          "representa o seu estado. O Legiscópio é independente e gratuito, e você pode apoiar em apoia ponto se barra "
                          "legiscopio. Até a próxima!", "visual": {"tipo": "fim"}})
    v = {"voz": "pt-BR-FranciscaNeural", "velocidade": "-5%", "cta_pos": "abertura",
         "thumb": {"linha1": "Quem toma posse", "linha2": dados["estado"], "destaque": "2027"}, "cenas": cenas}
    (pasta / "lupa").mkdir(exist_ok=True)
    (pasta / "lupa" / "video.json").write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding="utf-8")


def gerar_dia(item, com_video=True):
    nome = f"{item['dia']:02d}-{item['uf'].lower()}" + (f"-{item['parte'][0]}" if item.get("parte") else "")
    pasta = BASE / "dias" / nome
    pasta.mkdir(parents=True, exist_ok=True)
    G.PASTA = pasta
    G.LOG.clear()
    G.INICIO = time.time()
    dados = dados_do_dia(item)
    (pasta / "dados.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    ap = apurar(dados, pasta)
    (pasta / "apuracao.json").write_text(json.dumps(ap, ensure_ascii=False, indent=1), encoding="utf-8")
    if dados.get("parte"):
        dados["serie"] = f"QUEM TOMA POSSE EM 2027 · PARTE {dados['parte'][0]}/{dados['parte'][1]}"
    for antigo in list(pasta.glob("dep*_*.png")) + list(pasta.glob("sen_*.png")):
        antigo.unlink()  # se a divisão dos carrosséis mudou, não sobra slide velho
    for prefixo, slides, n in carrosseis(dados, ap):
        G.renderizar(_grade_capa(slides, n), prefixo)
    import hashlib

    def _hash_telas():
        return hashlib.sha256(b"".join(f.read_bytes() for f in sorted(pasta.glob("yt_*.png")))).hexdigest()

    telas_antes = _hash_telas()
    G.renderizar(G.telas_youtube(dados, ap), "yt")
    telas_mudaram = _hash_telas() != telas_antes
    frames = G.renderizar(G.frames_short(dados, ap), "short")
    try:
        G.montar_short(frames)
        (pasta / "short_teste.mp4").rename(pasta / "short.mp4")
    except Exception as ex:  # noqa: BLE001
        G.log("short falhou", ex)
    import capa_posse
    capa_posse.gerar(pasta)
    video_json(dados, ap, pasta)
    if com_video:
        import video_longo
        # as telas (yt_NN.png) podem ter mudado mesmo com o mesmo roteiro: aí força renderizar de novo
        if telas_mudaram:
            (pasta / "lupa" / ".video_render").unlink(missing_ok=True)
        video_longo.gerar(pasta / "lupa" / "video.json")
    (pasta / "log.txt").write_text("\n".join(G.LOG), encoding="utf-8")
    (pasta / "pronto.txt").write_text(time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()) + "\n", encoding="utf-8")
    return pasta


def calendario():
    return json.loads(CAL.read_text(encoding="utf-8"))["dias"]


if __name__ == "__main__":
    args = sys.argv[1:]
    itens = calendario()
    if args and args[0] == "--proximos":
        alvo = [i for i in itens if not any((BASE / "dias").glob(f"{i['dia']:02d}-*/pronto.txt"))][: int(args[1])]
    else:
        alvo = [i for i in itens if i["dia"] in {int(a) for a in args if a.isdigit()}]
    for item in alvo:
        print("gerando dia", item["dia"], item["uf"], flush=True)
        gerar_dia(item, com_video="--sem-video" not in args)
