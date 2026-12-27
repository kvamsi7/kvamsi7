"""Draws the profile pictures and writes README.md from projects.toml."""
import math, re, sys, tomllib
from html import escape
from pathlib import Path
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT
THEMES = {
    "light": dict(ink="#17203D", mute="#56607D", line="#C5CCE0", panel="#EDF1FB", hot="#2F4BDB", warm="#E08A00", soft="#B9C5F3"),
    "dark": dict(ink="#E9EDFB", mute="#A3AECB", line="#3A4564", panel="#161E33", hot="#8DA2FF", warm="#FFB938", soft="#3B4A85"),
}
FONTS = {k: TTFont(ROOT / "fonts" / f"{v}.ttf") for k, v in
         dict(display="Bricolage-700", body="Atkinson-400", bold="Atkinson-600").items()}


def width(s, font, size):
    f = FONTS[font]; cmap, hmtx = f.getBestCmap(), f["hmtx"]
    return sum(hmtx[cmap.get(ord(c), ".notdef")][0] for c in s) * size / f["head"].unitsPerEm


def text(x, y, s, font, size, fill, extra=""):
    """Text as outlines, so it looks the same on every device."""
    f = FONTS[font]; gs, cmap, k = f.getGlyphSet(), f.getBestCmap(), size / f["head"].unitsPerEm
    pen = SVGPathPen(gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for c in s:
        g = cmap.get(ord(c), ".notdef")
        gs[g].draw(TransformPen(pen, (k, 0, 0, -k, x, y))); x += gs[g].width * k
    return f'<path fill="{fill}" {extra} d="{pen.getCommands()}"/>'


def wrap(s, font, size, w):
    lines = [""]
    for word in s.split():
        t = f"{lines[-1]} {word}".strip()
        if width(t, font, size) <= w: lines[-1] = t
        else: lines.append(word)
    return lines


def svg(w, h, body, style=""):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><style>{style}</style>{body}</svg>'


# --- hero -----------------------------------------------------------------
WORDS = "I build with language models and look inside them".split()
LOOKS = [(1, {0: 1, 4: .45}), (7, {6: 1, 4: .5}), (8, {4: 1, 3: .8})]  # word -> earlier words it draws on


def hero(c, mobile):
    n, period = len(LOOKS), 12
    style = "".join(
        f".s{i}{{opacity:0;animation:k{i} {period}s 3 forwards}}@keyframes k{i}{{"
        + (f"0%,{100/n-4:.0f}%{{opacity:1}}{100/n:.0f}%,96%{{opacity:0}}100%{{opacity:1}}" if i == 0 else
           f"0%,{i*100/n-4:.0f}%{{opacity:0}}{i*100/n:.0f}%,{(i+1)*100/n-4:.0f}%{{opacity:1}}{min((i+1)*100/n,100):.0f}%,100%{{opacity:0}}")
        + "}" for i in range(n))
    style += f"@media(prefers-reduced-motion:reduce){{.s0,.s1,.s2{{animation:none}}.s2{{opacity:1}}}}"
    b = []
    if mobile:
        W, H, size, gap = 400, 470, 26, 34
        b += [text(0, 42, "Katam Vamsi", "display", 46, c["ink"]), text(0, 90, "Krishna", "display", 46, c["ink"])]
        pos = [(0, 146 + i * gap, width(w, "bold", size)) for i, w in enumerate(WORDS)]
        b.append(text(0, 460, "Software engineer in ML, NLP and generative AI", "body", 17, c["mute"]))
    else:
        W, H, size = 840, 300, 31
        b.append(text(0, 58, "Katam Vamsi Krishna", "display", 66, c["ink"]))
        b.append(text(2, 94, "Software engineer in machine learning, NLP and generative AI", "body", 21, c["mute"]))
        sp = (W - 4 - sum(width(w, "bold", size) for w in WORDS)) / (len(WORDS) - 1); x, pos = 2, []
        for w in WORDS: pos.append((x, 278, width(w, "bold", size))); x += pos[-1][2] + sp
    for w, (x, y, _) in zip(WORDS, pos): b.append(text(x, y, w, "bold", size, c["ink"]))
    for i, (q, links) in enumerate(LOOKS):
        g = []
        for j, weight in links.items():
            (x1, y1, w1), (x2, y2, w2) = pos[q], pos[j]
            if mobile:
                a, d, X = y1 - 9, y2 - 9, max(p[2] for p in pos) + 16
                r = 26 + abs(q - j) * 24
                path = f"M{x1+w1+8:.0f} {a:.0f}H{X:.0f}C{X+r} {a:.0f} {X+r} {d:.0f} {X:.0f} {d:.0f}H{x2+w2+8:.0f}"
            else:
                a, d, y = x1 + w1 / 2, x2 + w2 / 2, y1 - 34
                r = min(40 + abs(a - d) * .28, 150)
                path = f"M{a:.0f} {y}C{a:.0f} {y-r:.0f} {d:.0f} {y-r:.0f} {d:.0f} {y}"
            g.append(f'<path d="{path}" fill="none" stroke="{c["hot"]}" stroke-width="{1.5+4*weight:.1f}" stroke-opacity="{.35+.65*weight:.2f}" stroke-linecap="round"/>')
            g.append(text(x2, y2, WORDS[j], "bold", size, c["hot"]))
        g.append(text(pos[q][0], pos[q][1], WORDS[q], "bold", size, c["warm"]))
        b.append(f'<g class="s{i}">{"".join(g)}</g>')
    return svg(W, H, "".join(b), style)


# --- project pictures (400 x 132) -----------------------------------------
def rect(x, y, w, h, f, r=2, extra=""): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{f}" {extra}/>'
def dot(x, y, r, f): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{f}"/>'
def line(d, s, w=2, extra=""): return f'<path d="{d}" fill="none" stroke="{s}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" {extra}/>'


def art_features(c):
    lit = {9: 74, 10: 40, 23: 88, 31: 52}
    return "".join(rect(24 + i * 9.2, 110 - (h := lit.get(i, 5 + 9 * abs(math.sin(i * 2.3)))), 5.5, h,
                        c["warm"] if i == 23 else c["hot"] if i in lit else c["soft"]) for i in range(40))


def art_books(c):
    b, x = [], 26
    for i in range(17):
        w, h = 13 + (i * 7) % 12, 56 + (i * 23) % 34
        f = c["warm"] if i == 5 else c["hot"] if i in (8, 13) else c["soft"]
        b.append(rect(x, 112 - h, w, h, f)); x += w + 3
    return "".join(b) + line("M20 113H392", c["line"], 3)


def art_layers(c):
    b, x = [], 28
    for i, (s, n) in enumerate([(78, 2), (56, 3), (36, 4), (20, 5)]):
        for k in range(n): b.append(rect(x + k * 9, 66 - s / 2, s, s, c["panel"], 3, f'stroke="{c["hot"]}" stroke-width="2"'))
        x += s + n * 9 + 5
    return "".join(b) + dot(376, 50, 8, c["warm"]) + dot(376, 82, 8, c["soft"])


def art_pages(c):
    b = []
    for p in range(3):
        x = 30 + p * 74; b.append(rect(x, 22, 62, 88, c["soft"], 4, 'fill-opacity=".55"'))
        for l in range(6):
            hit = (p, l) in ((0, 3), (2, 1)); b.append(rect(x + 9, 34 + l * 12, 44 - (l * 11 + p * 5) % 16, 4.5, c["warm"] if hit else c["mute"], 2, '' if hit else 'fill-opacity=".45"'))
    b.append(f'<path d="M272 34h98a10 10 0 0 1 10 10v40a10 10 0 0 1-10 10h-78l-16 14v-14h-4a10 10 0 0 1-10-10v-40a10 10 0 0 1 10-10z" fill="{c["hot"]}"/>')
    return "".join(b) + "".join(rect(278, 50 + i * 14, w, 5, c["panel"]) for i, w in enumerate((82, 64, 40)))


def art_boundary(c):
    b = [line("M120 118C170 60 240 104 300 16", c["ink"], 2, 'stroke-dasharray="2 7"')]
    for i in range(48):
        x, y = 28 + (i % 12) * 31 + (i * 13) % 11, 24 + (i // 12) * 27 + (i * 7) % 13
        edge = 120 + (118 - y) * 1.75
        if abs(x - edge) > 20: b.append(dot(x, y, 4.5, c["hot"] if x < edge else c["warm"]))
    return "".join(b)


def art_routes(c):
    b = [rect(28, 50, 62, 32, c["hot"], 5)]
    for i, y in enumerate((24, 52, 80, 108)):
        on = i == 1; b.append(line(f"M98 66C170 66 180 {y} 250 {y}H300", c["warm"] if on else c["soft"], 4 if on else 2.5))
        b.append(rect(308, y - 9, 74, 18, c["warm"] if on else c["soft"], 4))
    return "".join(b)


def art_tokens(c):
    b, x, y = [], 28, 30
    for i in range(15):
        w = 28 + (i * 31) % 52
        if x + w > 386: x, y = 28, y + 28
        b.append(rect(x, y, w, 18, c["warm"] if i == 7 else c["hot"] if i in (2, 11) else c["soft"], 5)); x += w + 8
    return "".join(b)


def card(p, c):
    W, H = 412, 256  # the last 12 pixels are the gap between columns
    b = [rect(0, 0, W - 12, 132, c["panel"], 10), globals()["art_" + p.get("art", "tokens")](c),
         text(0, 162, p["title"], "bold", 21, c["ink"])]
    lines = wrap(p["summary"], "body", 16, W - 12)
    if len(lines) > 2: sys.exit(f'"{p["title"]}": shorten the summary, it needs more than two lines.')
    b += [text(0, 187 + i * 21, l, "body", 16, c["mute"]) for i, l in enumerate(lines)]
    b.append(text(0, 187 + len(lines) * 21 + 5, ", ".join(p["stack"]), "bold", 14.5, c["hot"]))
    return svg(W, H, "".join(b))


def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def picture(name, alt, w):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg">'
            f'<img src="assets/{name}-light.svg" width="{w}" alt="{escape(alt)}"></picture>')


def main():
    projects = tomllib.loads((ROOT / "projects.toml").read_text())["project"]
    assets = OUT / "assets"; assets.mkdir(parents=True, exist_ok=True)
    for old in assets.glob("project-*.svg"): old.unlink()
    for t, c in THEMES.items():
        for m in (False, True): (assets / f"hero-{'phone' if m else 'wide'}-{t}.svg").write_text(hero(c, m))
        for p in projects:
            if p.get("featured"): (assets / f'project-{slug(p["title"])}-{t}.svg').write_text(card(p, c))
    cards = "".join(f'<a href="{p["url"]}">{picture("project-" + slug(p["title"]), p["title"] + ". " + p["summary"], 412)}</a>'
                      for p in projects if p.get("featured"))
    groups = {}
    for p in projects:
        if not p.get("featured"): groups.setdefault(p.get("group", "Other"), []).append(p)
    more = "\n\n".join(f"<details>\n<summary><b>{g}</b> ({len(ps)})</summary>\n\n" + "\n".join(f'- [{p["title"]}]({p["url"]}): {p["summary"]}' for p in ps) + "\n\n</details>"
                       for g, ps in groups.items())
    readme = (ROOT / "README.template.md").read_text().replace("{{cards}}", cards).replace("{{more}}", more)
    (OUT / "README.md").write_text(readme)


if __name__ == "__main__":
    main()
