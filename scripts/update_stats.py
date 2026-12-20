#!/usr/bin/env python3
"""
Refreshes assets/stats-strip.svg with live numbers from GitHub and LeetCode.

- Live:   LeetCode problems solved, merged pull requests
- Manual: edit data/profile.json (modules, hackathons, CGPA, certs)
- If an API call fails, the last good value from data/cache.json is kept,
  so the card never breaks.
"""
import json
import os
import pathlib
import sys
import urllib.request
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROFILE = ROOT / "data" / "profile.json"
CACHE = ROOT / "data" / "cache.json"
OUT = ROOT / "assets" / "stats-strip.svg"


def http_json(url, data=None, headers=None, timeout=20):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def github_stats(user):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "profile-stats-bot",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    base = "https://api.github.com"

    profile = http_json(f"{base}/users/{user}", headers=headers)
    prs = http_json(
        f"{base}/search/issues?q=author:{user}+type:pr+is:merged&per_page=1",
        headers=headers,
    )
    repos = http_json(
        f"{base}/users/{user}/repos?per_page=100&type=owner", headers=headers
    )
    return {
        "merged_prs": prs["total_count"],
        "public_repos": profile["public_repos"],
        "followers": profile["followers"],
        "stars": sum(r.get("stargazers_count", 0) for r in repos),
    }


def github_graphql(token, year):
    """Matches the profile graph: includes private work when PROFILE_TOKEN is set."""
    query = (
        "query($from:DateTime!,$to:DateTime!){viewer{"
        "pullRequests(states:MERGED){totalCount}"
        "contributionsCollection(from:$from,to:$to)"
        "{contributionCalendar{totalContributions}}}}"
    )
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    body = json.dumps(
        {"query": query, "variables": {"from": f"{year}-01-01T00:00:00Z", "to": now}}
    ).encode()
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "User-Agent": "profile-stats-bot",
    }
    res = http_json("https://api.github.com/graphql", data=body, headers=headers)
    v = res["data"]["viewer"]
    return {
        "merged_prs": v["pullRequests"]["totalCount"],
        "contributions": v["contributionsCollection"]["contributionCalendar"][
            "totalContributions"
        ],
    }


def leetcode_stats(user):
    query = (
        "query u($u:String!){matchedUser(username:$u)"
        "{submitStatsGlobal{acSubmissionNum{difficulty count}}}}"
    )
    body = json.dumps({"query": query, "variables": {"u": user}}).encode()
    headers = {
        "Content-Type": "application/json",
        "Referer": "https://leetcode.com",
        "User-Agent": "Mozilla/5.0 (profile-stats-bot)",
    }
    res = http_json("https://leetcode.com/graphql", data=body, headers=headers)
    nums = res["data"]["matchedUser"]["submitStatsGlobal"]["acSubmissionNum"]
    solved = {n["difficulty"]: n["count"] for n in nums}
    return {"leetcode": solved["All"]}


def load_json(path, default):
    try:
        return json.loads(path.read_text())
    except Exception:
        return default


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render(tiles, updated):
    parts = []
    for i, (value, l1, l2) in enumerate(tiles):
        x = i * 153
        cx = x + 67.5
        parts.append(f'''  <g class="t" style="animation-delay:{i * 0.1:.1f}s">
    <rect x="{x}" y="8" width="135" height="126" rx="16" fill="url(#card)" stroke="#1e3a4a"/>
    <rect x="{x + 17}" y="8" width="100" height="4" rx="2" fill="url(#bar)"/>
    <text x="{cx}" y="72" text-anchor="middle" class="n" filter="url(#glow)">{esc(value)}</text>
    <text x="{cx}" y="98" text-anchor="middle" class="l">{esc(l1)}</text>
    <text x="{cx}" y="115" text-anchor="middle" class="l">{esc(l2)}</text>
  </g>''')
    tiles_svg = "\n".join(parts)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 160" width="900" height="160" font-family="'Segoe UI', Helvetica, Arial, sans-serif">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5eead4"/><stop offset="1" stop-color="#00c2a8"/></linearGradient>
    <linearGradient id="card" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#13223a"/><stop offset="1" stop-color="#0b1220"/></linearGradient>
    <linearGradient id="bar" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#0f766e"/><stop offset="1" stop-color="#2dd4bf"/></linearGradient>
    <filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  </defs>
  <style>
    .n{{font-size:38px;font-weight:800;fill:url(#g)}}
    .l{{font-size:12px;fill:#94a3b8;letter-spacing:.3px}}
    .t{{animation:rise .8s ease-out both}}
    @keyframes rise{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:none}}}}
    .live{{animation:pu 2s ease-in-out infinite}}
    @keyframes pu{{0%,100%{{opacity:.35}}50%{{opacity:1}}}}
  </style>
{tiles_svg}
  <circle class="live" cx="352" cy="151" r="3" fill="#22c55e"/>
  <text x="362" y="155" font-size="11" fill="#64748b">live stats · updated {esc(updated)}</text>
</svg>
'''


def main():
    profile = load_json(PROFILE, {})
    cache = load_json(CACHE, {})
    manual = profile.get("manual", {})
    fresh = {}

    year = datetime.now(timezone.utc).year
    pat = os.environ.get("PROFILE_TOKEN")
    if pat:
        gh_fn, gh_arg = (lambda _u: github_graphql(pat, year)), None
    else:
        gh_fn, gh_arg = github_stats, profile.get("github_user", "architjoke")

    for name, fn, arg in (
        ("GitHub", gh_fn, gh_arg),
        ("LeetCode", leetcode_stats, profile.get("leetcode_user", "")),
    ):
        try:
            fresh.update(fn(arg))
            print(f"{name}: ok")
        except Exception as exc:  # keep last good values on any failure
            print(f"{name}: failed ({exc}); using cached values", file=sys.stderr)

    values = dict(cache.get("values", {}))
    values.update(fresh)

    updated = cache.get("updated") or datetime.now(timezone.utc).strftime("%d %b %Y")
    if values != cache.get("values"):
        updated = datetime.now(timezone.utc).strftime("%d %b %Y")
    CACHE.write_text(json.dumps({"values": values, "updated": updated}, indent=2) + "\n")

    tiles = [
        (manual.get("modules", "15+"), "backend modules", "in one platform"),
        (values.get("leetcode", "250+"), "LeetCode problems", "solved"),
        (values.get("contributions", "—"), f"contributions in {year}", "incl. private work"),
        (manual.get("hackathons", "5+"), "national hackathons", "& challenges"),
        (manual.get("cgpa", "8.8"), "CGPA", "B.Tech CSE '27"),
        (manual.get("certs", "20+"), "AI certifications", "Infosys Springboard"),
    ]
    OUT.write_text(render(tiles, updated))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
