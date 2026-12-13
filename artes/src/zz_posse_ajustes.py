# Série posse 2027 — ajustes depois da coleta (roda uma vez e se apaga):
# 1) Amapá: preenche os votos dos deputados a partir do arquivo de resultados do TSE (situação veio vazia lá)
# 2) confere o vínculo com a Câmara pelo nome civil (evita homônimos) e marca para revisão o que não bater
# 3) roda scripts/posse_refinar.py em todos os estados e grava estados/resumo_conferencia.md
import json, subprocess, sys, time, unicodedata, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
EST = ROOT / "posts" / "serie-posse-2027" / "estados"
L = ["# Resumo da conferência automática (série posse 2027)", ""]


def get(url):
    for t in range(4):
        try:
            req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0 (legiscopio-midia)"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:  # noqa: BLE001
            if t == 3:
                raise
            time.sleep(2 * (t + 1))


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().upper().replace(".", " ").replace("-", " ")
    return [w for w in s.split() if w not in {"DE", "DA", "DO", "DOS", "DAS", "E", "DR", "DRA"}]


try:
    # 1) Amapá
    ap = EST / "AP" / "dados.json"
    d = json.loads(ap.read_text(encoding="utf-8"))
    j = get("https://resultados.tse.jus.br/oficial/ele2026/6259/dados/ap/ap-c0006-e006259-u.json")
    cands = []

    def achar(o):
        if isinstance(o, dict):
            if "n" in o and "vap" in o:
                cands.append(o)
            for v in o.values():
                achar(v)
        elif isinstance(o, list):
            for v in o:
                achar(v)
    achar(j)
    por_nome = {" ".join(norm(c.get("nmu"))): c for c in cands}
    por_civil = {" ".join(norm(c.get("nm"))): c for c in cands}
    for p in d["deputados"]:
        c = por_nome.get(" ".join(norm(p["nome"]))) or por_civil.get(" ".join(norm(p["nome_civil"])))
        if c:
            p["votos"] = f"{int(c['vap']):,}".replace(",", ".")
            p["pct"] = (c.get("pvap") or "") + "%"
            p.setdefault("revisar", []).append("Amapá: situação de totalização vazia no arquivo do TSE; conferir se o resultado é definitivo")
    d["deputados"].sort(key=lambda p: -int((p["votos"] or "0").replace(".", "")))
    for k, p in enumerate(d["deputados"], 1):
        fem = p["posicao"].split(" ")[0].endswith("ª")
        p["posicao"] = f"{k}{'ª' if fem else 'º'} mais votad{'a' if fem else 'o'} do AP"
    ap.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    L.append("- Amapá: votos dos deputados preenchidos pelo arquivo de resultados; a situação (eleito/não eleito) veio vazia no TSE, conferir.")

    # 2) vínculo com a Câmara
    erros = []
    for arq in sorted(EST.glob("*/dados.json")):
        d = json.loads(arq.read_text(encoding="utf-8"))
        mudou = False
        for p in d["deputados"] + d["senadores"]:
            if not p.get("camara_id"):
                continue
            try:
                civil = get(f"https://dadosabertos.camara.leg.br/api/v2/deputados/{p['camara_id']}")["dados"].get("nomeCivil") or ""
            except Exception as ex:  # noqa: BLE001
                erros.append(f"{d['uf']} {p['nome']}: não consegui conferir na Câmara ({ex})")
                continue
            a, b = set(norm(civil)), set(norm(p["nome_civil"]))
            if not (a and b and (a <= b or b <= a or len(a & b) >= max(3, min(len(a), len(b)) - 1))):
                erros.append(f"{d['uf']} {p['nome']}: Câmara diz '{civil}', TSE diz '{p['nome_civil']}' → vínculo removido")
                p["camara_id"] = None
                p["anos_camara"] = []
                if "camara" in (p.get("foto") or {}):
                    p["foto"] = {"url": None}
                p.setdefault("revisar", []).append("vínculo com a Câmara removido (nome civil diferente)")
                mudou = True
        if mudou:
            arq.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    L.append(f"- Vínculos com a Câmara conferidos pelo nome civil: {len(erros)} problema(s).")
    L += [f"  - {e}" for e in erros]

    # 3) refinamento
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "posse_refinar.py")], cwd=ROOT, capture_output=True, text=True)
    L.append(f"- Refinamento: {'ok' if r.returncode == 0 else 'FALHOU: ' + r.stderr[-500:]}")
    dep = sen = 0
    for arq in sorted(EST.glob("*/dados.json")):
        d = json.loads(arq.read_text(encoding="utf-8"))
        dep += len(d["deputados"])
        sen += len(d["senadores"])
    L.append(f"- Total: {dep} deputados e {sen} senadores em {len(list(EST.glob('*/dados.json')))} estados.")
except Exception:  # noqa: BLE001
    import traceback
    L.append("ERRO:\n" + traceback.format_exc())
finally:
    (EST / "resumo_conferencia.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    Path(__file__).unlink(missing_ok=True)
    subprocess.run(["git", "add", "-A", str(EST), str(Path(__file__))], check=False, cwd=ROOT)
