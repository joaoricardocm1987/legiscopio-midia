# Coleta os eleitos da série posse 2027, um estado por vez, com commit e push a cada estado
# (assim o progresso fica salvo mesmo se a rodada for interrompida). Estados já coletados são pulados.
# Quando os 27 estados estiverem prontos, compara o Acre com o teste e se apaga.
# rodada: 2
import json, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
EST = ROOT / "posts" / "serie-posse-2027" / "estados"
UFS = ["AC", "AL", "AM", "AP", "BA", "CE", "DF", "ES", "GO", "MA", "MG", "MS", "MT", "PA", "PB", "PE", "PI", "PR",
       "RJ", "RN", "RO", "RR", "RS", "SC", "SE", "SP", "TO"]
INICIO = time.time()
EST.mkdir(parents=True, exist_ok=True)


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)


def salvar(msg):
    git("config", "user.name", "github-actions[bot]")
    git("config", "user.email", "41898283+github-actions[bot]@users.noreply.github.com")
    git("add", str(EST))
    if git("diff", "--cached", "--quiet").returncode != 0:
        git("commit", "-m", msg)
        for _ in range(3):
            git("pull", "--rebase", "-X", "theirs")
            if git("push").returncode == 0:
                break


def progresso(txt):
    with open(EST / "progresso.txt", "a", encoding="utf-8") as f:
        f.write(time.strftime("%H:%M:%S ") + txt + "\n")


for uf in UFS:
    if (EST / uf / "dados.json").exists():
        continue
    if time.time() - INICIO > 50 * 60:
        progresso("parei por tempo; continua na próxima rodada")
        break
    progresso(f"começando {uf}")
    t0 = time.time()
    try:
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "posse_coletor.py"), uf], cwd=ROOT,
                           capture_output=True, text=True, timeout=20 * 60)
        progresso(f"{uf}: {'ok' if (EST / uf / 'dados.json').exists() else 'SEM DADOS'} em {time.time() - t0:.0f}s; "
                  + (r.stdout[-600:].replace(chr(10), ' | ')))
    except subprocess.TimeoutExpired:
        progresso(f"{uf}: TEMPO ESGOTADO (20 min)")
    salvar(f"Série posse 2027: dados de {uf}")

if all((EST / uf / "dados.json").exists() for uf in UFS):
    novo = json.loads((EST / "AC" / "dados.json").read_text(encoding="utf-8"))
    velho = json.loads((ROOT / "posts" / "serie-posse-2027" / "teste-ac" / "dados.json").read_text(encoding="utf-8"))

    def chave(p):
        import unicodedata
        s = unicodedata.normalize("NFKD", p["nome_civil"]).encode("ascii", "ignore").decode().upper()
        return " ".join(s.split())
    L = ["# Conferência do Acre: teste (dados.json) x fontes oficiais (coletor)", ""]
    for grupo in ("deputados", "senadores"):
        a = {chave(p): p for p in velho[grupo]}
        b = {chave(p): p for p in novo[grupo]}
        L.append(f"## {grupo}: teste {len(a)} x oficial {len(b)}")
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                L.append(f"- SÓ EM {'TESTE' if k in a else 'OFICIAL'}: {k}")
                continue
            for campo in ("nome", "partido", "situacao", "votos", "pct", "posicao", "nascimento", "idade_posse",
                          "naturalidade", "camara_id", "partidos"):
                va, vb = a[k].get(campo), b[k].get(campo)
                if str(va).upper() != str(vb).upper():
                    L.append(f"- {a[k]['nome']} · {campo}: teste={va} | oficial={vb}")
        L.append("")
    (EST / "conferencia_AC.md").write_text("\n".join(L), encoding="utf-8")
    Path(__file__).unlink(missing_ok=True)
    git("add", "-A", str(EST), str(Path(__file__)))
