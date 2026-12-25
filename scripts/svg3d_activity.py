"""
"Where my commits went" cards: one summary card plus one clickable row per repo.

Each row is its own SVG because links inside an <img> do not work on GitHub;
the README wraps every row in a link instead.
"""
from datetime import date

from svg3d import FONT, MONO, esc, shade, fmt, plural

PRIVATE = "#64748b"
OTHER = "#94a3b9"
FALLBACK = ["#d9a520", "#f472b6", "#2dd4bf", "#38bdf8", "#a78bfa", "#fb923c", "#4ade80"]
MONTHS = "JFMAMJJASOND"
GAP = 6  # transparent space above each row


def pick_colors(repos, accents):
    """Project accent where there is one, otherwise the next unused colour."""
    used = {accents[r["name"]] for r in repos if r["name"] in accents}
    spare = [c for c in FALLBACK if c not in used] or FALLBACK
    out, i = [], 0
    for r in repos:
        if r["name"] in accents:
            out.append(accents[r["name"]])
        else:
            out.append(spare[i % len(spare)])
            i += 1
    return out


def day(iso):
    try:
        d = date.fromisoformat(iso[:10])
        return f"{d.day} {d.strftime('%b')}"
    except Exception:
        return None


def box(x, y, w, h, d, front, top, side):
    """Extruded bar: front face, top face and right-hand side."""
    return (
        f'<polygon points="{x:.1f},{y:.1f} {x + d:.1f},{y - d:.1f} {x + w + d:.1f},{y - d:.1f} {x + w:.1f},{y:.1f}" fill="{top}"/>'
        f'<polygon points="{x + w:.1f},{y:.1f} {x + w + d:.1f},{y - d:.1f} {x + w + d:.1f},{y + h - d:.1f} {x + w:.1f},{y + h:.1f}" fill="{side}"/>'
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{front}"/>'
    )


def solid(x, y, w, h, d, c):
    return box(x, y, w, h, d, c, shade(c, 1.2), shade(c, .6))


def cube(x, y, c, s=1.0):
    p = lambda *q: " ".join(f"{x + a * s:.1f},{y + b * s:.1f}" for a, b in q)
    return (f'<polygon points="{p((0, -13), (13, -6.5), (0, 0), (-13, -6.5))}" fill="{shade(c, 1.2)}"/>'
            f'<polygon points="{p((-13, -6.5), (0, 0), (0, 15), (-13, 8.5))}" fill="{shade(c, .8)}"/>'
            f'<polygon points="{p((13, -6.5), (0, 0), (0, 15), (13, 8.5))}" fill="{shade(c, .55)}"/>')


BASE_CSS = """
    @keyframes in{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
    @keyframes fx{from{transform:scaleX(0)}to{transform:scaleX(1)}}
    @keyframes gy{from{transform:scaleY(0)}to{transform:scaleY(1)}}
    .fx{transform-box:fill-box;transform-origin:0 50%;animation:fx 1.2s cubic-bezier(.2,.9,.25,1) both}
    .gy{transform-box:fill-box;transform-origin:50% 100%;animation:gy .9s cubic-bezier(.2,.9,.25,1) both}
    @media (prefers-reduced-motion:reduce){.fx,.gy{animation:none}}
"""


def render_summary(year, total, prs, public_count, segments, updated, layout="desktop"):
    """segments: [(commits, colour)] in the same order as the rows below."""
    mobile = layout == "mobile"
    W, H = (480, 224) if mobile else (900, 158)
    pad = 24 if mobile else 32
    by, bh, d = (134, 22, 8) if mobile else (92, 20, 8)
    bw = W - 2 * pad - d
    shown = sum(n for n, _ in segments) or 1

    bar, x = [], float(pad)
    for n, c in segments:
        w = bw * n / shown
        bar.append(solid(x, by, w, bh, d, c))
        x += w
    # Draw right to left so each side face is covered by its neighbour's front.
    bar = "".join(reversed(bar)) if total else box(pad, by, bw, bh, d, "#132638", "#10202f", "#0b1626")

    facts = " · ".join(t for t in (
        plural(prs, "pull request") if prs else "",
        plural(public_count, "public repo") if public_count else "",
    ) if t) or "The first commit of the year will show up here"
    head = f"{fmt(total)} commit{'' if total == 1 else 's'} in {year}"
    if mobile:
        text = (f'<text x="{pad}" y="38" class="cap">WHERE MY COMMITS WENT</text>'
                f'<text x="{pad}" y="78" class="big">{head}</text>'
                f'<text x="{pad}" y="104" class="s">{facts}</text>')
        live = (pad + 4, H - 27)
    else:
        text = (f'<text x="{pad}" y="34" class="cap">WHERE MY COMMITS WENT</text>'
                f'<text x="{pad}" y="66" class="big">{head}</text>'
                f'<text x="{W - pad}" y="66" text-anchor="end" class="s">{facts}</text>')
        live = (pad + 4, H - 20)
    size = (16, 34, 17, 16) if mobile else (12, 28, 14, 12)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#060c18"/><stop offset="1" stop-color="#0a1d29"/></linearGradient>
    <clipPath id="clip"><rect width="{W}" height="{H}" rx="18"/></clipPath>
  </defs>
  <style>{BASE_CSS}
    .cap{{font-size:{size[0]}px;font-weight:700;fill:#5eead4;letter-spacing:1.4px}}
    .big{{font-size:{size[1]}px;font-weight:800;fill:#e2e8f0}}
    .s{{font-size:{size[2]}px;fill:#94a3b8}}
    .u{{font-size:{size[3]}px;fill:#7b8ea3;font-family:{MONO}}}
  </style>
  <g clip-path="url(#clip)">
    <rect width="{W}" height="{H}" fill="url(#bg)"/>
    {text}
    <g class="fx">{bar}</g>
    <circle cx="{live[0]}" cy="{live[1]}" r="{4 if mobile else 3}" fill="#22c55e"/>
    <text x="{live[0] + 11}" y="{live[1] + (6 if mobile else 4)}" class="u">auto-updated {esc(updated)}</text>
  </g>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="17" fill="none" stroke="#1e3a4a" stroke-width="2"/>
</svg>
'''


def render_row(row, color, peak, total, now_month, layout="desktop"):
    """
    row: {"title", "sub", "commits", "months": [12 ints] or None, "link": bool}
    peak: busiest single month across all rows, so the columns are comparable.
    """
    mobile = layout == "mobile"
    W, H = (480, 154) if mobile else (900, 84)
    share = 100 * row["commits"] / (total or 1)
    share_txt = "under 1%" if share < 1 else f"{share:.0f}%"

    title = row["title"]
    limit = 38
    tsize = (21 if len(title) <= 26 else 17) if mobile else 18
    if len(title) > limit:
        title = title[:limit - 1] + "…"

    chart = ""
    months = row.get("months")
    if months:
        x0, base, step, cw, maxh, d = (24, 122, 24, 14, 34, 4) if mobile else (446, 56, 22, 12, 34, 4)
        cols = []
        for i, n in enumerate(months):
            x = x0 + i * step
            if n:
                h = 4 + (maxh - 4) * n / (peak or 1)
                cols.append(f'<g class="gy" style="animation-delay:{.15 + i * .04:.2f}s">{solid(x, base - h, cw, h, d, color)}</g>')
            elif i < now_month:
                cols.append(box(x, base - 2, cw, 2, d, "#1a2a40", "#131e2e", "#0d1520"))
            cols.append(f'<text x="{x + cw / 2 + 1:.1f}" y="{base + (20 if mobile else 16)}" text-anchor="middle" class="m">{MONTHS[i]}</text>')
        chart = "".join(cols)

    if mobile:
        text = (f'{cube(42, 38, color, 1.1)}'
                f'<text x="70" y="38" class="t">{esc(title)}</text>'
                f'<text x="70" y="62" class="s">{esc(row["sub"])}</text>'
                f'<text x="{W - 24}" y="112" text-anchor="end" class="n">{fmt(row["commits"])}</text>'
                f'<text x="{W - 24}" y="136" text-anchor="end" class="s">{share_txt} of commits</text>')
        if row.get("link"):
            text += f'<path d="M{W - 34} 26l7 7l-7 7" class="go"/>'
        if not months:
            text += f'<text x="24" y="122" class="s">Names stay private</text>'
    else:
        text = (f'{cube(44, 41, color)}'
                f'<text x="74" y="38" class="t">{esc(title)}</text>'
                f'<text x="74" y="59" class="s">{esc(row["sub"])}</text>'
                f'<text x="{W - 66}" y="42" text-anchor="end" class="n">{fmt(row["commits"])}</text>'
                f'<text x="{W - 66}" y="61" text-anchor="end" class="s">{share_txt} of commits</text>')
        if row.get("link"):
            text += f'<path d="M{W - 40} 35l7 7l-7 7" class="go"/>'
    size = (tsize, 16, 34, 16) if mobile else (tsize, 13, 26, 12)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -{GAP} {W} {H + GAP}" width="{W}" height="{H + GAP}" font-family="{FONT}">
  <defs><linearGradient id="card" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#15283f"/><stop offset="1" stop-color="#0a1320"/></linearGradient></defs>
  <style>{BASE_CSS}
    .t{{font-size:{size[0]}px;font-weight:700;fill:#e2e8f0}}
    .s{{font-size:{size[1]}px;fill:#94a3b8}}
    .n{{font-size:{size[2]}px;font-weight:800;fill:#e2e8f0}}
    .m{{font-size:{size[3]}px;fill:#7b8ea3}}
    .go{{fill:none;stroke:#7b8ea3;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}}
  </style>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="13" fill="url(#card)" stroke="#1f4a55" stroke-width="1.5"/>
  {chart}
  {text}
</svg>
'''
