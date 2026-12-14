"""Refina os dados.json coletados (série "Quem toma posse em 2027"), sem acessar a internet.

Uso: python scripts/posse_refinar.py [UF ...]   (sem argumentos = todos os estados já coletados)

- situação: "Reeleito(a)" só para quem foi ELEITO para o mesmo cargo em 2022 (deputado) ou 2018 (senador);
  quem só exerceu como suplente vira "Era suplente; agora eleito(a)".
- trajetória: mandatos na Câmara agrupados (ex.: "Deputada federal (2003–2015 e 2019–2023)") e cargos ganhos
  em outras eleições do TSE (vereador, prefeito, deputado estadual, governador, senador).
- partidos: junta siglas que só mudaram de nome (PMDB→MDB, PR→PL, PRB→REPUBLICANOS etc.) e grafias (PC do B).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EST = ROOT / "posts" / "serie-posse-2027" / "estados"

GRAFIA = {"PC DO B": "PCdoB", "PCDOB": "PCdoB", "PT DO B": "AVANTE", "SD": "SOLIDARIEDADE", "UNIAO": "UNIÃO"}
RENOMEADOS = {"PMDB": "MDB", "PR": "PL", "PRB": "REPUBLICANOS", "PPS": "CIDADANIA", "PTN": "PODE",
              "PEN": "PATRI", "PSDC": "DC", "PTDOB": "AVANTE", "PT do B": "AVANTE"}
FEM = {"Deputado Federal": "Deputada federal", "Deputado Estadual": "Deputada estadual",
       "Deputado Distrital": "Deputada distrital", "Senador": "Senadora", "Governador": "Governadora",
       "Vice-governador": "Vice-governadora", "Prefeito": "Prefeita", "Vice-prefeito": "Vice-prefeita",
       "Vereador": "Vereadora"}


def sigla(s):
    s = (s or "").strip()
    return GRAFIA.get(s.upper(), s)


def partidos(seq):
    out = []
    for p in seq:
        p = sigla(p)
        atual = RENOMEADOS.get(p, p)
        if out and (RENOMEADOS.get(out[-1], out[-1]) == atual):
            out[-1] = atual  # mesmo partido com nome novo: fica o nome mais recente
            continue
        out.append(p)
    return out


def eleito(st):
    st = (st or "").lower()
    if st in ("média", "media", "qp"):  # TSE antigo: "eleito por média" / "por QP"
        return True
    return "eleito" in st and "não" not in st and "nao" not in st


def faixas(anos):
    """[2003..2014, 2019..2022] -> ['2003–2015', '2019–2023'] (fim = ano em que o mandato acaba)."""
    anos = sorted(set(anos))
    out, ini, ant = [], None, None
    for a in anos:
        if ini is None:
            ini = ant = a
        elif a == ant + 1:
            ant = a
        else:
            out.append(f"{ini}–{ant + 1}")
            ini = ant = a
    if ini is not None:
        out.append(f"{ini}–{ant + 1}")
    return out


def juntar(lst):
    return lst[0] if len(lst) == 1 else ", ".join(lst[:-1]) + " e " + lst[-1]


def sigla_no_nome(nome):
    """Nome de urna com sigla vem do TSE em caixa alta e vira "Marina Jhc"; volta a sigla: "Marina JHC"."""
    import re
    out = []
    for t in nome.split(" "):
        if 2 <= len(t) <= 3 and t.isalpha() and not re.search("[aeiouyáéíóúãõâêô]", t.lower()) and t not in ("Jr", "Dr", "Sr", "Dra"):
            t = t.upper()
        out.append(t)
    return " ".join(out)


def refinar_pessoa(p, cargo_atual):
    p["nome"] = sigla_no_nome(p["nome"])
    fem = p.get("posicao", "").split(" ")[0].endswith("ª")
    hist = p.get("eleicoes_tse") or []
    # situação
    if cargo_atual == "dep":
        el_2022 = any(h["ano"] == 2022 and h["cargo"].lower() == "deputado federal" and eleito(h["situacao"]) for h in hist)
        exerceu_57 = any(2023 <= a <= 2026 for a in p.get("anos_camara", []))
        if el_2022:
            p["situacao"] = "Reeleita" if fem else "Reeleito"
        elif exerceu_57:
            p["situacao"] = f"Era suplente; agora eleit{'a' if fem else 'o'}"
        elif p.get("anos_camara"):
            p["situacao"] = "Volta à Câmara"
        else:
            p["situacao"] = "Novata na Câmara" if fem else "Novato na Câmara"
    else:
        el_2018 = any(h["ano"] == 2018 and h["cargo"].lower() == "senador" and eleito(h["situacao"]) for h in hist)
        if el_2018 or p.get("senado_id"):
            p["situacao"] = "Reeleita" if fem else "Reeleito"
        elif p.get("anos_camara") or any(eleito(h["situacao"]) and h["cargo"].lower() in ("deputado federal", "senador") for h in hist):
            p["situacao"] = "Volta ao Congresso"
        else:
            p["situacao"] = "Estreia no Congresso"
    # trajetória
    cargos = []
    for h in hist:
        if not eleito(h["situacao"]) or h["cargo"].lower() == "deputado federal":
            continue
        c = FEM.get(h["cargo"], h["cargo"]) if fem else h["cargo"]
        c = c[:1].upper() + c[1:].lower()
        local = f" de {h['local']}" if any(x in h["cargo"].lower() for x in ("prefeito", "vereador")) else ""
        cargos.append((h["ano"], f"{c}{local} (eleit{'a' if fem else 'o'} em {h['ano']})"))
    anos = set(p.get("anos_camara", []))
    for h in hist:  # mandatos ganhos na eleição (o ano seguinte até 4 anos depois), caso a Câmara não liste a legislatura
        if h["cargo"].lower() == "deputado federal" and eleito(h["situacao"]) and h["ano"] < 2026:
            anos.update(range(h["ano"] + 1, h["ano"] + 5))
    fx = faixas(sorted(anos))
    if fx:
        ini = int(fx[0][:4])
        cargos.append((ini, f"Deputad{'a' if fem else 'o'} federal ({juntar(fx)})"))
    elif any(h["cargo"].lower() == "deputado federal" and eleito(h["situacao"]) for h in hist):
        for h in hist:
            if h["cargo"].lower() == "deputado federal" and eleito(h["situacao"]):
                cargos.append((h["ano"], f"Deputad{'a' if fem else 'o'} federal (eleit{'a' if fem else 'o'} em {h['ano']})"))
    p["cargos"] = [c for _, c in sorted(cargos)][-4:]  # as 4 mais recentes cabem na arte
    prof = p.get("profissao") or ""
    if "/" in prof:  # TSE grava "Advogada/advogado": fica a forma do gênero da pessoa
        partes = [x.strip() for x in prof.split("/")]
        prof = partes[0] if fem else partes[-1]
        prof = prof[:1].upper() + prof[1:]
    p["profissao"] = prof
    p["partidos"] = partidos(p.get("partidos", []))
    p["partido"] = sigla(p["partido"])
    return p


def refinar(uf):
    arq = EST / uf / "dados.json"
    d = json.loads(arq.read_text(encoding="utf-8"))
    for p in d["deputados"]:
        refinar_pessoa(p, "dep")
    for p in d["senadores"]:
        refinar_pessoa(p, "sen")
    arq.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    return d


if __name__ == "__main__":
    ufs = sys.argv[1:] or sorted(x.name for x in EST.iterdir() if (x / "dados.json").exists())
    for uf in ufs:
        refinar(uf)
        print("refinado", uf)
