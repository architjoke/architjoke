"""
More 3D graphics: LeetCode card, clickable project cards, and the light theme.
"""
import re
from datetime import datetime

from svg3d import FONT, MONO, esc, shade, fmt


# ---------------------------------------------------------------------------
# Light theme: every graphic is drawn dark, then recoloured with this map.
# ---------------------------------------------------------------------------

LIGHT_MAP = {
    # page / card backgrounds
    "#060c18": "#f8fafc", "#050a16": "#f8fafc", "#0b1220": "#f8fafc",
    "#0a1d29": "#eef7f6", "#0a1b2a": "#eef7f6", "#0d1f2d": "#eef7f6", "#062a2a": "#d7f3ee",
    "#13223a": "#ffffff", "#15283f": "#ffffff", "#14263d": "#ffffff",
    "#0b1626": "#f1f5f9", "#0a1320": "#f1f5f9", "#0a1422": "#f1f5f9",
    "#10202f": "#e6edf3", "#132638": "#e2e8f0", "#0f2a33": "#e3f5f1",
    # borders
    "#1e3a4a": "#cbd5e1", "#1f4152": "#d3dee6", "#1f4a55": "#c4d4dc",
    # extruded sides of tiles
    "#0b3a3a": "#9fd8cf", "#1b5b57": "#c8ede7",
    # empty-day towers (RAMP[0] and its two shaded faces)
    "#1a2a40": "#e2e8f0", "#131e2e": "#cbd5e1", "#0d1520": "#b4c0cd",
    # text
    "#ffffff": "#0f172a", "#f1f5f9": "#0f172a", "#e2e8f0": "#0f172a",
    "#cbd5e1": "#334155", "#94a3b8": "#475569", "#7b8ea3": "#52627a", "#4b6478": "#7b8a9a",
    "#ccfbf1": "#0f766e",
    # accents: darker teal reads better on white
    "#5eead4": "#0d9488", "#2dd4bf": "#14b8a6", "#7df9e6": "#0f766e",
    # dark teal hero card in hackathons.svg
    "#0b3b46": "#99f6e4", "#0c2229": "#a9cfc8",
}
_HEX = re.compile(r"#[0-9a-fA-F]{6}\b")


def to_light(svg):
    # hackathons.svg centre card: light teal instead of dark teal
    svg = re.sub(r'(<linearGradient id="(?:hero|last)"[^>]*>\s*<stop offset="0" stop-color=")#0f766e', r"\g<1>#d5f7f0", svg)
    return _HEX.sub(lambda m: LIGHT_MAP.get(m.group(0).lower(), m.group(0)), svg)


# ---------------------------------------------------------------------------
# LeetCode
# ---------------------------------------------------------------------------

DIFF = [("Easy", "#00b8a3"), ("Medium", "#ffc01e"), ("Hard", "#ef4743")]


def render_leetcode(solved, split, totals, ranking, user, updated):
    """split/totals: [easy, medium, hard]. totals may be zeros if unknown."""
    W, H = 900, 250
    cx, cy, rx, ry, thick = 170, 112, 112, 50, 12
    ring_total = sum(split) or 1
    bar_max = max(split) or 1

    # 3D ring: stacked ellipses for the thickness, track, then coloured arcs
    body = "".join(
        f'<ellipse cx="{cx}" cy="{cy + k}" rx="{rx}" ry="{ry}" fill="none" stroke="#0c2229" stroke-opacity="{.55 + k * .035:.2f}" stroke-width="14"/>'
        for k in range(thick, 0, -1)
    )
    arcs, start = [], 0.0
    for i, ((_, col), n) in enumerate(zip(DIFF, split)):
        frac = 100 * n / ring_total
        if frac <= 0:
            continue
        arcs.append(
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="{col}" stroke-width="14" '
            f'pathLength="100" stroke-dasharray="{frac:.2f} {100 - frac:.2f}" stroke-dashoffset="{-start:.2f}" '
            f'class="arc" style="animation-delay:{.3 + i * .35:.2f}s"/>'
        )
        start += frac

    rows = []
    for i, ((name, col), n, tot) in enumerate(zip(DIFF, split, totals)):
        y = 72 + i * 54
        x0, wmax, d = 360, 380, 7
        w = max(6, wmax * n / bar_max)
        rows.append(f'''<g class="row" style="animation-delay:{.2 + i * .15:.2f}s">
      <text x="{x0}" y="{y - 10}" class="dn" fill="{col}">{name}</text>
      <text x="{x0 + wmax + d}" y="{y - 10}" text-anchor="end" class="dv">{fmt(n)}<tspan class="dt"> / {fmt(tot) if tot else "?"}</tspan></text>
      <polygon points="{x0},{y} {x0 + d},{y - d} {x0 + wmax + d},{y - d} {x0 + wmax},{y}" fill="#10202f"/>
      <rect x="{x0}" y="{y}" width="{wmax}" height="14" fill="#132638"/>
      <polygon points="{x0 + wmax},{y} {x0 + wmax + d},{y - d} {x0 + wmax + d},{y + 14 - d} {x0 + wmax},{y + 14}" fill="#0b1626"/>
      <g class="fill" style="animation-delay:{.5 + i * .2:.2f}s">
        <polygon points="{x0},{y} {x0 + d},{y - d} {x0 + w + d},{y - d} {x0 + w},{y}" fill="{shade(col, 1.2)}"/>
        <rect x="{x0}" y="{y}" width="{w:.1f}" height="14" fill="{col}"/>
        <polygon points="{x0 + w:.1f},{y} {x0 + w + d:.1f},{y - d} {x0 + w + d:.1f},{y + 14 - d} {x0 + w:.1f},{y + 14}" fill="{shade(col, .6)}"/>
      </g>
    </g>''')

    side = []
    hardish = split[1] + split[2]
    if solved:
        side.append(f'<text x="830" y="96" text-anchor="middle" class="rv">{fmt(hardish)}</text>'
                    f'<text x="830" y="116" text-anchor="middle" class="rl">medium + hard</text>'
                    f'<text x="830" y="166" text-anchor="middle" class="rv">{round(100 * hardish / solved)}%</text>'
                    f'<text x="830" y="186" text-anchor="middle" class="rl">of my solves</text>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#060c18"/><stop offset="1" stop-color="#0a1d29"/></linearGradient>
    <radialGradient id="spot" cx="19%" cy="50%" r="40%"><stop offset="0" stop-color="#ffc01e" stop-opacity=".12"/><stop offset="1" stop-color="#ffc01e" stop-opacity="0"/></radialGradient>
    <linearGradient id="num" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#ffc01e"/></linearGradient>
    <clipPath id="clip"><rect width="{W}" height="{H}" rx="22"/></clipPath>
  </defs>
  <style>
    .arc{{animation:draw 1.4s cubic-bezier(.2,.9,.25,1) both}}
    @keyframes draw{{from{{stroke-dasharray:0 100}}}}
    .row{{animation:in .8s ease-out both}}
    @keyframes in{{from{{opacity:0;transform:translateX(-10px)}}to{{opacity:1;transform:none}}}}
    .fill{{transform-box:fill-box;transform-origin:0 50%;animation:fx 1.2s cubic-bezier(.2,.9,.25,1) both}}
    @keyframes fx{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
    .big{{font-size:44px;font-weight:800;fill:url(#num)}}
    .cap{{font-size:12px;font-weight:700;fill:#5eead4;letter-spacing:1.6px}}
    .s{{font-size:12px;fill:#7b8ea3}}
    .dn{{font-size:13px;font-weight:700}}
    .dv{{font-size:15px;font-weight:800;fill:#e2e8f0}}
    .dt{{font-size:12px;font-weight:400;fill:#7b8ea3}}
    .rv{{font-size:26px;font-weight:800;fill:#e2e8f0}}
    .rl{{font-size:11px;fill:#7b8ea3;letter-spacing:.4px}}
    .mono{{font-family:{MONO}}}
  </style>
  <g clip-path="url(#clip)">
    <rect width="{W}" height="{H}" fill="url(#bg)"/>
    <rect width="{W}" height="{H}" fill="url(#spot)"/>
    {body}
    <ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="#1a2a40" stroke-width="14"/>
    {"".join(arcs)}
    <text x="{cx}" y="{cy + 14}" text-anchor="middle" class="big">{fmt(solved)}</text>
    <text x="{cx}" y="{cy + ry + 46}" text-anchor="middle" class="cap">PROBLEMS SOLVED</text>
    <text x="360" y="34" class="cap">LEETCODE · @{esc(user)}</text>
    {"".join(rows)}
    <line x1="776" y1="40" x2="776" y2="210" stroke="#1f4152"/>
    {"".join(side)}
    <circle cx="364" cy="224" r="3" fill="#22c55e"><animate attributeName="opacity" values=".35;1;.35" dur="2s" repeatCount="indefinite"/></circle>
    <text x="374" y="228" class="s mono" font-size="10">auto-updated {esc(updated)}</text>
  </g>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="22" fill="none" stroke="#1e3a4a" stroke-width="2"/>
</svg>
'''


# ---------------------------------------------------------------------------
# Project cards (one SVG per project; the README wraps each in a link)
# ---------------------------------------------------------------------------

def wrap(text, width):
    lines, cur = [], ""
    for word in text.split():
        if len(cur) + len(word) + 1 > width and cur:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    if cur:
        lines.append(cur)
    return lines


def _month(iso):
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00")).strftime("%b %Y")
    except Exception:
        return None


def render_project_card(p, live=None):
    """p: dict from data/projects.json. live: {"commits": int, "pushed": iso} or None."""
    W, H = 440, 270
    acc = p.get("accent", "#2dd4bf")
    x, y, w, h, d = 14, 22, 400, 226, 12

    lines = wrap(p["tagline"], 54)[:3]
    tag = "".join(f'<text x="{x + 24}" y="{y + 92 + i * 18}" class="tg">{esc(t)}</text>' for i, t in enumerate(lines))

    stats = []
    for i, (val, lab) in enumerate(p.get("stats", [])[:3]):
        sx = x + 24 + i * 124
        stats.append(f'<text x="{sx}" y="{y + 164}" class="sv" fill="{acc}">{esc(val)}</text>'
                     f'<text x="{sx}" y="{y + 181}" class="sl">{esc(lab)}</text>')

    chips, cx = [], x + 24
    for s in p.get("stack", [])[:5]:
        cw = 14 + len(s) * 6.4
        if cx + cw > x + w - 20:
            break
        chips.append(f'<rect x="{cx:.1f}" y="{y + 196}" width="{cw:.1f}" height="20" rx="10" fill="#0f2a33" stroke="#1f4a55"/>'
                     f'<text x="{cx + cw / 2:.1f}" y="{y + 210}" text-anchor="middle" class="ch">{esc(s)}</text>')
        cx += cw + 6

    foot = []
    if live and live.get("commits"):
        foot.append(f'{live["commits"]} commits')
    if live and _month(live.get("pushed", "")):
        foot.append(f'updated {_month(live["pushed"])}')
    foot_txt = " · ".join(foot)

    top = f"{x},{y} {x + d},{y - d} {x + w + d},{y - d} {x + w},{y}"
    side = f"{x + w},{y} {x + w + d},{y - d} {x + w + d},{y + h - d} {x + w},{y + h}"
    # isometric cube badge (top-right)
    bx, by = x + w - 44, y + 40
    cube = (f'<polygon points="{bx},{by - 16} {bx + 16},{by - 8} {bx},{by} {bx - 16},{by - 8}" fill="{shade(acc, 1.25)}"/>'
            f'<polygon points="{bx - 16},{by - 8} {bx},{by} {bx},{by + 18} {bx - 16},{by + 10}" fill="{shade(acc, .8)}"/>'
            f'<polygon points="{bx + 16},{by - 8} {bx},{by} {bx},{by + 18} {bx + 16},{by + 10}" fill="{shade(acc, .55)}"/>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">
  <defs>
    <linearGradient id="card" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#15283f"/><stop offset="1" stop-color="#0a1320"/></linearGradient>
    <radialGradient id="glow" cx="0%" cy="0%" r="80%"><stop offset="0" stop-color="{acc}" stop-opacity=".22"/><stop offset="1" stop-color="{acc}" stop-opacity="0"/></radialGradient>
    <linearGradient id="bar" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{acc}"/><stop offset="1" stop-color="{acc}" stop-opacity="0"/></linearGradient>
    <clipPath id="c"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4"/></clipPath>
  </defs>
  <style>
    .f{{animation:fl 5s ease-in-out infinite}}
    @keyframes fl{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-4px)}}}}
    .cube{{animation:sp 6s ease-in-out infinite;transform-box:fill-box;transform-origin:center}}
    @keyframes sp{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-5px)}}}}
    .t{{font-size:20px;font-weight:800;fill:#e2e8f0}}
    .k{{font-size:11px;font-weight:700;letter-spacing:1.4px}}
    .tg{{font-size:13px;fill:#94a3b8}}
    .sv{{font-size:22px;font-weight:800}}
    .sl{{font-size:11px;fill:#7b8ea3}}
    .ch{{font-size:11px;fill:#cbd5e1;font-weight:600}}
    .ft{{font-size:11px;fill:#7b8ea3}}
    .go{{font-size:12px;font-weight:700}}
  </style>
  <ellipse cx="{x + w / 2 + 6}" cy="{H - 8}" rx="{w / 2 - 20}" ry="5" fill="{acc}" opacity=".12"/>
  <g class="f">
    <polygon points="{side}" fill="{shade(acc, .32)}"/>
    <polygon points="{top}" fill="{shade(acc, .5)}"/>
    <g clip-path="url(#c)">
      <rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#card)"/>
      <rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#glow)"/>
    </g>
    <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="none" stroke="#1f4a55"/>
    <rect x="{x}" y="{y}" width="160" height="3" fill="url(#bar)"/>
    <g class="cube">{cube}</g>
    <text x="{x + 24}" y="{y + 34}" class="k" fill="{acc}">{esc(p.get("kicker", "").upper())}</text>
    <text x="{x + 24}" y="{y + 62}" class="t">{esc(p["title"])}</text>
    {tag}
    {"".join(stats)}
    {"".join(chips)}
  </g>
  <text x="{x + 24}" y="{H - 2}" class="ft">{esc(foot_txt)}</text>
  <text x="{x + w - 6}" y="{H - 2}" text-anchor="end" class="go" fill="{acc}">View repo →</text>
</svg>
'''
