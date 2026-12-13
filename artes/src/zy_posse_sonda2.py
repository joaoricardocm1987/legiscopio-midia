# Sonda (roda uma vez e se apaga): procura o arquivo de resultados do TSE de 2026 (votos por candidato).
# Grava só status HTTP e trechos sem dados pessoais em posts/serie-posse-2027/estados/sonda_resultados.txt.
import json, subprocess, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "posts" / "serie-posse-2027" / "estados"
OUT.mkdir(parents=True, exist_ok=True)
L = []


def tenta(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (legiscopio-midia)"})
        with urllib.request.urlopen(req, timeout=30) as r:
            b = r.read()
        L.append(f"200 {url} ({len(b)} bytes)")
        try:
            j = json.loads(b.decode("utf-8"))
            if isinstance(j, dict):
                L.append("   chaves: " + ", ".join(list(j.keys())[:30]))
            L.append("   início: " + json.dumps(j, ensure_ascii=False)[:900])
        except Exception:  # noqa: BLE001
            L.append("   (não é JSON)")
        return True
    except Exception as ex:  # noqa: BLE001
        L.append(f"ERRO {url} {ex}")
        return False


B = "https://resultados.tse.jus.br/oficial/ele2026"
for cd in ("6259", "6260", "6257"):
    e = f"e{int(cd):06d}"
    for sufixo in ("r", "u", "v", "f", "t", "a", "c"):
        tenta(f"{B}/{cd}/dados-simplificados/ac/ac-c0006-{e}-{sufixo}.json")
        tenta(f"{B}/{cd}/dados/ac/ac-c0006-{e}-{sufixo}.json")
    tenta(f"{B}/{cd}/config/ac/ac-{e}-cm.json")
    tenta(f"{B}/{cd}/config/mun-{e}-cm.json")
    tenta(f"{B}/{cd}/dados/ac/ac-{e}-ab.json")
    tenta(f"{B}/{cd}/dados/br/br-{e}-ab.json")
tenta("https://cdn.tse.jus.br/estatistica/sead/odsele/votacao_candidato_munzona/votacao_candidato_munzona_2026.zip")
(OUT / "sonda_resultados.txt").write_text("\n".join(L), encoding="utf-8")
Path(__file__).unlink(missing_ok=True)
subprocess.run(["git", "add", "-A", str(OUT), str(Path(__file__))], check=False, cwd=ROOT)
