# Série posse 2027: gera os dias do calendário (config/serie_posse_2027.json), em ordem, pulando os prontos.
# Cada dia: carrosséis, telas, capa, Short e vídeo longo com a Lupa. Commit e push a cada dia.
# Para depois de ~5 h; se faltar dia, basta alterar a linha "rodada" deste arquivo para continuar.
# Quando todos os 31 dias estiverem prontos, se apaga.
# rodada: 6
# Só roda quando ESTE arquivo muda no push (ou disparo manual): os pushes da rotina diária não iniciam outra geração.
# Cada dia roda em processo separado, com limite proporcional ao tamanho do dia (até 150 min).
import json, subprocess, sys, time, traceback
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "posts" / "serie-posse-2027"
INICIO = time.time()


def _erro_geral(tipo, valor, tb):
    # se o gerador cair, o motivo fica em progresso.txt (o commit automático do fim do workflow leva)
    with open(BASE / "dias" / "progresso.txt", "a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + "GERADOR CAIU:\n" + "".join(traceback.format_exception(tipo, valor, tb))[-2000:] + "\n")
    sys.__excepthook__(tipo, valor, tb)


sys.excepthook = _erro_geral
LIMITE = int(5.6 * 3600)  # o GitHub encerra o job em 6 h


def limite_dia(item):
    n = item["deputados"][1] - item["deputados"][0] + (3 if item.get("senadores") else 0)
    return int(min(150, 25 + 2.5 * n) * 60)


def disparado_por_mim():
    """Roda em disparo manual ou quando o push mexe neste arquivo (ou a mensagem do commit pede uma rodada)."""
    import os
    try:
        ev = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return True  # fora do Actions
    if "commits" not in ev and "head_commit" not in ev:
        return True  # disparo manual
    eu = "artes/src/zz_posse_dias.py"
    commits = list(ev.get("commits") or [])
    if ev.get("head_commit"):
        commits.append(ev["head_commit"])
    if any(eu in ((c.get("added") or []) + (c.get("modified") or [])) for c in commits):
        return True
    if any("posse 2027: rodada" in (c.get("message") or "").lower() for c in commits):
        return True
    # registro para conferir o gatilho (vai no commit automático do fim do workflow)
    resumo = [{"msg": (c.get("message") or "")[:80], "mod": (c.get("modified") or [])[:5], "add": (c.get("added") or [])[:5]} for c in commits]
    (BASE / "dias" / "_gatilho.txt").write_text(time.strftime("%Y-%m-%d %H:%M ") + json.dumps(resumo, ensure_ascii=False) + "\n", encoding="utf-8")
    return False


if not disparado_por_mim():
    print("zz_posse_dias: push sem mudança neste arquivo; não inicia outra geração")
    sys.exit(0)


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)


def salvar(msg):
    git("config", "user.name", "github-actions[bot]")
    git("config", "user.email", "41898283+github-actions[bot]@users.noreply.github.com")
    git("add", "-A", str(BASE / "dias"))
    if git("diff", "--cached", "--quiet").returncode != 0:
        git("commit", "-m", msg)
        for _ in range(3):
            git("pull", "--rebase", "--autostash", "-X", "theirs")
            if git("push").returncode == 0:
                break


def progresso(txt):
    (BASE / "dias").mkdir(parents=True, exist_ok=True)
    with open(BASE / "dias" / "progresso.txt", "a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + txt + "\n")


# descarta o que os outros scripts deste job re-renderizaram (já está no repositório), para o pull não falhar
git("reset", "-q", "--hard", "HEAD")
git("clean", "-fdq", "--", "posts", "videos", "artes")
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "numpy", "edge-tts", "playwright"], check=False)
subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"], check=False)
sys.path.insert(0, str(ROOT / "scripts"))
import posse_dia  # noqa: E402  (só para ler o calendário)

# Uma vez só (rodada 6): nomes de urna com sigla (Marina JHC, Larissa DP, Josivaldo JP) e refaz AL e MA.
marca = BASE / "dias" / ".r6"
if not marca.exists():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "posse_refinar.py")], capture_output=True, text=True)
    progresso("refinar (siglas nos nomes): " + ("ok" if r.returncode == 0 else "ERRO " + r.stderr[-800:]))
    for nome in ("02-al", "10-ma"):
        (BASE / "dias" / nome / "pronto.txt").unlink(missing_ok=True)
        progresso(f"{nome}: marcado para regerar (sigla no nome)")
    marca.write_text("ok\n", encoding="utf-8")
    git("add", "-A", str(BASE / "estados"))
    salvar("Série posse 2027: siglas nos nomes de urna; AL e MA marcados para regerar")

itens = posse_dia.calendario()
for item in itens:
    if any((BASE / "dias").glob(f"{item['dia']:02d}-*/pronto.txt")):
        continue
    if time.time() - INICIO + limite_dia(item) > LIMITE:
        progresso("parei por tempo; altere a linha 'rodada' para continuar")
        salvar("Série posse 2027: progresso")
        break
    t0 = time.time()
    progresso(f"dia {item['dia']} ({item['uf']}{' parte ' + str(item['parte'][0]) if item.get('parte') else ''}): começando")
    salvar(f"Série posse 2027: começando dia {item['dia']}")
    # saída vai para arquivo (não para pipe) e o dia roda em grupo próprio: no limite de tempo, mata tudo
    # (inclusive chromium/ffmpeg/edge-tts), sem risco de o job ficar preso esperando
    import os, signal
    try:
        with open("/tmp/posse_dia.log", "w", encoding="utf-8") as lf:
            pr = subprocess.Popen([sys.executable, str(ROOT / "scripts" / "posse_dia.py"), str(item["dia"])],
                                  cwd=ROOT, stdout=lf, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                rc = pr.wait(timeout=limite_dia(item))
                travou = False
            except subprocess.TimeoutExpired:
                os.killpg(pr.pid, signal.SIGKILL)
                pr.wait()
                rc, travou = -9, True
        log_txt = Path("/tmp/posse_dia.log").read_text(encoding="utf-8", errors="ignore")
        if travou:
            progresso(f"dia {item['dia']}: TRAVOU (passou de {limite_dia(item) // 60} min); último log:\n" + log_txt[-1500:])
        elif rc == 0:
            progresso(f"dia {item['dia']}: pronto em {(time.time() - t0) / 60:.0f} min")
        else:
            progresso(f"dia {item['dia']}: ERRO\n" + log_txt[-2000:])
    except Exception:  # noqa: BLE001
        progresso(f"dia {item['dia']}: ERRO\n" + traceback.format_exc()[-1500:])
    salvar(f"Série posse 2027: dia {item['dia']} ({item['uf']})")

if all(any((BASE / "dias").glob(f"{i['dia']:02d}-*/pronto.txt")) for i in itens):
    progresso("todos os 31 dias prontos")
    Path(__file__).unlink(missing_ok=True)
    git("add", "-A", str(Path(__file__)), str(BASE / "dias"))
