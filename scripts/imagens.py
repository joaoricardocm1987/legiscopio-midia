"""Imagens livres para as artes do Legiscópio (Wikimedia Commons).

Só aceita licenças livres que permitem uso com crédito: domínio público, CC0, CC BY e CC BY-SA.
Muitas fotos da Agência Brasil (CC BY) estão no Commons.

Uso:
    import imagens
    info = imagens.obter({"busca": "sala de espera hospital"}, destino)       # 1º resultado aceito
    info = imagens.obter({"commons": "File:Exemplo.jpg"}, destino)             # arquivo exato
    info = imagens.obter({"url": "https://...", "credito": "Foto: X"}, destino)
    -> {"arquivo": Path, "credito": "Foto: Autor / Wikimedia Commons (CC BY 4.0)", "pagina": url}

    imagens.candidatos(["consulta 1", "consulta 2"], pasta)  # grava candidatos.json e candidatos.jpg
"""
import html
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "LegiscopioBot/1.0 (https://legiscopio.com.br; contato@legiscopio.com.br)"}
LIVRES = ("public domain", "pd", "cc0", "cc by", "cc-by")


def _get(url, binario=False):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        dados = r.read()
    return dados if binario else json.loads(dados.decode("utf-8"))


def _limpa(t):
    t = re.sub(r"<[^>]+>", "", t or "")
    return html.unescape(t).strip()


def _licenca_ok(lic):
    lic = (lic or "").lower()
    if re.search(r"\b(nc|nd)\b", lic.replace("-", " ")):
        return False
    return any(x in lic for x in LIVRES)


def _info_paginas(params):
    base = {"action": "query", "format": "json", "prop": "imageinfo",
            "iiprop": "url|extmetadata|size|mime", "iiurlwidth": "1600"}
    base.update(params)
    d = _get(API + "?" + urllib.parse.urlencode(base))
    out = []
    for p in (d.get("query", {}).get("pages", {}) or {}).values():
        if "imageinfo" not in p:
            continue
        ii = p["imageinfo"][0]
        if not ii.get("mime", "").startswith("image/") or ii.get("mime") == "image/svg+xml":
            continue
        m = ii.get("extmetadata", {})
        lic = _limpa(m.get("LicenseShortName", {}).get("value"))
        autor = _limpa(m.get("Artist", {}).get("value"))[:80] or "autor desconhecido"
        out.append({
            "titulo": p["title"], "indice": p.get("index", 0),
            "url": ii.get("thumburl") or ii["url"], "pagina": ii.get("descriptionurl"),
            "largura": ii.get("width"), "altura": ii.get("height"),
            "licenca": lic, "autor": autor,
            "descricao": _limpa(m.get("ImageDescription", {}).get("value"))[:200],
            "livre": _licenca_ok(lic),
        })
    return sorted(out, key=lambda x: x["indice"])


def buscar(consulta, n=12):
    return _info_paginas({"generator": "search", "gsrnamespace": "6", "gsrsearch": consulta, "gsrlimit": str(n)})


def credito(info):
    return f"Foto: {info['autor']} / Wikimedia Commons ({info['licenca']})"


def obter(spec, destino):
    destino = Path(destino)
    if spec.get("url"):
        destino.write_bytes(_get(spec["url"], binario=True))
        return {"arquivo": destino, "credito": spec.get("credito", ""), "pagina": spec["url"]}
    if spec.get("commons"):
        res = _info_paginas({"titles": spec["commons"]})
    else:
        res = buscar(spec["busca"])
    res = [r for r in res if r["livre"] and (r["largura"] or 0) >= 800]
    if not res:
        raise RuntimeError(f"nenhuma imagem livre para {spec}")
    r = res[0]
    destino.write_bytes(_get(r["url"], binario=True))
    return {"arquivo": destino, "credito": spec.get("credito") or credito(r), "pagina": r["pagina"]}


def candidatos(consultas, pasta, por_consulta=8):
    """Grava pasta/candidatos.json e pasta/candidatos.jpg (folha numerada) para escolher à mão."""
    from io import BytesIO
    from PIL import Image, ImageDraw, ImageFont
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    lista = []
    for c in consultas:
        try:
            for r in buscar(c, por_consulta * 2):
                if r["livre"] and (r["largura"] or 0) >= 800 and r["titulo"] not in [x["titulo"] for x in lista]:
                    r["consulta"] = c
                    lista.append(r)
                    if sum(1 for x in lista if x["consulta"] == c) >= por_consulta:
                        break
        except Exception as e:  # noqa: BLE001
            print("falhou", c, e)
    for i, r in enumerate(lista, 1):
        r["n"] = i
    (pasta / "candidatos.json").write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding="utf-8")
    cols, tw, th = 6, 320, 220
    rows = (len(lista) + cols - 1) // cols or 1
    folha = Image.new("RGB", (cols * tw, rows * (th + 26)), "white")
    d = ImageDraw.Draw(folha)
    try:
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
    except Exception:  # noqa: BLE001
        f = ImageFont.load_default()
    for k, r in enumerate(lista):
        try:
            u = r["url"].replace("/1600px-", "/400px-")
            im = Image.open(BytesIO(_get(u, binario=True))).convert("RGB")
            im.thumbnail((tw - 6, th - 6))
            x, y = (k % cols) * tw, (k // cols) * (th + 26)
            folha.paste(im, (x + 3, y + 26))
            d.text((x + 4, y + 3), f"{r['n']} · {r['licenca'][:14]}", fill="black", font=f)
        except Exception as e:  # noqa: BLE001
            print("miniatura falhou", r["titulo"], e)
    folha.save(pasta / "candidatos.jpg", quality=82)
    return lista
