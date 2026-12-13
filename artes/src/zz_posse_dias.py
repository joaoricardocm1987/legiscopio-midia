# Série posse 2027: gera os dias do calendário (config/serie_posse_2027.json), em ordem, pulando os prontos.
# Cada dia: carrosséis, telas, capa, Short e vídeo longo com a Lupa. Commit e push a cada dia.
# Para depois de ~5 h; se faltar dia, basta alterar a linha "rodada" deste arquivo para continuar.
# Quando todos os 31 dias estiverem prontos, se apaga.
# rodada: 2
# Cada dia roda em processo separado com limite de 75 min: se travar, registra e segue para o próximo.
import json, subprocess, sys, time, traceback
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "posts" / "serie-posse-2027"
INICIO = time.time()
LIMITE = int(4.5 * 3600)
LIMITE_DIA = 75 * 60


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)


def salvar(msg):
    git("config", "user.name", "github-actions[bot]")
    git("config", "user.email", "41898283+github-actions[bot]@users.noreply.github.com")
    git("add", "-A", str(BASE / "dias"))
    if git("diff", "--cached", "--quiet").returncode != 0:
        git("commit", "-m", msg)
        for _ in range(3):
            git("pull", "--rebase", "-X", "theirs")
            if git("push").returncode == 0:
                break


def progresso(txt):
    (BASE / "dias").mkdir(parents=True, exist_ok=True)
    with open(BASE / "dias" / "progresso.txt", "a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + txt + "\n")


subprocess.run([sys.executable, "-m", "pip", "install", "-q", "numpy", "edge-tts", "playwright"], check=False)
subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"], check=False)
sys.path.insert(0, str(ROOT / "scripts"))
import posse_dia  # noqa: E402  (só para ler o calendário)

# Uma vez só (rodada 2): aplica as correções de dados e refaz o que foi gerado com o código antigo,
# aproveitando a contagem de propostas já apurada (só as fotos são baixadas de novo).
marca = BASE / "dias" / ".refinado_r2"
if not marca.exists():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "posse_refinar.py")], capture_output=True, text=True)
    progresso("refinar: " + ("ok" if r.returncode == 0 else "ERRO " + r.stderr[-800:]))
    import shutil
    for d in sorted((BASE / "dias").glob("[0-3][0-9]-*")):
        ap = d / "apuracao.json"
        guardar = None
        if ap.exists():
            j = json.loads(ap.read_text(encoding="utf-8"))
            for v in j.get("pessoas", {}).values():
                v.pop("foto", None)
            guardar = json.dumps(j, ensure_ascii=False, indent=1)
        shutil.rmtree(d)
        if guardar:
            d.mkdir(parents=True)
            ap.write_text(guardar, encoding="utf-8")
        progresso(f"{d.name}: apagado para regerar com o código novo")
    marca.write_text("ok\n", encoding="utf-8")
    git("add", "-A", str(ROOT / "posts" / "serie-posse-2027"))
    salvar("Série posse 2027: dados refinados (fotos do TSE, trajetória) e dias antigos marcados para regerar")

itens = posse_dia.calendario()
for item in itens:
    if any((BASE / "dias").glob(f"{item['dia']:02d}-*/pronto.txt")):
        continue
    if time.time() - INICIO > LIMITE:
        progresso("parei por tempo; altere a linha 'rodada' para continuar")
        salvar("Série posse 2027: progresso")
        break
    t0 = time.time()
    progresso(f"dia {item['dia']} ({item['uf']}{' parte ' + str(item['parte'][0]) if item.get('parte') else ''}): começando")
    salvar(f"Série posse 2027: começando dia {item['dia']}")
    try:
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "posse_dia.py"), str(item["dia"])],
                           cwd=ROOT, capture_output=True, text=True, timeout=LIMITE_DIA)
        if r.returncode == 0:
            progresso(f"dia {item['dia']}: pronto em {(time.time() - t0) / 60:.0f} min")
        else:
            progresso(f"dia {item['dia']}: ERRO\n" + (r.stdout[-700:] + r.stderr[-1500:]))
    except subprocess.TimeoutExpired as ex:
        out = (ex.stdout or b"")
        out = out.decode("utf-8", "ignore") if isinstance(out, bytes) else out
        err = (ex.stderr or b"")
        err = err.decode("utf-8", "ignore") if isinstance(err, bytes) else err
        progresso(f"dia {item['dia']}: TRAVOU (passou de {LIMITE_DIA // 60} min); último log:\n" + out[-700:] + err[-1200:])
    except Exception:  # noqa: BLE001
        progresso(f"dia {item['dia']}: ERRO\n" + traceback.format_exc()[-1500:])
    salvar(f"Série posse 2027: dia {item['dia']} ({item['uf']})")

if all(any((BASE / "dias").glob(f"{i['dia']:02d}-*/pronto.txt")) for i in itens):
    progresso("todos os 31 dias prontos")
    Path(__file__).unlink(missing_ok=True)
    git("add", "-A", str(Path(__file__)), str(BASE / "dias"))
