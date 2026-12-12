# Coleta os eleitos dos 27 estados (série posse 2027) e compara o Acre com o teste. Roda uma vez e se apaga.
import json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
EST = ROOT / "posts" / "serie-posse-2027" / "estados"
try:
    subprocess.run([sys.executable, str(ROOT / "scripts" / "posse_coletor.py")], check=False, cwd=ROOT)
    novo = json.loads((EST / "AC" / "dados.json").read_text(encoding="utf-8"))
    velho = json.loads((ROOT / "posts" / "serie-posse-2027" / "teste-ac" / "dados.json").read_text(encoding="utf-8"))
    L = ["# Conferência do Acre: teste (dados.json) x fontes oficiais (coletor)", ""]
    for grupo in ("deputados", "senadores"):
        a = {p["nome_civil"].upper(): p for p in velho[grupo]}
        b = {p["nome_civil"].upper(): p for p in novo[grupo]}
        L.append(f"## {grupo}: teste {len(a)} x oficial {len(b)}")
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                L.append(f"- SÓ EM {'TESTE' if k in a else 'OFICIAL'}: {k}")
                continue
            for campo in ("nome", "partido", "situacao", "votos", "pct", "posicao", "nascimento", "idade_posse", "naturalidade", "camara_id", "partidos"):
                va, vb = a[k].get(campo), b[k].get(campo)
                if str(va).upper() != str(vb).upper():
                    L.append(f"- {a[k]['nome']} · {campo}: teste={va} | oficial={vb}")
        L.append("")
    (EST / "conferencia_AC.md").write_text("\n".join(L), encoding="utf-8")
finally:
    Path(__file__).unlink(missing_ok=True)
    subprocess.run(["git", "add", "-A", str(EST), str(Path(__file__))], check=False, cwd=ROOT)
