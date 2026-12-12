# Sonda (roda uma vez e se apaga): grava em posts/serie-posse-2027/_sonda/ amostras das APIs
# do TSE e da Câmara/Senado, para montar o coletor dos 27 estados.
import json, subprocess, time, urllib.request, traceback
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "posts" / "serie-posse-2027" / "_sonda"
OUT.mkdir(parents=True, exist_ok=True)
LOG = []


def get(url, binario=False):
    req = urllib.request.Request(url, headers={"Accept": "*/*", "User-Agent": "Mozilla/5.0 (legiscopio-midia)"})
    with urllib.request.urlopen(req, timeout=40) as r:
        d = r.read()
    return d if binario else json.loads(d.decode("utf-8"))


def salvar(nome, obj, limite=60000):
    (OUT / nome).write_text(json.dumps(obj, ensure_ascii=False, indent=1)[:limite], encoding="utf-8")


def tenta(nome, url, limite=60000):
    try:
        j = get(url)
        salvar(nome, j, limite)
        LOG.append(f"ok {nome} {url}")
        return j
    except Exception as ex:  # noqa: BLE001
        LOG.append(f"FALHOU {nome} {url} {ex}")
        return None


try:
    lst = tenta("tse_eleicoes.json", "https://divulgacandcontas.tse.jus.br/divulga/rest/v1/eleicao/ordinarias")
    ide = None
    for e in lst or []:
        if str(e.get("ano")) == "2026":
            ide = e["id"]
            LOG.append(f"eleição 2026: {json.dumps(e, ensure_ascii=False)[:400]}")
            break
    base = "https://divulgacandcontas.tse.jus.br/divulga/rest/v1/candidatura"
    dep = tenta("tse_listar_ac_dep.json", f"{base}/listar/2026/AC/{ide}/6/candidatos")
    sen = tenta("tse_listar_ac_sen.json", f"{base}/listar/2026/AC/{ide}/5/candidatos")
    if dep:
        c = dep["candidatos"]
        LOG.append(f"listar dep AC: {len(c)} candidatos; chaves: {sorted(c[0].keys())}")
        LOG.append("situações: " + json.dumps(sorted({x.get('descricaoTotalizacao') for x in c}), ensure_ascii=False))
        el = [x for x in c if "eleito" in (x.get("descricaoTotalizacao") or "").lower() and "não" not in (x.get("descricaoTotalizacao") or "").lower()]
        LOG.append(f"eleitos dep AC: {[x.get('nomeUrna') for x in el]}")
        if el:
            tenta("tse_buscar_ac_dep1.json", f"{base}/buscar/2026/AC/{ide}/candidato/{el[0]['id']}")
    # resultados (votos)
    cfg = tenta("res_config.json", "https://resultados.tse.jus.br/oficial/comum/config/ele-c.json")
    if cfg:
        for ciclo in cfg.get("c", [cfg]) if isinstance(cfg, dict) else []:
            pass
    # Câmara: legislatura 58 (2027-2031) e deputados atuais do AC
    tenta("camara_legislaturas.json", "https://dadosabertos.camara.leg.br/api/v2/legislaturas?itens=3&ordem=DESC&ordenarPor=id")
    tenta("camara_dep_ac_leg57.json", "https://dadosabertos.camara.leg.br/api/v2/deputados?siglaUf=AC&idLegislatura=57&itens=100")
    tenta("camara_dep_ac_leg58.json", "https://dadosabertos.camara.leg.br/api/v2/deputados?siglaUf=AC&idLegislatura=58&itens=100")
    tenta("senado_atual.json", "https://legis.senado.leg.br/dadosabertos/senador/lista/atual.json", 30000)
except Exception:
    LOG.append(traceback.format_exc())
finally:
    (OUT / "log.txt").write_text("\n".join(LOG), encoding="utf-8")
    Path(__file__).unlink(missing_ok=True)
    subprocess.run(["git", "add", "-A", str(OUT), str(Path(__file__))], check=False, cwd=ROOT)
