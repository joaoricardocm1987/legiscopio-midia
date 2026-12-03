# Atualiza a regra de fotos no cabeçalho de scripts/carrossel.py
import subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
p = ROOT / "scripts" / "carrossel.py"
s = p.read_text(encoding="utf-8")
ancora = "com crédito impresso no slide; nunca foto que identifique parlamentar.\n"
novo = '\nREGRA OBRIGATÓRIA PARA TODOS OS CARROSSÉIS (decisão do João, 03/12/2026 — vale também para o\ncarrossel do tema do dia da rotina diária, PASSO 3e):\n- Todo carrossel usa FOTOS ligadas ao tema: a "capa" SEMPRE tem "imagem", e pelo menos um slide\n  "texto" (ex.: "Como é hoje") também. Quando houver um número forte com fonte, inclua logo após a\n  capa um slide {"tipo": "numero", "valor": "...", "rotulo": "...", "fonte": "...", "imagem": {...}}.\n- Como achar a foto: WebSearch com site:commons.wikimedia.org e termos da cena (lugar, objeto ou\n  serviço: "Agência Brasil hospital", "sala de aula", "rodovia caminhão"); licença CC BY, CC BY-SA,\n  CC0 ou domínio público; use {"commons": "File:<título exato>"}. Se não achar, {"busca": "termos"}.\n- Nunca político identificável (nem Plenário com parlamentares reconhecíveis) e nunca pessoas em\n  situação vexatória.\n- Títulos curtos (capa até ~60 caracteres, de preferência em pergunta ou gancho); itens até ~110.\n- O workflow grava creditos_imagens.json: a LEGENDA do post deve ter a linha\n  "Fotos: <créditos separados por ponto e vírgula> / Wikimedia Commons".\nModelo pronto: posts/serie-ideias/ep01-fila-sus/carrossel.json.\n'
if "REGRA OBRIGATÓRIA PARA TODOS OS CARROSSÉIS" not in s and ancora in s:
    s = s.replace(ancora, ancora + novo, 1)
    p.write_text(s, encoding="utf-8")
subprocess.run(["git", "add", str(p)], check=False, cwd=ROOT)
Path(__file__).unlink(missing_ok=True)
