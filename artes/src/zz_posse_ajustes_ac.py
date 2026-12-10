# Ajustes do teste do Acre (série posse 2027): roda uma vez e se apaga.
# 1) votos absolutos dos senadores (Band e SBT News, apuração de 04/10/2026)
# 2) roteiro: não mostra "()" quando não há detalhe das propostas
# Depois roda o gerador de novo.
import json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
PASTA = ROOT / "posts" / "serie-posse-2027" / "teste-ac"
GER = ROOT / "artes" / "src" / "serie_posse_teste_ac.py"

p = PASTA / "dados.json"
d = json.loads(p.read_text(encoding="utf-8"))
votos = {"Marcio Bittar": "223.972", "Mara Rocha": "157.104"}
for s in d["senadores"]:
    if s["nome"] in votos:
        s["votos"] = votos[s["nome"]]
        fonte = "Band e SBT News (apuração de 04/10/2026)"
        if fonte not in s.setdefault("fontes", []):
            s["fontes"].append(fonte)
p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")

g = GER.read_text(encoding="utf-8")
velho = '(f"{total} ({det})" if total is not None'
novo = '(f"{total}" + (f" ({det})" if det else "") if total is not None'
if velho in g:
    GER.write_text(g.replace(velho, novo), encoding="utf-8")

Path(__file__).unlink(missing_ok=True)
subprocess.run([sys.executable, str(GER)], check=False, cwd=ROOT)
subprocess.run(["git", "add", "-A", str(PASTA), str(GER), str(Path(__file__))], check=False, cwd=ROOT)
