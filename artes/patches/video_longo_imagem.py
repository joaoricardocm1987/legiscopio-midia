import sys
from pathlib import Path
f = Path(sys.argv[1]); s = f.read_text(encoding="utf-8")
if 'tipo == "imagem"' in s:
    print("já tem imagem"); sys.exit()
reps = [
 ('    if tipo in ("capa", "capa_semana"):\n        nome = "acenando"',
  '    if tipo in ("capa", "capa_semana") or v.get("tela_cheia"):\n        nome = "acenando"'),
 ('    elif tipo == "capa":\n        f = BK(96)',
  '''    elif tipo == "imagem":  # tela pronta (PNG) dentro do painel, com cantos arredondados e sombra
        im = Image.open(ROOT / v["arquivo"]).convert("RGB")
        bw, bh = x1 - x0, y1 - y0 - 10
        esc = min(bw / im.width, bh / im.height)
        im = im.resize((round(im.width * esc), round(im.height * esc)), Image.LANCZOS)
        px, py = x0 + (bw - im.width) // 2, y0 + off
        sombra = Image.new("RGB", (im.width, im.height), (200, 210, 202))
        m = Image.new("L", im.size, 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=28, fill=255)
        img.paste(sombra, (px + 8, py + 10), m)
        img.paste(im, (px, py), m)
        d.rounded_rectangle([px, py, px + im.width - 1, py + im.height - 1], radius=28, outline=BORDA, width=3)

    elif tipo == "capa":
        f = BK(96)'''),
 ('def visual_em(base, v, p, t, dur, dy):\n',
  '''def visual_em(base, v, p, t, dur, dy):
    if v.get("tipo") == "imagem" and v.get("tela_cheia"):  # capa em tela cheia (a Lupa entra por cima)
        if v["arquivo"] not in _cheia_cache:
            _cheia_cache[v["arquivo"]] = Image.open(ROOT / v["arquivo"]).convert("RGB").resize((W, H), Image.LANCZOS)
        im = _cheia_cache[v["arquivo"]]
        a = suave(p)
        return Image.blend(base, im, a) if a < 1 else im.copy()
'''),
 ('            if cache_leg:\n',
  '            if cache_leg and not v.get("tela_cheia"):\n'),
]
for a, b in reps:
    assert s.count(a) == 1, a[:60]
    s = s.replace(a, b)
s = s.replace("def visual_em(base, v, p, t, dur, dy):", "_cheia_cache = {}\n\n\ndef visual_em(base, v, p, t, dur, dy):", 1)
f.write_text(s, encoding="utf-8")
print("video_longo: tipo imagem adicionado")
