#!/usr/bin/env python3
"""Regenerate the visuals in this folder from runME's real star history.

    python3 assets/generate.py            # fetches the starred list with `gh api`
    python3 assets/generate.py stars.json # or reads a saved list (see load_stars)

Writes 12 SVGs: {hero, chronicle} x {wide, medium, narrow} x {light, dark}.
README.md picks one per GitHub theme (#gh-…-mode-only) and per breakpoint
(<picture><source media>); the totals quoted in README.md are hand-written,
so update them here if the numbers move.
"""
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

YEARS = list(range(2014, 2027))
ORDER = ["java", "python", "web", "clang", "rust", "go", "other"]
LABEL = {"java": "Java", "python": "Python", "web": "JS/TS", "clang": "C/C++",
         "rust": "Rust", "go": "Go", "other": "Other"}

# Chrome colours follow GitHub Primer, language colours follow GitHub Linguist
# (nudged for contrast on each background).
THEMES = {
    "light": {
        "border": "#d1d9e0", "bg": "#f6f8fa", "fg": "#1f2328", "muted": "#59636e",
        "grid": "#d1d9e0", "accent": "#b5650a",
        "fam": {"java": "#b07219", "python": "#3572a5", "web": "#d4ad0c",
                "clang": "#e8507d", "rust": "#cd8a62", "go": "#0a9ed3", "other": "#8c959f"},
    },
    "dark": {
        "border": "#3d444d", "bg": "#151b23", "fg": "#f0f6fc", "muted": "#9198a1",
        "grid": "#3d444d", "accent": "#e3b341",
        "fam": {"java": "#e08b3d", "python": "#6cb2f0", "web": "#e9d44d",
                "clang": "#ff7bab", "rust": "#f4c2a3", "go": "#3ad1f5", "other": "#8b949e"},
    },
}

SANS = ("-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', "
        "'Microsoft YaHei', 'Noto Sans CJK SC', 'Source Han Sans SC', Helvetica, Arial, sans-serif")
SERIF = ("'Iowan Old Style', 'Palatino Linotype', Palatino, 'Book Antiqua', Georgia, "
         "'Songti SC', 'Noto Serif CJK SC', serif")
MONO = "ui-monospace, 'SF Mono', SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"

BLINK = ("<style>@keyframes b{0%,55%{opacity:1}56%,100%{opacity:0}}"
         ".c{animation:b 1.1s steps(1) infinite}"
         "@media (prefers-reduced-motion:reduce){.c{animation:none}}</style>")

IDENTITY = "好奇了十二年 · 收集有趣的项目"
BELIEF_LEAD = "相信 "
BELIEF = "AI 会让一切更好"
MOTTO = "Stay hungry, Stay foolish."

YEARLY = {}   # year -> Counter(family -> stars)
TOTALS = []   # stars per year
SUMS = Counter()   # family -> stars


# ---------- data -----------------------------------------------------------------

def family_of(lang):
    if lang == "Java":
        return "java"
    if lang in ("Python", "Jupyter Notebook"):
        return "python"
    if lang in ("JavaScript", "TypeScript", "Vue", "HTML", "CSS", "SCSS", "MDX"):
        return "web"
    if lang == "Rust":
        return "rust"
    if lang == "Go":
        return "go"
    if lang in ("C", "C++", "Objective-C", "Cuda"):
        return "clang"
    return "other"


def load_stars(path=None):
    """path: a file holding [{t: starred_at, l: language}], or None to ask GitHub."""
    if path:
        return json.loads(Path(path).read_text())
    raw = subprocess.run(
        ["gh", "api", "--paginate", "-H", "Accept: application/vnd.github.star+json",
         "users/runME/starred?per_page=100"], capture_output=True, text=True, check=True).stdout
    return [{"t": s["starred_at"], "l": (s["repo"].get("language") or "-")}
            for page in json.loads("[" + raw.replace("]\n[", "],[") + "]") for s in page]


def load(path=None):
    for r in load_stars(path):
        y, f = int(r["t"][:4]), family_of(r["l"])
        if y in YEARS:
            YEARLY.setdefault(y, Counter())[f] += 1
        SUMS[f] += 1
    TOTALS[:] = [sum(YEARLY.get(y, Counter()).values()) for y in YEARS]


def shares():
    total = sum(TOTALS)
    return {k: round(100 * SUMS[k] / total) for k in ORDER}


# ---------- primitives -----------------------------------------------------------

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, size, fill, anchor="start", weight=None, family=None, ls=None, extra=""):
    attrs = [f'x="{x}"', f'y="{y}"', f'font-size="{size}"', f'fill="{fill}"', f'text-anchor="{anchor}"']
    if weight:
        attrs.append(f'font-weight="{weight}"')
    if family:
        attrs.append(f'font-family="{family}"')
    if ls:
        attrs.append(f'letter-spacing="{ls}"')
    if extra:
        attrs.append(extra)
    return f'<text {" ".join(attrs)}>{esc(s)}</text>'


def est(s, size):
    """Rough text width, so legend items keep their distance on any system font."""
    w = 0.0
    for ch in s:
        if ord(ch) > 0x2E80:
            w += 1.0
        elif ch in "iljtI.,:;'|!":
            w += 0.30
        elif ch in "mwMW@":
            w += 0.86
        elif ch.isdigit():
            w += 0.58
        elif ch.isupper():
            w += 0.67
        elif ch == " ":
            w += 0.27
        else:
            w += 0.55
    return w * size


def svg(w, h, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{esc(title)}"><title>{esc(title)}</title>{body}</svg>\n')


def legend_item(x, y, key, pct, size, t):
    return (f'<circle cx="{x + 4.5}" cy="{y - size * 0.33:.1f}" r="4.5" fill="{t["fam"][key]}"/>'
            + text(x + 15, y, f"{LABEL[key]} {pct}%", size, t["muted"]))


def smooth(pts):
    """Monotone cubic (Fritsch-Carlson) through every point: no overshoot past a peak."""
    n = len(pts)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [d[0]] + [(d[i - 1] + d[i]) / 2 if d[i - 1] * d[i] > 0 else 0.0 for i in range(1, n - 1)] + [d[-1]]
    for i in range(n - 1):
        if d[i] == 0:
            m[i] = m[i + 1] = 0.0
            continue
        a, b = m[i] / d[i], m[i + 1] / d[i]
        s = a * a + b * b
        if s > 9:
            t = 3 / s ** 0.5
            m[i], m[i + 1] = t * a * d[i], t * b * d[i]
    out = [f"M{xs[0]:.1f},{ys[0]:.1f}"]
    for i in range(n - 1):
        dx = xs[i + 1] - xs[i]
        out.append(f"C{xs[i] + dx / 3:.1f},{ys[i] + m[i] * dx / 3:.1f} "
                   f"{xs[i + 1] - dx / 3:.1f},{ys[i + 1] - m[i + 1] * dx / 3:.1f} "
                   f"{xs[i + 1]:.1f},{ys[i + 1]:.1f}")
    return "".join(out)


def sparkline(x0, x1, ybase, height, t, dot_fill, label_size):
    """Decorative stars-per-year line: the chronicle below has the exact bars."""
    top = max(TOTALS)
    step = (x1 - x0) / (len(YEARS) - 1)
    # keep the smallest years just above the dashed baseline instead of on it
    pts = [(x0 + i * step, ybase - 3 - v / top * (height - 3)) for i, v in enumerate(TOTALS)]
    line = smooth(pts)
    out = [
        f'<line x1="{x0}" y1="{ybase + 0.5}" x2="{x1}" y2="{ybase + 0.5}" stroke="{t["grid"]}" '
        f'stroke-dasharray="2 6" stroke-linecap="round"/>',
        f'<path d="{line} L{x1:.1f},{ybase} L{x0:.1f},{ybase} Z" fill="{t["accent"]}" opacity="0.13"/>',
        f'<path d="{line}" fill="none" stroke="{t["accent"]}" stroke-width="2" '
        f'stroke-linejoin="round" stroke-linecap="round"/>',
    ]
    for i, (px, py) in enumerate(pts):
        peak = TOTALS[i] == top
        sw = ' stroke="none"' if peak else f' stroke="{t["accent"]}" stroke-width="1.4"'
        out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{4 if peak else 2.4}" '
                   f'fill="{t["accent"] if peak else dot_fill}"{sw}/>')
    k = TOTALS.index(top)
    out.append(text(pts[k][0], pts[k][1] - 11, str(top), label_size, t["accent"], "middle", 700))
    return "".join(out)


def segments(values, scale):
    """Per-family lengths in ORDER; every present family stays at least faintly visible."""
    return [(k, max(values.get(k, 0) * scale, 1.5)) for k in ORDER if values.get(k, 0)]


# ---------- hero ------------------------------------------------------------------

def hero(t, size):
    title = f"runME · {MOTTO} · {IDENTITY} · {BELIEF_LEAD}{BELIEF}"
    out = [BLINK]

    def card(w, h):
        return f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14" fill="{t["bg"]}" stroke="{t["border"]}"/>'

    def wordmark(pad, y, font, tl, cursor_w, gap):
        return (f'<text x="{pad}" y="{y}" font-size="{font}" font-weight="700" textLength="{tl}" '
                f'lengthAdjust="spacingAndGlyphs"><tspan fill="{t["fg"]}">run</tspan>'
                f'<tspan fill="{t["accent"]}">ME</tspan></text>'
                f'<rect class="c" x="{pad + tl + gap}" y="{y - round(font * 0.74)}" width="{cursor_w}" '
                f'height="{round(font * 0.81)}" rx="2" fill="{t["accent"]}"/>')

    def identity(pad, y, font, one_line):
        highlight = (f'<tspan fill="{t["accent"]}" font-weight="600">{esc(BELIEF)}</tspan>')
        if one_line:
            return (f'<text x="{pad}" y="{y}" font-size="{font}" fill="{t["muted"]}">{esc(IDENTITY)} · '
                    f'{esc(BELIEF_LEAD)}{highlight}</text>')
        return (text(pad, y, IDENTITY, font, t["muted"])
                + f'<text x="{pad}" y="{y + 22}" font-size="{font}" fill="{t["muted"]}">{esc(BELIEF_LEAD)}'
                  f'{highlight}</text>')

    def years(x0, x1, y, font):
        return (text(x0, y, "2014", font, t["muted"], family=MONO)
                + text(x1, y, "2026", font, t["muted"], "end", family=MONO))

    if size == "wide":
        w, h, pad = 880, 222, 44
        out += [card(w, h),
                text(pad, 50, "ON GITHUB SINCE 2014", 13, t["muted"], weight=600, ls=2.2),
                wordmark(pad, 112, 62, 196, 7, 10),
                text(pad, 154, MOTTO, 26, t["fg"], family=SERIF, extra='font-style="italic"'),
                identity(pad, 186, 15, one_line=True),
                text(w - pad, 50, "STARS / YEAR", 12, t["muted"], "end", weight=600, ls=1.8),
                sparkline(536, w - pad, 174, 90, t, t["bg"], 12.5),
                years(536, w - pad, 194, 12)]
    elif size == "medium":
        w, h, pad, sx = 620, 236, 36, 380
        out += [card(w, h),
                text(pad, 52, "ON GITHUB SINCE 2014", 12.5, t["muted"], weight=600, ls=2),
                wordmark(pad, 108, 54, 171, 6, 8),
                text(pad, 144, MOTTO, 23, t["fg"], family=SERIF, extra='font-style="italic"'),
                identity(pad, 174, 14, one_line=False),
                text(w - pad, 52, "STARS / YEAR", 12, t["muted"], "end", weight=600, ls=1.8),
                sparkline(sx, w - pad, 192, 108, t, t["bg"], 12),
                years(sx, w - pad, 214, 11.5)]
    else:
        w, h, pad = 380, 316, 28
        out += [card(w, h),
                text(pad, 50, "ON GITHUB SINCE 2014", 12, t["muted"], weight=600, ls=2),
                wordmark(pad, 106, 54, 171, 6, 8),
                text(pad, 144, MOTTO, 22, t["fg"], family=SERIF, extra='font-style="italic"'),
                identity(pad, 176, 14, one_line=False),
                sparkline(pad, w - pad, 276, 46, t, t["bg"], 12),
                years(pad, w - pad, 296, 11.5)]
    return svg(w, h, title, "".join(out))


# ---------- chronicle ------------------------------------------------------------

def chronicle_columns(t, w, h, pad, x0, x1, ytop, ybase, bw, small, big, bracket_dy):
    """Vertical stacked bars (wide and medium sizes)."""
    total = sum(TOTALS)
    pct = shares()
    out = [text(pad, 30, "STARS PER YEAR · BY LANGUAGE", small, t["muted"], weight=600, ls=1.6),
           text(w - pad, 30, f"{total} STARS · 2014-2026", small, t["muted"], "end", family=MONO)]
    x = pad
    for k in ORDER:
        out.append(legend_item(x, 58, k, pct[k], small, t))
        x += 15 + est(f"{LABEL[k]} {pct[k]}%", small) + 10
    scale = (ybase - ytop) / max(TOTALS)
    step = (x1 - x0) / len(YEARS)
    for g in (0, 100, 200, 300):
        y = ybase - g * scale
        out.append(text(x0 - 10, y + 4, str(g), small - 0.5, t["muted"], "end", family=MONO))
        dash = '' if g == 0 else ' stroke-dasharray="1 5" stroke-linecap="round"'
        out.append(f'<line x1="{x0}" y1="{y + 0.5:.1f}" x2="{x1}" y2="{y + 0.5:.1f}" stroke="{t["grid"]}"{dash}/>')
    out.append(f'<clipPath id="plot"><rect x="0" y="0" width="{w}" height="{ybase + 0.5}"/></clipPath>')
    out.append('<g clip-path="url(#plot)">')
    for i, (yr, v) in enumerate(zip(YEARS, TOTALS)):
        cx = x0 + i * step + step / 2
        bx = cx - bw / 2
        segs = segments(YEARLY.get(yr, {}), scale)
        hgt = sum(s for _, s in segs)
        y = ybase - hgt
        out.append(f'<clipPath id="c{i}"><rect x="{bx:.1f}" y="{y:.1f}" width="{bw}" height="{hgt + 12:.1f}" rx="7"/></clipPath>')
        out.append(f'<g clip-path="url(#c{i})">')
        sy = ybase
        for k, s in segs:
            gap = 0.8 if s > 4 else 0
            sy -= s
            out.append(f'<rect x="{bx:.1f}" y="{sy + gap / 2:.1f}" width="{bw}" height="{max(s - gap, 1):.1f}" fill="{t["fam"][k]}"/>')
        out.append('</g>')
        strong = v >= 50
        out.append(text(cx, y - 8, str(v), big, t["fg"] if strong else t["muted"], "middle", 700 if strong else None))
        now = yr == YEARS[-1]
        out.append(text(cx, ybase + 22, str(yr), small, t["accent"] if now else t["muted"], "middle", 600 if now else None))
    out.append('</g>')
    # the hungry years: 2017-2019 hold most of the stars
    a, b = x0 + 3 * step + bw / 6, x0 + 6 * step - bw / 6
    share = round(100 * sum(TOTALS[3:6]) / total)
    by = ybase + bracket_dy
    out.append(f'<path d="M{a:.1f},{by} v6 H{b:.1f} v-6" fill="none" stroke="{t["accent"]}" stroke-width="1.5" stroke-linecap="round"/>')
    out.append(f'<text x="{(a + b) / 2:.1f}" y="{by + 24}" font-size="{small}" text-anchor="middle" fill="{t["fg"]}" font-weight="600">'
               f'{share}%<tspan fill="{t["muted"]}" font-weight="400"> 的 Star 收在这三年</tspan></text>')
    return out


def chronicle(t, size):
    total = sum(TOTALS)
    title = f"{total} 颗 Star 按年份与语言的分布，2014–2026"
    if size == "wide":
        return svg(880, 372, title, "".join(chronicle_columns(t, 880, 372, 24, 52, 856, 104, 300, 36, 13, 12.5, 36)))
    if size == "medium":
        return svg(620, 330, title, "".join(chronicle_columns(t, 620, 330, 16, 44, 604, 92, 258, 28, 12, 11.5, 32)))

    # narrow: one horizontal bar per year, labels in HTML-sized type that survives scaling
    pct = shares()
    out = [text(16, 30, "STARS PER YEAR · BY LANGUAGE", 12, t["muted"], weight=600, ls=1.6)]
    for i, k in enumerate(ORDER):
        out.append(legend_item(16 + (i % 4) * 88, 58 + (i // 4) * 22, k, pct[k], 12, t))
    x0, bar_h, row_h, top = 66, 14, 22, 108
    scale = 270 / max(TOTALS)
    for i, (yr, v) in enumerate(zip(YEARS, TOTALS)):
        y = top + i * row_h + 4
        base = y + bar_h - 3.5
        label_fill = t["accent"] if yr == YEARS[-1] else t["muted"]
        out.append(text(x0 - 10, base, str(yr), 12, label_fill, "end", family=MONO,
                        weight=600 if yr == YEARS[-1] else None))
        segs = segments(YEARLY.get(yr, {}), scale)
        length = sum(s for _, s in segs)
        out.append(f'<clipPath id="n{i}"><rect x="{x0}" y="{y}" width="{length:.1f}" height="{bar_h}" rx="7"/></clipPath>')
        out.append(f'<g clip-path="url(#n{i})">')
        x = x0
        for k, s in segs:
            gap = 0.8 if s > 4 else 0
            out.append(f'<rect x="{x + gap / 2:.1f}" y="{y}" width="{max(s - gap, 1):.1f}" height="{bar_h}" fill="{t["fam"][k]}"/>')
            x += s
        out.append('</g>')
        strong = v >= 50
        out.append(text(x0 + length + 8, base, str(v), 12, t["fg"] if strong else t["muted"], weight=700 if strong else None))
    return svg(380, 398, title, "".join(out))


def main():
    load(sys.argv[1] if len(sys.argv) > 1 else None)
    out_dir = Path(__file__).resolve().parent
    for name, fn in (("hero", hero), ("chronicle", chronicle)):
        for size in ("wide", "medium", "narrow"):
            for theme in ("light", "dark"):
                (out_dir / f"{name}-{size}-{theme}.svg").write_text(fn(THEMES[theme], size))
    print("yearly totals:", dict(zip(YEARS, TOTALS)))
    print("families:", dict(SUMS), "total", sum(TOTALS), "shares", shares())


if __name__ == "__main__":
    main()
