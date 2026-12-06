#!/usr/bin/env python3
"""Builds the animated SVGs of the org README (profile/README.md).

    pip install pillow fonttools brotli
    python3 scripts/render.py

Sources live in assets/readme/src: the app's grey map (monorepo
apps/web/src/assets/marketing/map-bg.jpg), the logo (apps/web/public/brand),
Lato (the app's font) and the App Store screenshots exported from Moonjar.
Every SVG is self-contained (images and font subsets inlined as data URIs),
because GitHub serves README images through its proxy with no outside loads.
"""
import base64
import json
import io
import re
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets/readme/src"
OUT = ROOT / "assets/readme"

# DESIGN.md of the monorepo: ink + one hue per kind of content
INK, TEXT, SOFT, LINE = "#242526", "#4d5157", "#7b8087", "#d9dde3"
SPOT, SHOP, SESSION, EVENT = "#289bd2", "#40c814", "#ee682a", "#b132ce"
BLUE = "#1d7fb3"  # spot blue dark enough for text

# Rounded floors of the public counters (get_platform_stats: 31,677 / 16,769 / 8,740 on 2026-12-06).
# Static on purpose: raise a floor by hand when the real number is far past it.
STATS = [("30,000+", "spots"), ("16,000+", "riders"), ("8,500+", "cities")]

SANS = "Lato, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def jpg_uri(img, q=78):
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=q, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def font_face(weight, file, text):
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga"]
    f = TTFont(SRC / file)
    s = subset.Subsetter(opts)
    s.populate(text=text)
    s.subset(f)
    buf = io.BytesIO()
    f.flavor = "woff2"
    f.save(buf)
    b = base64.b64encode(buf.getvalue()).decode()
    return f"@font-face{{font-family:Lato;font-weight:{weight};src:url(data:font/woff2;base64,{b}) format('woff2')}}"


def lato(text):
    # one subset for all weights: every glyph any SVG here may use
    chars = text + "0123456789,.·★→●+ "
    return "".join(font_face(w, f"Lato-{n}.ttf", chars) for w, n in ((400, "Regular"), (700, "Bold"), (900, "Black")))


def logo_paths(file):
    svg = (SRC / file).read_text()
    return "".join(f'<path d="{d}"/>' for d in re.findall(r' d="([^"]+)"', svg))


MARK = logo_paths("rmp-logo.svg")  # artboard 1000, mark bbox 174,364 639x288
WORDMARK = logo_paths("rmp-logo-wordmark.svg")  # bbox 180,305 639x374


def doc(w, h, label, css, body, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">'
            f"<title>{esc(label)}</title><defs><style>{css}</style>{defs}</defs>{body}</svg>\n")


# --------------------------------------------------------------------------
# hero: the app's map, pins dropping like in the app, a spot card popping up
# --------------------------------------------------------------------------
def pin(x, y, colour, delay, big=False):
    s = 1.6 if big else 1.15
    mark = f'<svg x="-6.4" y="-25.8" width="12.8" height="12.8" viewBox="174 220 640 576" fill="#fff">{MARK}</svg>'
    return (f'<g transform="translate({x},{y})"><ellipse class="sh" style="animation-delay:{delay}s" rx="{6*s}" ry="{2*s}" fill="{INK}" opacity=".22"/>'
            f'<g class="pin" style="animation-delay:{delay}s"><g transform="scale({s})">'
            f'<path d="M0 0C-3.4-5.6-12-9.6-12-19.4a12 12 0 1 1 24 0C12-9.6 3.4-5.6 0 0z" fill="#fff" stroke="{INK}" stroke-opacity=".18" stroke-width=".8"/>'
            f'<circle cy="-19.4" r="9" fill="{colour}"/>{mark}</g></g></g>')


def cluster(x, y, n, delay):
    return (f'<g transform="translate({x},{y})"><g class="pop" style="animation-delay:{delay}s">'
            f'<circle r="16" fill="#fff" stroke="{INK}" stroke-opacity=".22"/>'
            f'<text y="4.5" font-size="12.5" font-weight="700" fill="{INK}" text-anchor="middle">{n}</text></g></g>')


def hero():
    W, H = 1280, 480
    m = Image.open(SRC / "map-bg.jpg")  # 2560x1440, the Seine through Paris
    m = m.crop((0, 180, 2560, 1140)).resize((1600, 600), Image.LANCZOS)
    photo = Image.open(SRC / "02-AS-EN-02-map-card.jpg").crop((262, 1966, 1058, 2250)).resize((300, 107), Image.LANCZOS)

    D = 12  # loop length, s
    SHIFT = 5  # start mid-loop: a still frame shows the map full
    pins = [  # x, y, colour
        (700, 120, SPOT), (772, 210, SPOT), (842, 92, SHOP), (905, 176, SPOT), (968, 252, EVENT),
        (1030, 110, SPOT), (1100, 200, SESSION), (1168, 128, SPOT), (1215, 238, SHOP), (742, 318, SPOT),
        (858, 300, SPOT), (1060, 272, SPOT),
    ]
    order = sorted(range(len(pins)), key=lambda i: pins[i][0] + pins[i][1] * 0.6)
    marks = []
    for k, i in enumerate(order):
        x, y, c = pins[i]
        marks.append(pin(x, y, c, round(0.35 + k * 0.16 - SHIFT, 2)))
    clusters = cluster(660, 236, "10+", 0.5 - SHIFT) + cluster(1240, 64, "7", 1.1 - SHIFT) + cluster(812, 410, "10+", 1.6 - SHIFT)

    # the selected spot: bigger orange pin, ring, then its card
    sel = (948, 372)
    ring = f'<circle class="ring" cx="{sel[0]}" cy="{sel[1]-28}" r="14" fill="none" stroke="{SESSION}" stroke-width="2"/>'
    selpin = pin(sel[0], sel[1], SESSION, 2.5 - SHIFT, big=True)
    cx, cy, cw, ch = 990, 300, 262, 152
    card = (f'<g class="card" style="animation-delay:{-SHIFT}s"><rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="14" fill="#fff" filter="url(#ds)"/>'
            f'<clipPath id="ph"><rect x="{cx+8}" y="{cy+8}" width="{cw-16}" height="82" rx="9"/></clipPath>'
            f'<image href="{jpg_uri(photo, 82)}" x="{cx+8}" y="{cy+8}" width="{cw-16}" height="88" preserveAspectRatio="xMidYMid slice" clip-path="url(#ph)"/>'
            f'<rect x="{cx+cw-56}" y="{cy+64}" width="40" height="18" rx="9" fill="#fff" opacity=".9"/><text x="{cx+cw-36}" y="{cy+77}" font-size="10.5" fill="{INK}" text-anchor="middle">2 km</text>'
            f'<text x="{cx+14}" y="{cy+112}" font-size="15" font-weight="900" fill="{INK}">EGP 18 skatepark</text>'
            f'<circle cx="{cx+157}" cy="{cy+107}" r="4" fill="#22b66b"/><text x="{cx+165}" y="{cy+111.5}" font-size="11.5" fill="{TEXT}">Open</text>'
            f'<text x="{cx+14}" y="{cy+135}" font-size="12" fill="{TEXT}"><tspan fill="{SPOT}">★</tspan> 5.0 (1) · Skatepark</text>'
            f'<rect x="{cx+cw-92}" y="{cy+121}" width="78" height="22" rx="11" fill="{SPOT}"/><text x="{cx+cw-53}" y="{cy+136}" font-size="11.5" font-weight="700" fill="#fff" text-anchor="middle">Directions</text></g>')

    # left column
    tx = 64
    lw = 210
    lh = lw * 374 / 639
    logo = f'<svg x="{tx-4}" y="44" width="{lw}" height="{lh:.1f}" viewBox="180 305 639 374" fill="{INK}">{WORDMARK}</svg>'
    title = (f'<text class="t1" x="{tx}" y="226" font-size="48" font-weight="900" letter-spacing="-1" fill="{INK}">Made by riders,</text>'
             f'<text class="t2" x="{tx}" y="280" font-size="48" font-weight="900" letter-spacing="-1" fill="{BLUE}">for riders.</text>')
    sub = (f'<text class="t3" x="{tx}" y="320" font-size="18" fill="{TEXT}">Skateparks, street spots, pumptracks, shops and contests,</text>'
           f'<text class="t3" x="{tx}" y="345" font-size="18" fill="{TEXT}">mapped by the riders who ride them.</text>')

    # odometer counters
    counters, x = [], tx
    for value, label in STATS:
        counters.append(f'<text x="{x}" y="406" font-size="30" font-weight="900" fill="{INK}">{value}</text><text x="{x}" y="430" font-size="13" font-weight="700" letter-spacing="1.4" fill="{SOFT}">{label.upper()}</text>')
        x += len(value) * 17 + 44

    css = (lato("Made by riders,for riders.Skateparks, street spots, pumptracks, shops and contests,mapped by the riders who ride them.SPOTSRIDERSCITIESEGP 18 skateparkOpen5.0 (1) · SkateparkDirections2 km10+7")
           + f"text{{font-family:{SANS}}}"
           + f".pin{{animation:pin {D}s cubic-bezier(.3,1.5,.5,1) infinite both}}@keyframes pin{{0%,2%{{transform:translateY(-40px);opacity:0}}4%{{opacity:1}}8%,86%{{transform:translateY(0);opacity:1}}91%,100%{{transform:translateY(0);opacity:0}}}}"
           + f".sh{{transform-box:fill-box;transform-origin:center;animation:sh {D}s ease-out infinite both}}@keyframes sh{{0%,2%{{transform:scale(.2);opacity:0}}8%,86%{{transform:scale(1);opacity:.22}}91%,100%{{opacity:0}}}}"
           + f".pop{{transform-box:fill-box;transform-origin:center;animation:pop {D}s cubic-bezier(.3,1.5,.5,1) infinite both}}@keyframes pop{{0%,2%{{transform:scale(0);opacity:0}}7%,86%{{transform:scale(1);opacity:1}}91%,100%{{transform:scale(1);opacity:0}}}}"
           + f".ring{{transform-box:fill-box;transform-origin:center;animation:ring 2s ease-out infinite;opacity:0}}@keyframes ring{{0%{{transform:scale(.6);opacity:.9}}100%{{transform:scale(2.4);opacity:0}}}}"
           + f".card{{transform-box:fill-box;transform-origin:0% 100%;animation:card {D}s cubic-bezier(.32,.72,0,1) infinite both}}@keyframes card{{0%,26%{{transform:translateY(16px) scale(.94);opacity:0}}31%,84%{{transform:none;opacity:1}}88%,100%{{transform:translateY(8px);opacity:0}}}}"
           + ""
           + "")
    defs = (f'<clipPath id="all"><rect width="{W}" height="{H}" rx="16"/></clipPath><clipPath id="oc"><rect x="0" y="378" width="{W}" height="38"/></clipPath>'
            f'<linearGradient id="fade"><stop offset="0" stop-color="#fff" stop-opacity=".95"/><stop offset=".42" stop-color="#fff" stop-opacity=".9"/><stop offset=".55" stop-color="#fff" stop-opacity=".45"/><stop offset=".66" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<filter id="ds" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="6" stdDeviation="9" flood-color="{INK}" flood-opacity=".18"/></filter>')
    body = (f'<g clip-path="url(#all)"><rect width="{W}" height="{H}" fill="#f4f4f6"/>'
            f'<image href="{jpg_uri(m, 70)}" width="{W}" height="{H}" preserveAspectRatio="none"/>'
            f'<rect width="{W}" height="{H}" fill="url(#fade)"/>'
            f'{clusters}{"".join(marks)}{ring}{selpin}{card}'
            f'{logo}{title}{sub}{"".join(counters)}</g>'
            f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="15.5" fill="none" stroke="{LINE}"/>')
    return doc(W, H, "RideMyPark, made by riders for riders: skateparks, street spots, pumptracks, shops and contests, mapped by the riders who ride them.", css, body, defs)


# --------------------------------------------------------------------------
# screens: the five App Store screenshots, rising in then floating
# --------------------------------------------------------------------------
SHOTS = ["01-AS-EN-01-map", "02-AS-EN-02-map-card", "03-AS-EN-03-spot-page", "04-AS-EN-04-filters", "05-AS-EN-05-event"]


def screens():
    W, H = 1280, 580
    w, h, gap = 230, 500, 20
    x0 = (W - (5 * w + 4 * gap)) / 2
    parts = []
    for i, name in enumerate(SHOTS):
        img = Image.open(SRC / f"{name}.jpg").resize((w * 2, h * 2), Image.LANCZOS)
        x = x0 + i * (w + gap)
        parts.append(
            f'<g><g class="fl" style="animation-delay:{-i * 1.3:.1f}s">'
            f'<clipPath id="s{i}"><rect x="{x}" y="40" width="{w}" height="{h}" rx="20"/></clipPath>'
            f'<rect x="{x}" y="40" width="{w}" height="{h}" rx="20" fill="#e8f1f8" filter="url(#ds)"/>'
            f'<image href="{jpg_uri(img, 80)}" x="{x}" y="40" width="{w}" height="{h}" clip-path="url(#s{i})"/></g></g>')
    css = (".fl{animation:fl 6.5s ease-in-out infinite}@keyframes fl{0%,100%{transform:translateY(0)}50%{transform:translateY(-8px)}}")
    defs = '<filter id="ds" x="-20%" y="-10%" width="140%" height="125%"><feDropShadow dx="0" dy="10" stdDeviation="12" flood-color="#0e1116" flood-opacity=".22"/></filter>'
    return doc(W, H, "The RideMyPark app: every spot on one map, see the spot before you ride it, every ramp, rail and ledge listed, filter by what you ride, contests and jams near you.", css, "".join(parts), defs)


# --------------------------------------------------------------------------
# terminal: the CLI, typed then answered (output from apps/cli/README.md)
# --------------------------------------------------------------------------
def terminal():
    W = 1280
    cmd = "npx @ridemypark/cli search --near Bordeaux --spot-type skatepark --limit 3"
    out = [("3 of 80 results (page 1/27)", "dim")]
    for name, addr, slug in [
        ("Quai des Chartrons skatepark", "83 Quai Des Chartrons, 33300 Bordeaux, France", "quai-des-chartrons-skatepark"),
        ("Hangar Darwin skatepark", "Allée Cavalière, 33100 Bordeaux, France", "hangar-darwin-skatepark"),
        ("Zoom skatepark", "5 Cours Du Médoc, 33300 Bordeaux, France", "zoom-skatepark"),
    ]:
        out += [("", None), (name, "name"), ("  " + addr, "dim"), ("  https://ridemypark.com/spots/" + slug, "url")]
    LH, top = 25, 96
    H = top + (len(out) + 1) * LH + 14
    D = 14
    SH = 8  # start mid-loop: a still frame shows the full answer
    cw = 9.6  # monospace advance at 16px
    typing = 2.6
    ty = 76
    lines = []
    for i, (t, kind) in enumerate(out):
        if not t:
            continue
        y = top + (i + 1) * LH
        if kind == "name":
            txt = f'<tspan fill="#f6f7f9" font-weight="700">{esc(t)}</tspan> <tspan fill="{SPOT}">[skatepark]</tspan>'
        elif kind == "url":
            txt = f'<tspan fill="#7fd45b">{esc(t)}</tspan>'
        else:
            txt = f'<tspan fill="#8b919a">{esc(t)}</tspan>'
        start = (0.6 + typing + 0.35 + i * 0.07) / D * 100
        lines.append(f'<text class="o" x="{60 if t.startswith(" ") else 40}" y="{y}" style="animation-delay:0s;--s:{start:.2f}%">{txt}</text>')
    # per-line keyframes (simple and robust in GitHub's renderer)
    kf = []
    for i, l in enumerate(lines):
        s = float(re.search(r"--s:([\d.]+)%", l).group(1))
        kf.append(f".o{i}{{animation:o{i} {D}s steps(1,end) -{SH}s infinite both}}@keyframes o{i}{{0%,{s:.2f}%{{opacity:0}}{s+0.01:.2f}%,92%{{opacity:1}}93%,100%{{opacity:0}}}}")
        lines[i] = l.replace('class="o"', f'class="o{i}"')
    tw = len(cmd) * cw
    t0, t1 = 0.6 / D * 100, (0.6 + typing) / D * 100
    css = (f"text{{font-family:{MONO};font-size:16px}}"
           + f".ty{{animation:ty {D}s steps({len(cmd)},end) -{SH}s infinite both}}@keyframes ty{{0%,{t0:.2f}%{{width:0}}{t1:.2f}%,92%{{width:{tw:.0f}px}}93%,100%{{width:0}}}}"
           + f".cur{{animation:cur {D}s steps({len(cmd)},end) -{SH}s infinite both,bl 1s steps(1) infinite}}@keyframes cur{{0%,{t0:.2f}%{{transform:translateX(0)}}{t1:.2f}%,92%{{transform:translateX({tw:.0f}px)}}93%,100%{{transform:translateX(0)}}}}"
           + "@keyframes bl{50%{opacity:0}}"
           + "".join(kf))
    defs = f'<clipPath id="tc"><rect class="ty" x="66" y="{ty-20}" width="0" height="28"/></clipPath><clipPath id="win"><rect width="{W}" height="{H}" rx="14"/></clipPath>'
    body = (f'<g clip-path="url(#win)"><rect width="{W}" height="{H}" fill="#0e1116"/><rect width="{W}" height="40" fill="#171b22"/>'
            f'<circle cx="24" cy="20" r="6" fill="#e5484d"/><circle cx="44" cy="20" r="6" fill="#f3a93b"/><circle cx="64" cy="20" r="6" fill="#22b66b"/>'
            f'<text x="{W/2}" y="25" fill="#7b8087" text-anchor="middle" style="font-size:13px">ridemypark</text>'
            f'<text x="40" y="{ty}" fill="{SPOT}" font-weight="700">$</text>'
            f'<text x="66" y="{ty}" fill="#f6f7f9" clip-path="url(#tc)">{esc(cmd)}</text>'
            f'<rect class="cur" x="68" y="{ty-16}" width="9" height="20" fill="#f6f7f9" opacity=".85"/>'
            f'{"".join(lines)}</g>')
    return doc(W, H, f"$ {cmd}: the RideMyPark CLI lists the skateparks of Bordeaux.", css, body, defs)


# --------------------------------------------------------------------------
# buttons: stores, site and socials, drawn here instead of shields.io
# (icons from simple-icons, CC0, in assets/readme/src/icons.json)
# --------------------------------------------------------------------------
ICONS = json.loads((SRC / "icons.json").read_text())


def icon(name, x, y, size, fill="#fff"):
    return f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 24 24" fill="{fill}"><path d="{ICONS[name]}"/></svg>'


def store(name, small, big, w):
    H = 56
    body = (f'<rect x=".5" y=".5" width="{w-1}" height="{H-1}" rx="12" fill="#0e1116" stroke="#3d444d"/>'
            + icon(name, 16, 14, 28)
            + f'<text x="54" y="24" font-size="11" font-weight="700" letter-spacing=".3" fill="#c9ced6">{esc(small)}</text>'
            + f'<text x="54" y="44" font-size="20" font-weight="900" fill="#fff">{esc(big)}</text>')
    return doc(w, H, f"{small} {big}", lato(small + big) + f"text{{font-family:{SANS}}}", body)


def site():
    w, H = 214, 56
    mark = f'<svg x="14" y="12" width="34" height="32" viewBox="174 300 640 416" fill="#fff">{MARK}</svg>'
    body = (f'<rect width="{w}" height="{H}" rx="12" fill="{SPOT}"/>{mark}'
            f'<text x="56" y="24" font-size="11" font-weight="700" letter-spacing=".3" fill="#e3f3fb">On the web</text>'
            f'<text x="56" y="44" font-size="20" font-weight="900" fill="#fff">ridemypark.com</text>')
    return doc(w, H, "ridemypark.com", lato("On the webridemypark.com") + f"text{{font-family:{SANS}}}", body)


def social(name, label, colour):
    H = 36
    w = 44 + round(len(label) * 8.2) + 14
    body = (f'<rect width="{w}" height="{H}" rx="18" fill="{colour}"/>' + icon(name, 14, 9, 18)
            + f'<text x="42" y="23.5" font-size="14" font-weight="700" fill="#fff">{esc(label)}</text>')
    return doc(w, H, label, lato(label) + f"text{{font-family:{SANS}}}", body)


BUTTONS = {
    "btn-appstore": lambda: store("apple", "Download on the", "App Store", 196),
    "btn-googleplay": lambda: store("googleplay", "GET IT ON", "Google Play", 206),
    "btn-site": site,
    "btn-discord": lambda: social("discord", "Discord", "#5865F2"),
    "btn-instagram": lambda: social("instagram", "Instagram", "#E1306C"),
    "btn-youtube": lambda: social("youtube", "YouTube", "#FF0000"),
    "btn-facebook": lambda: social("facebook", "Facebook", "#0866FF"),
}


if __name__ == "__main__":
    for name, fn in (("hero", hero), ("screens", screens), ("terminal", terminal), *BUTTONS.items()):
        p = OUT / f"{name}.svg"
        p.write_text(fn())
        print(f"{p.relative_to(ROOT)}  {p.stat().st_size // 1024} KB")
