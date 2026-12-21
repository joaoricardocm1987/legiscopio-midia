"""Réplicas em HTML de duas telas novas do app Legiscópio (aba e-Cidadania e Emendas coletivas),
montadas a partir das capturas enviadas pelo João em 20/12/2026, com os mesmos textos e números.
Gera <pasta>/ecidadania.png e <pasta>/emendas_bancadas.png (380x608 em escala 2x)."""
import sys
from pathlib import Path

CSS = """*{box-sizing:border-box;margin:0;padding:0}body{width:380px;height:608px;background:#f4f6f3;
font-family:'Segoe UI',Roboto,'Noto Sans','DejaVu Sans',Arial,sans-serif;color:#1f2a24;overflow:hidden}
.top{background:#0b5a33;color:#fff;font-weight:700;font-size:17px;padding:16px 14px;height:46px}
.tabs{display:flex;gap:8px;padding:10px 8px 6px}.tab{flex:1;text-align:center;font-size:11.5px;font-weight:600;
border:1px solid #d5dbd6;border-radius:8px;padding:7px 0;background:#eef1ee;color:#24302a}
.tab.on{background:#dfeee4;border:1.5px solid #0b5a33;color:#0b5a33}
.busca{margin:4px 8px;border:1px solid #d5dbd6;border-radius:8px;background:#fff;font-size:11.5px;color:#6b756f;padding:8px 10px}
.filtros{display:flex;gap:8px;padding:6px 8px 10px}.f{font-size:11px;border:1px solid #d5dbd6;border-radius:8px;background:#f7f8f7;padding:7px 9px}
.nota{font-size:9.6px;color:#5d6862;padding:8px 10px;line-height:1.35;border-top:1px solid #e2e6e3}
.card{background:#fff;border:1px solid #e1e5e2;border-radius:10px;margin:6px 8px;padding:10px 11px}
.cab{display:flex;justify-content:space-between;align-items:center}.id{color:#0b5a33;font-weight:700;font-size:12.5px}
.dt{font-size:10px;color:#4b5650}.txt{font-size:11px;line-height:1.4;margin:7px 0 4px}.st{font-size:9px;color:#6b756f;font-style:italic;letter-spacing:.3px}
.pe{display:flex;justify-content:space-between;border-top:1px solid #eceeec;margin-top:6px;padding-top:6px;font-size:9.6px;color:#4b5650}
.pe b{color:#0b5a33;font-weight:600}
.chips{display:flex;gap:6px;padding:10px 12px 0}.chip{font-size:11px;border:1px solid #d5dbd6;border-radius:14px;padding:5px 11px;background:#eef1ee}
.chip.on{background:#0b5a33;color:#fff;border-color:#0b5a33}
.box{background:#fff;padding:2px 12px 10px}.v{font-size:21px;font-weight:800;margin-top:10px}.l{font-size:10.5px;color:#3f4a44}
.mini{font-size:10px;margin-top:3px}.ex{font-size:8.8px;color:#5d6862;line-height:1.35;margin-top:5px}
.lst{background:#fff;margin-top:6px}.lst h4{font-size:12px;padding:10px 12px 4px}.it{display:flex;justify-content:space-between;align-items:center;
padding:7px 12px;border-bottom:1px solid #eceeec}.it b{font-size:11.5px}.it small{display:block;font-size:9.5px;color:#5d6862}.it i{color:#0b5a33;font-style:normal}"""

ECID = """<div class=top>Proposições</div>
<div class=tabs><div class=tab>Câmara</div><div class=tab>Senado</div><div class="tab on">e-Cidadania</div></div>
<div class=busca>Buscar por ementa ou identificação (ex: PL 1234/2025)</div>
<div class=filtros><div class=f>Filtrar por tema</div><div class=f>Filtrar por tipo</div></div>
<div class=nota>Matérias do Senado que ainda tramitam. A votação é feita por você no site do Senado (e-Cidadania): o app só mostra o que está em andamento e os votos do arquivo que o Senado atualiza uma vez por dia (na página do Senado a contagem é em tempo real). Não é pesquisa de opinião.</div>
<div class=card><div class=cab><span class=id>PDL 124/2026</span><span class=dt>18/12/2026 &nbsp;☆</span></div>
<div class=txt>Aprova o ato que renova a permissão outorgada à Rádio Areia Dourada Ltda. para explorar serviço de radiodifusão sonora em frequência modulada no Município de Cabedelo, Estado da Paraíba.</div>
<div class=st>AGUARDANDO DESPACHO</div><div class=pe><span>Sem votos no arquivo diário do Senado</span><b>Abrir no e-Cidadania ↗</b></div></div>
<div class=card><div class=cab><span class=id>PL 6469/2026</span><span class=dt>18/12/2026 &nbsp;☆</span></div>
<div class=txt>Institui a Política Nacional de Economia Circular, estabelece mecanismos de estímulo, parâmetros e instrumentos de fortalecimento da responsabilidade na gestão corporativa, a produção e o consumo sustentáveis, e dá outras ...</div>
<div class=st>AGUARDANDO DESPACHO</div><div class=pe><span>Sem votos no arquivo diário do Senado</span><b>Abrir no e-Cidadania ↗</b></div></div>"""

BANC = """<div class=top>←&nbsp;&nbsp;Emendas coletivas</div>
<div class=chips><span class="chip on">Bancadas</span><span class=chip>Comissões</span></div>
<div class=chips><span class="chip on">2026</span><span class=chip>2025</span><span class=chip>2024</span><span class=chip>2023</span></div>
<div class=box><div class=v>R$ 7.891.540.228,56</div><div class=l>empenhados em 146 emendas de bancada em 2026</div>
<div class=mini>Liquidado: <b>R$ 5.375.279.332,33</b></div><div class=mini>Pago: <b>R$ 5.126.598.528,13</b></div>
<div class=mini>Restos a pagar pagos: <b>R$ 0,00</b></div>
<div class=ex>Emendas de bancada são apresentadas pela bancada de um estado (deputados e senadores) e as de comissão, por comissões do Congresso. Não são de um parlamentar individual e por isso não aparecem nos perfis. Valores publicados pelo Portal da Transparência do Governo Federal (consultado em 18/12/2026). São acumulados e podem mudar com o tempo; o ano em andamento está incompleto. O app não compara bancadas nem comissões: a lista segue a ordem alfabética.</div></div>
<div class=lst><h4>Bancadas em 2026</h4>
<div class=it><span><b>Bancada do Acre</b><small>10 emendas</small></span><i>›</i></div>
<div class=it><span><b>Bancada de Alagoas</b><small>5 emendas</small></span><i>›</i></div>
<div class=it><span><b>Bancada do Amapá</b><small>6 emendas</small></span><i>›</i></div>
<div class=it><span><b>Bancada do Amazonas</b><small>6 emendas</small></span><i>›</i></div>
<div class=it><span><b>Bancada da Bahia</b><small>6 emendas</small></span><i>›</i></div></div>"""


def gerar(pasta):
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    import subprocess
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "playwright"], check=True)
    subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"], check=False)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 380, "height": 608}, device_scale_factor=2)
        for nome, corpo in (("ecidadania.png", ECID), ("emendas_bancadas.png", BANC)):
            pg.set_content(f"<html><head><meta charset=utf-8><style>{CSS}</style></head><body>{corpo}</body></html>")
            pg.wait_for_timeout(300)
            pg.screenshot(path=str(pasta / nome))
        # recortes do topo das telas para os painéis do carrossel (formato largo)
        pg.set_viewport_size({"width": 380, "height": 608})
        for nome, corpo, altura in (("ecidadania_topo.png", ECID, 250), ("emendas_topo.png", BANC, 230)):
            pg.set_content(f"<html><head><meta charset=utf-8><style>{CSS}</style></head><body>{corpo}</body></html>")
            pg.wait_for_timeout(300)
            pg.screenshot(path=str(pasta / nome), clip={"x": 0, "y": 0, "width": 380, "height": altura})
        b.close()


if __name__ == "__main__":
    gerar(sys.argv[1])
