# Série posse 2027: gera os dias do calendário (config/serie_posse_2027.json), em ordem, pulando os prontos.
# Cada dia: carrosséis, telas, capa, Short e vídeo longo com a Lupa. Commit e push a cada dia.
# Para depois de ~5 h; se faltar dia, basta alterar a linha "rodada" deste arquivo para continuar.
# Quando todos os 31 dias estiverem prontos, se apaga.
# rodada: 1
import json, subprocess, sys, time, traceback
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "posts" / "serie-posse-2027"
INICIO = time.time()
LIMITE = 5 * 3600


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
import posse_dia  # noqa: E402

itens = posse_dia.calendario()
for item in itens:
    if any((BASE / "dias").glob(f"{item['dia']:02d}-*/pronto.txt")):
        continue
    if time.time() - INICIO > LIMITE:
        progresso("parei por tempo; altere a linha 'rodada' para continuar")
        break
    t0 = time.time()
    progresso(f"dia {item['dia']} ({item['uf']}{' parte ' + str(item['parte'][0]) if item.get('parte') else ''}): começando")
    try:
        pasta = posse_dia.gerar_dia(item)
        progresso(f"dia {item['dia']}: pronto em {(time.time() - t0) / 60:.0f} min ({pasta.name})")
    except Exception:  # noqa: BLE001
        progresso(f"dia {item['dia']}: ERRO\n" + traceback.format_exc()[-1500:])
    salvar(f"Série posse 2027: dia {item['dia']} ({item['uf']})")

if all(any((BASE / "dias").glob(f"{i['dia']:02d}-*/pronto.txt")) for i in itens):
    progresso("todos os 31 dias prontos")
    Path(__file__).unlink(missing_ok=True)
    git("add", "-A", str(Path(__file__)), str(BASE / "dias"))
