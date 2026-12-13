"""Coletor da série "Quem toma posse em 2027": eleitos de cada estado a partir das fontes oficiais.

Uso: python scripts/posse_coletor.py AC SP ...   (sem argumentos = os 27 estados)
Grava posts/serie-posse-2027/estados/<UF>/dados.json (mesmo formato do teste do Acre) e um resumo em
posts/serie-posse-2027/estados/coleta_log.txt.

Fontes: TSE (resultados oficiais e DivulgaCandContas), Câmara dos Deputados e Senado Federal (dados abertos).
Só guarda dados públicos usados nas artes (nome, partido, votos, nascimento, naturalidade, ocupação,
eleições anteriores). NUNCA guarda CPF, bens, e-mails, título de eleitor, cor/raça ou estado civil.
Campos de texto livre (trajetória) saem montados a partir das eleições do TSE e dos mandatos no Congresso
e devem ser revisados antes de publicar.
"""
import json
import sys
import time
import unicodedata
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAIDA = ROOT / "posts" / "serie-posse-2027" / "estados"
UFS = ["AC", "AL", "AM", "AP", "BA", "CE", "DF", "ES", "GO", "MA", "MG", "MS", "MT", "PA", "PB", "PE", "PI", "PR",
       "RJ", "RN", "RO", "RR", "RS", "SC", "SE", "SP", "TO"]
NOMES_UF = {"AC": "Acre", "AL": "Alagoas", "AM": "Amazonas", "AP": "Amapá", "BA": "Bahia", "CE": "Ceará",
            "DF": "Distrito Federal", "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão", "MG": "Minas Gerais",
            "MS": "Mato Grosso do Sul", "MT": "Mato Grosso", "PA": "Pará", "PB": "Paraíba", "PE": "Pernambuco",
            "PI": "Piauí", "PR": "Paraná", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte", "RO": "Rondônia",
            "RR": "Roraima", "RS": "Rio Grande do Sul", "SC": "Santa Catarina", "SE": "Sergipe", "SP": "São Paulo",
            "TO": "Tocantins"}
ID_ELEICAO = "20322002026"          # DivulgaCand: Eleição Geral Federal 2026
CD_RESULTADO = "6259"                # resultados.tse.jus.br: Eleição Ordinária Estadual 2026 1º turno
CAMARA = "https://dadosabertos.camara.leg.br/api/v2"
LEG_ANOS = {57: (2023, 2027), 56: (2019, 2023), 55: (2015, 2019), 54: (2011, 2015), 53: (2007, 2011),
            52: (2003, 2007), 51: (1999, 2003)}
LOG = []


def log(*a):
    m = " ".join(str(x) for x in a)
    print(m, flush=True)
    LOG.append(m)


def get(url, tentativas=4):
    for t in range(tentativas):
        try:
            req = urllib.request.Request(url, headers={"Accept": "application/json",
                                                       "User-Agent": "Mozilla/5.0 (legiscopio-midia)"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as ex:  # noqa: BLE001
            if t == tentativas - 1:
                raise
            time.sleep(2 * (t + 1))
            log("  nova tentativa", url, ex)


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().upper()
    s = s.replace(".", " ").replace("-", " ")
    return " ".join(w for w in s.split() if w not in {"DR", "DRA", "DE", "DA", "DO", "DOS", "DAS", "E"})


def titulo(s):
    pequenas = {"de", "da", "do", "dos", "das", "e"}
    out = []
    for k, w in enumerate((s or "").lower().split()):
        out.append(w if (k and w in pequenas) else w[:1].upper() + w[1:])
    return " ".join(out)


def fmt_int(v):
    return f"{int(v):,}".replace(",", ".")


# ---------------------------------------------------------------- TSE

def resultados(uf, cargo):
    """{numero: {votos, pct, eleito, situacao, nome}} e totais (arquivo -u.json de resultados.tse.jus.br)."""
    u = uf.lower()
    url = (f"https://resultados.tse.jus.br/oficial/ele2026/{CD_RESULTADO}/dados/{u}/"
           f"{u}-c{cargo:04d}-e{int(CD_RESULTADO):06d}-u.json")
    try:
        j = get(url)
    except Exception as ex:  # noqa: BLE001
        log("  resultados indisponíveis", url, ex)
        return {}, {"url": url, "erro": str(ex)}
    cands = []
    CHAVES_VOTO = ("vap", "v", "qtv", "tv", "vot")

    def achar(o):
        if isinstance(o, dict):
            if "n" in o and any(k in o for k in CHAVES_VOTO) and str(o.get("n", "")).isdigit() and len(str(o["n"])) >= 2:
                cands.append(o)
            for v in o.values():
                achar(v)
        elif isinstance(o, list):
            for v in o:
                achar(v)
    achar(j)
    if cands:
        log("  exemplo de candidato no arquivo:", json.dumps({k: v for k, v in cands[0].items() if not isinstance(v, (list, dict))}, ensure_ascii=False)[:400])
    else:
        log("  nenhum candidato reconhecido; trecho:", json.dumps(j.get("carg", j), ensure_ascii=False)[:1500])
    out = {}
    for c in cands:
        votos = next((c[k] for k in CHAVES_VOTO if k in c), 0)
        st = (c.get("st") or c.get("dvt") or "")
        eleito = (str(c.get("e", "")).lower() == "s") or ("eleito" in st.lower() and "não" not in st.lower())
        out[str(c["n"])] = {"votos": int(str(votos or 0).replace(".", "") or 0), "pct": c.get("pvap") or c.get("pv") or "",
                            "eleito": eleito, "situacao": st, "nome": c.get("nm") or ""}
    tot = {"url": url, "dt": j.get("dt") or j.get("dg")}
    return out, tot


def divulgacand(uf, cargo):
    base = "https://divulgacandcontas.tse.jus.br/divulga/rest/v1/candidatura"
    lst = get(f"{base}/listar/2026/{uf}/{ID_ELEICAO}/{cargo}/candidatos").get("candidatos", [])
    return {str(c.get("numero")): c for c in lst}


def detalhe(uf, cand_id):
    base = "https://divulgacandcontas.tse.jus.br/divulga/rest/v1/candidatura"
    return get(f"{base}/buscar/2026/{uf}/{ID_ELEICAO}/candidato/{cand_id}")


CARGO_FEM = {"Deputado Federal": "Deputada federal", "Deputado Estadual": "Deputada estadual",
             "Deputado Distrital": "Deputada distrital", "Senador": "Senadora", "Governador": "Governadora",
             "Vice-governador": "Vice-governadora", "Prefeito": "Prefeita", "Vice-prefeito": "Vice-prefeita",
             "Vereador": "Vereadora", "Presidente": "Presidenta"}


def eleicoes(det):
    out = []
    for e in det.get("eleicoesAnteriores") or []:
        try:
            ano = int(e.get("nrAno"))
        except Exception:  # noqa: BLE001
            continue
        if ano >= 2026:
            continue
        out.append({"ano": ano, "cargo": e.get("cargo") or "", "partido": e.get("partido") or "",
                    "situacao": e.get("situacaoTotalizacao") or "", "local": titulo(e.get("local") or "")})
    return sorted(out, key=lambda x: x["ano"])


def cargos_eleitos(hist, feminino):
    """Cargos ganhos em eleições anteriores, para a linha "Trajetória" (texto a revisar)."""
    out = []
    for e in hist:
        st = e["situacao"].lower()
        if "eleito" not in st or "não" in st or "nao" in st:
            continue
        cargo = e["cargo"]
        if feminino:
            cargo = CARGO_FEM.get(cargo, cargo)
        cargo = cargo[:1].upper() + cargo[1:].lower()
        local = ""
        if any(x in e["cargo"].lower() for x in ("prefeito", "vereador")):
            local = f" de {e['local']}"
        out.append(f"{cargo}{local} (eleito{'a' if feminino else ''} em {e['ano']})")
    return out


def partidos(hist, atual):
    seq = []
    for e in hist:
        if e["partido"] and (not seq or seq[-1] != e["partido"]):
            seq.append(e["partido"])
    if not seq or seq[-1] != atual:
        seq.append(atual)
    return seq


# ---------------------------------------------------------------- Câmara e Senado

_cam_cache = {}


def deputados_uf(uf, leg):
    if (uf, leg) not in _cam_cache:
        try:
            _cam_cache[(uf, leg)] = get(f"{CAMARA}/deputados?siglaUf={uf}&idLegislatura={leg}&itens=100").get("dados", [])
        except Exception as ex:  # noqa: BLE001
            log("  câmara falhou", uf, leg, ex)
            _cam_cache[(uf, leg)] = []
    return _cam_cache[(uf, leg)]


_det_cam = {}


def nome_civil_camara(dep_id):
    if dep_id not in _det_cam:
        try:
            _det_cam[dep_id] = get(f"{CAMARA}/deputados/{dep_id}")["dados"].get("nomeCivil") or ""
        except Exception:  # noqa: BLE001
            _det_cam[dep_id] = ""
    return _det_cam[dep_id]


def achar_camara(uf, nome_urna, nome_civil):
    """(camara_id, [legislaturas]) comparando nome parlamentar e, se preciso, nome civil."""
    alvo_u, alvo_c = norm(nome_urna), norm(nome_civil)
    dep_id, legs = None, []
    for leg in sorted(LEG_ANOS, reverse=True):
        for d in deputados_uf(uf, leg):
            ok = (dep_id and d["id"] == dep_id) or norm(d.get("nome")) == alvo_u
            if not ok and not dep_id:
                nn = set(norm(d.get("nome")).split())
                if nn and nn <= set(alvo_c.split()) and norm(nome_civil_camara(d["id"])) == alvo_c:
                    ok = True
            if ok:
                dep_id = d["id"]
                legs.append(leg)
                break
    return dep_id, sorted(legs)


_senado = None


def senadores_atuais():
    global _senado
    if _senado is None:
        try:
            j = get("https://legis.senado.leg.br/dadosabertos/senador/lista/atual.json")
            ps = j["ListaParlamentarEmExercicio"]["Parlamentares"]["Parlamentar"]
            _senado = [{"cod": p["IdentificacaoParlamentar"]["CodigoParlamentar"],
                        "nome": p["IdentificacaoParlamentar"]["NomeParlamentar"],
                        "civil": p["IdentificacaoParlamentar"].get("NomeCompletoParlamentar", ""),
                        "uf": p["IdentificacaoParlamentar"].get("UfParlamentar"),
                        "fim": ((p.get("Mandato") or {}).get("SegundaLegislaturaDoMandato") or {}).get("DataFim", "")}
                       for p in ps]
        except Exception as ex:  # noqa: BLE001
            log("  senado falhou", ex)
            _senado = []
    return _senado


def achar_senado(uf, nome_urna, nome_civil):
    for s in senadores_atuais():
        if s["uf"] == uf and (norm(s["nome"]) == norm(nome_urna) or norm(s["civil"]) == norm(nome_civil)):
            return s
    return None


# ---------------------------------------------------------------- montagem

def pessoa(uf, num, res, cand, cargo, posicao, feminino_hint=None):
    det = detalhe(uf, cand["id"])
    hist = eleicoes(det)
    fem = (det.get("descricaoSexo") or "").upper().startswith("FEM")
    nome_urna = det.get("nomeUrna") or cand.get("nomeUrna") or ""
    nome_civil = det.get("nomeCompleto") or ""
    partido = (det.get("partido") or {}).get("sigla") or ""
    nasc = det.get("dataDeNascimento") or ""
    idade = None
    if nasc:
        a, m, d = (int(x) for x in nasc.split("-"))
        idade = 2027 - a - (1 if (m, d) > (2, 1) else 0)
    natural = titulo(det.get("nomeMunicipioNascimento") or "")
    if det.get("sgUfNascimento"):
        natural = f"{natural} ({det['sgUfNascimento']})" if natural else det["sgUfNascimento"]
    ocup = det.get("ocupacao") or ""
    if any(x in ocup.lower() for x in ("deputad", "senador", "vereador", "prefeit", "governador")):
        ocup = ""  # ocupação atual é o próprio mandato; profissão fica a completar
    cam_id, legs = achar_camara(uf, nome_urna, nome_civil)
    sen = achar_senado(uf, nome_urna, nome_civil) if cargo == "sen" else None
    a = "a" if fem else ""
    if cargo == "dep":
        if 57 in legs:
            situacao = f"Reeleit{'a' if fem else 'o'}"
        elif legs:
            situacao = "Volta à Câmara"
        else:
            situacao = f"Novat{'a' if fem else 'o'} na Câmara"
        pos = f"{posicao}{'ª' if fem else 'º'} mais votad{'a' if fem else 'o'} do {uf}"
    else:
        if sen:
            situacao = f"Reeleit{'a' if fem else 'o'}"
        elif legs:
            situacao = "Volta ao Congresso"
        else:
            situacao = "Estreia no Congresso"
        pos = f"{posicao}{'ª' if fem else 'º'} mais votad{'a' if fem else 'o'} ao Senado no {uf}"
    cargos = cargos_eleitos(hist, fem)
    for leg in legs:
        ini, fim = LEG_ANOS[leg]
        rot = f"Deputad{'a' if fem else 'o'} federal ({ini}–{fim})"
        if rot not in cargos:
            cargos.append(rot)
    if sen:
        cargos.append(f"Senador{a} (mandato atual)")
    slug = "-".join(norm(nome_urna).lower().split())
    p = {"slug": slug, "nome": titulo(nome_urna), "nome_civil": titulo(nome_civil), "partido": partido,
         "situacao": situacao, "votos": fmt_int(res["votos"]) if res["votos"] else "", "pct": (res["pct"] + "%") if res["pct"] else "",
         "posicao": pos, "nascimento": "/".join(reversed(nasc.split("-"))) if nasc else "", "idade_posse": idade,
         "naturalidade": natural, "profissao": titulo(ocup).capitalize() if ocup else "", "cargos": cargos,
         "partidos": partidos(hist, partido), "eleicoes_tse": hist, "camara_id": cam_id,
         "anos_camara": [y for leg in legs for y in range(LEG_ANOS[leg][0], LEG_ANOS[leg][1])],
         "foto": ({"camara": cam_id} if cam_id and cargo == "dep" else
                  {"senado": int(sen["cod"])} if sen else {"url": det.get("fotoUrl")}),
         "fontes": ["TSE (resultados oficiais e DivulgaCandContas)"] +
                   (["Câmara dos Deputados (dados abertos)"] if cam_id else []) +
                   (["Senado Federal (dados abertos)"] if sen else []),
         "revisar": ["trajetória montada automaticamente (TSE + mandatos)"] + ([] if ocup else ["profissão"])}
    if sen:
        p["senado_id"] = int(sen["cod"])
    return p


def coletar(uf):
    log(f"== {uf}")
    dados = {"serie": "QUEM TOMA POSSE EM 2027", "uf": uf, "estado": NOMES_UF[uf], "posse": "1º de fevereiro de 2027",
             "observacao": "Coletado automaticamente das fontes oficiais. Ordem: votação em 2026. Revisar antes de publicar.",
             "deputados": [], "senadores": [], "totais": {}}
    for cargo, cd in (("dep", 6), ("sen", 5)):
        res, tot = resultados(uf, cd)
        dc = divulgacand(uf, cd)
        eleitos = sorted([(n, r) for n, r in res.items() if r["eleito"]], key=lambda x: -x[1]["votos"])
        if not eleitos:
            log(f"  {uf} {cargo}: sem votos do arquivo de resultados; usando a totalização do DivulgaCand")
            eleitos = [(n, {"votos": 0, "pct": "", "eleito": True, "situacao": c.get("descricaoTotalizacao"),
                            "nome": c.get("nomeUrna")}) for n, c in dc.items()
                       if "eleito" in (c.get("descricaoTotalizacao") or "").lower()
                       and "não" not in (c.get("descricaoTotalizacao") or "").lower()]
        dados["totais"][cargo] = {**tot, "eleitos": len(eleitos)}
        for k, (n, r) in enumerate(eleitos, 1):
            c = dc.get(n)
            if not c:
                log(f"  {uf} {cargo} número {n} ({r['nome']}) não achado no DivulgaCand")
                continue
            try:
                dados["deputados" if cargo == "dep" else "senadores"].append(pessoa(uf, n, r, c, cargo, k))
            except Exception as ex:  # noqa: BLE001
                log(f"  {uf} {cargo} {r['nome']} falhou: {ex}")
        log(f"  {uf} {cargo}: {len(eleitos)} eleitos")
    pasta = SAIDA / uf
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "dados.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    return dados


if __name__ == "__main__":
    ufs = [u.upper() for u in sys.argv[1:]] or UFS
    inicio = time.time()
    for uf in ufs:
        if time.time() - inicio > 45 * 60:
            log("tempo esgotado; faltaram", uf)
            break
        try:
            coletar(uf)
        except Exception as ex:  # noqa: BLE001
            log(f"{uf} FALHOU: {ex}")
    SAIDA.mkdir(parents=True, exist_ok=True)
    with open(SAIDA / "coleta_log.txt", "a", encoding="utf-8") as f:
        f.write("\n".join(LOG) + "\n")
