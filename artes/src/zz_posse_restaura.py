# Restaura o vínculo com a Câmara removido por engano na conferência automática (roda uma vez e se apaga):
# Pedro Campos (PE): a Câmara abrevia o nome civil; Erika Hilton (SP): o TSE usa o nome social.
# Renato Cozzolino (RJ) continua marcado para revisão manual.
import json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
EST = ROOT / "posts" / "serie-posse-2027" / "estados"
sys.path.insert(0, str(ROOT / "scripts"))
import posse_coletor as pc  # noqa: E402
import posse_refinar as pr  # noqa: E402
LOG = []
try:
    for uf, nome in (("PE", "Pedro Campos"), ("SP", "Erika Hilton")):
        arq = EST / uf / "dados.json"
        d = json.loads(arq.read_text(encoding="utf-8"))
        for p in d["deputados"]:
            if p["nome"].lower() != nome.lower():
                continue
            dep_id, legs = None, []
            for leg in sorted(pc.LEG_ANOS, reverse=True):
                for x in pc.deputados_uf(uf, leg):
                    if pc.norm(x.get("nome")) == pc.norm(nome):
                        dep_id = x["id"]
                        legs.append(leg)
                        break
            if dep_id:
                p["camara_id"] = dep_id
                p["anos_camara"] = [y for leg in sorted(legs) for y in range(pc.LEG_ANOS[leg][0], pc.LEG_ANOS[leg][1])]
                p["foto"] = {"camara": dep_id}
                p["revisar"] = [r for r in p.get("revisar", []) if "vínculo com a Câmara" not in r]
                p["revisar"].append("vínculo com a Câmara restaurado à mão (nome civil abreviado ou nome social)")
                LOG.append(f"{uf} {nome}: id {dep_id}, legislaturas {sorted(legs)}")
            else:
                LOG.append(f"{uf} {nome}: não achado")
        arq.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        pr.refinar(uf)
except Exception:  # noqa: BLE001
    import traceback
    LOG.append(traceback.format_exc())
finally:
    with open(EST / "resumo_conferencia.md", "a", encoding="utf-8") as f:
        f.write("\n## Ajuste manual\n" + "\n".join(f"- {x}" for x in LOG) + "\n")
    Path(__file__).unlink(missing_ok=True)
    subprocess.run(["git", "add", "-A", str(EST), str(Path(__file__))], check=False, cwd=ROOT)
