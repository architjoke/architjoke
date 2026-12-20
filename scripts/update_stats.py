#!/usr/bin/env python3
"""
Regenerates every live graphic in the profile README.

  assets/hero.svg          3D hero banner (static, rebuilt for consistency)
  assets/stats-strip.svg   3D stat tiles (LeetCode, contributions, manual values)
  assets/skyline.svg       3D contribution skyline, same numbers as the green graph
  assets/languages.svg     3D language bars from your repositories
  README.md                the block between <!--ACTIVITY:START--> and <!--ACTIVITY:END-->

Data sources
  PROFILE_TOKEN (classic PAT, read:user)  -> includes private contributions, like your graph
  GITHUB_TOKEN  (Actions default)          -> public contributions only
  LeetCode GraphQL                         -> problems solved
Anything that fails keeps its last good value from data/cache.json.
"""
import json
import os
import pathlib
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import svg3d  # noqa: E402
import svg3d_extra  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROFILE = ROOT / "data" / "profile.json"
PROJECTS = ROOT / "data" / "projects.json"
CACHE = ROOT / "data" / "cache.json"
ASSETS = ROOT / "assets"
README = ROOT / "README.md"


def http_json(url, data=None, headers=None, timeout=25):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def gql(token, query, variables):
    body = json.dumps({"query": query, "variables": variables}).encode()
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "User-Agent": "profile-stats-bot",
    }
    res = http_json("https://api.github.com/graphql", data=body, headers=headers)
    if res.get("errors"):
        raise RuntimeError(res["errors"][0].get("message"))
    return res["data"]


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


CAL_FIELDS = """
  totalCommitContributions totalPullRequestContributions
  totalPullRequestReviewContributions totalIssueContributions
  restrictedContributionsCount
  contributionCalendar { totalContributions
    weeks { contributionDays { date contributionCount weekday } } }
"""


def github_data(user, token, use_viewer):
    """One round of GraphQL calls. use_viewer=True sees private work (PAT)."""
    who = "viewer" if use_viewer else "user(login:$login)"
    var_decl = "" if use_viewer else "$login:String!,"
    now = datetime.now(timezone.utc)
    jan1 = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    base_vars = {} if use_viewer else {"login": user}

    q_main = f"""query({var_decl}$from:DateTime!,$to:DateTime!,$yfrom:DateTime!){{ u: {who} {{
      pullRequests(states:MERGED){{totalCount}}
      rolling: contributionsCollection(from:$from,to:$to) {{ contributionYears {CAL_FIELDS} }}
      year: contributionsCollection(from:$yfrom,to:$to) {{ {CAL_FIELDS}
        commitContributionsByRepository(maxRepositories:6) {{
          repository {{ nameWithOwner url isPrivate description primaryLanguage {{ name }} }}
          contributions {{ totalCount }} }} }}
      repositories(first:100, ownerAffiliations:OWNER, isFork:false, orderBy:{{field:PUSHED_AT,direction:DESC}}) {{
        nodes {{ name isPrivate languages(first:10, orderBy:{{field:SIZE,direction:DESC}}) {{
          edges {{ size node {{ name color }} }} }} }} }}
    }} }}"""
    d = gql(token, q_main, {**base_vars, "from": iso(now - timedelta(days=364)), "to": iso(now), "yfrom": iso(jan1)})["u"]

    # All-time total: one small query per contribution year.
    all_time = 0
    for y in d["rolling"]["contributionYears"]:
        q = f"""query({var_decl}$f:DateTime!,$t:DateTime!){{ u: {who} {{
          contributionsCollection(from:$f,to:$t){{contributionCalendar{{totalContributions}}}} }} }}"""
        end = min(now, datetime(y, 12, 31, 23, 59, 59, tzinfo=timezone.utc))
        r = gql(token, q, {**base_vars, "f": f"{y}-01-01T00:00:00Z", "t": iso(end)})
        all_time += r["u"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]

    weeks = [
        [(dd["date"], dd["contributionCount"], dd["weekday"]) for dd in w["contributionDays"]]
        for w in d["rolling"]["contributionCalendar"]["weeks"]
    ]
    yr = d["year"]

    lang_bytes, lang_color = {}, {}
    for repo in d["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            n = e["node"]["name"]
            lang_bytes[n] = lang_bytes.get(n, 0) + e["size"]
            lang_color[n] = e["node"]["color"]
    skip = {"Jupyter Notebook", "HTML", "CSS", "Procfile", "Dockerfile", "Shell", "Batchfile",
            "Makefile", "Mako", "Jinja", "PowerShell", "SCSS"}
    total = sum(v for k, v in lang_bytes.items() if k not in skip) or 1
    ranked = sorted(
        ([k, round(100 * v / total, 1), lang_color.get(k)] for k, v in lang_bytes.items() if k not in skip),
        key=lambda t: -t[1],
    )
    langs = [t for t in ranked if t[1] >= 1][:6]
    other = round(100 - sum(t[1] for t in langs), 1)
    if other >= 0.5:
        langs.append(["Other", other, "#64748b"])

    repos = [
        {
            "name": r["repository"]["nameWithOwner"],
            "url": r["repository"]["url"],
            "private": r["repository"]["isPrivate"],
            "lang": (r["repository"]["primaryLanguage"] or {}).get("name"),
            "commits": r["contributions"]["totalCount"],
        }
        for r in yr["commitContributionsByRepository"]
    ]

    return {
        "merged_prs": d["pullRequests"]["totalCount"],
        "contributions": yr["contributionCalendar"]["totalContributions"],
        "all_time": all_time,
        "breakdown": {
            "commits": yr["totalCommitContributions"],
            "prs": yr["totalPullRequestContributions"],
            "reviews": yr["totalPullRequestReviewContributions"],
            "issues": yr["totalIssueContributions"],
            "private": yr["restrictedContributionsCount"],
        },
        "weeks": weeks,
        "languages": langs,
        "repos": repos,
    }


def leetcode_stats(user):
    query = (
        "query u($u:String!){allQuestionsCount{difficulty count}"
        "matchedUser(username:$u){profile{ranking}"
        "submitStatsGlobal{acSubmissionNum{difficulty count}}}}"
    )
    body = json.dumps({"query": query, "variables": {"u": user}}).encode()
    headers = {
        "Content-Type": "application/json",
        "Referer": "https://leetcode.com",
        "User-Agent": "Mozilla/5.0 (profile-stats-bot)",
    }
    res = http_json("https://leetcode.com/graphql", data=body, headers=headers)
    data = res["data"]
    nums = data["matchedUser"]["submitStatsGlobal"]["acSubmissionNum"]
    solved = {n["difficulty"]: n["count"] for n in nums}
    totals = {n["difficulty"]: n["count"] for n in data.get("allQuestionsCount") or []}
    return {
        "leetcode": solved["All"],
        "leetcode_split": [solved.get(k, 0) for k in ("Easy", "Medium", "Hard")],
        "leetcode_totals": [totals.get(k, 0) for k in ("Easy", "Medium", "Hard")],
        "leetcode_rank": (data["matchedUser"].get("profile") or {}).get("ranking"),
    }


def project_stats(token, repos):
    """Commit count and last push for each featured repo, in one GraphQL call."""
    parts = []
    for i, full in enumerate(repos):
        owner, name = full.split("/")
        parts.append(
            f'r{i}: repository(owner:"{owner}",name:"{name}"){{ pushedAt '
            "defaultBranchRef{target{... on Commit{history{totalCount}}}} }"
        )
    data = gql(token, "query{" + " ".join(parts) + "}", {})
    out = {}
    for i, full in enumerate(repos):
        node = data.get(f"r{i}")
        if node:
            ref = node.get("defaultBranchRef") or {}
            out[full] = {
                "pushed": node.get("pushedAt"),
                "commits": ((ref.get("target") or {}).get("history") or {}).get("totalCount"),
            }
    return {"projects": out}


def load_json(path, default):
    try:
        return json.loads(path.read_text())
    except Exception:
        return default


def activity_markdown(values, year):
    b = values.get("breakdown") or {}
    rows = []
    for r in values.get("repos") or []:
        if r["private"]:
            name = "🔒 Private client work"
        else:
            name = f'[{r["name"].split("/")[-1]}]({r["url"]})'
        rows.append(f'| {name} | {r.get("lang") or "—"} | **{r["commits"]}** |')
    lines = []
    if b:
        lines.append(
            f'<p align="center"><sub><b>{year} so far:</b> '
            + " · ".join(f"{b[k]} {label}" for k, label in (
                ("commits", "commits"), ("prs", "pull requests"), ("reviews", "code reviews"),
                ("issues", "issues"), ("private", "in private repos")) if b.get(k))
            + "</sub></p>"
        )
    if rows:
        lines += ["", "| Where I committed most this year | Language | Commits |", "|:--|:--:|:--:|", *rows]
    return "\n".join(lines)


def update_readme_block(md):
    if not README.exists() or not md:
        return
    text = README.read_text()
    new = re.sub(
        r"(<!--ACTIVITY:START-->)(.*?)(<!--ACTIVITY:END-->)",
        lambda m: f"{m.group(1)}\n{md}\n{m.group(3)}",
        text,
        flags=re.S,
    )
    if new != text:
        README.write_text(new)


def main():
    profile = load_json(PROFILE, {})
    cache = load_json(CACHE, {})
    manual = profile.get("manual", {})
    user = profile.get("github_user", "architjoke")
    now = datetime.now(timezone.utc)
    fresh = {}

    pat = os.environ.get("PROFILE_TOKEN")
    gh_token = os.environ.get("GITHUB_TOKEN")
    sources = []
    if pat:
        sources.append(("GitHub (private + public)", lambda: github_data(user, pat, True)))
    if gh_token:
        sources.append(("GitHub (public only)", lambda: github_data(user, gh_token, False)))
    for name, fn in sources:
        try:
            fresh.update(fn())
            print(f"{name}: ok")
            break
        except Exception as exc:
            print(f"{name}: failed ({exc})", file=sys.stderr)
    projects = load_json(PROJECTS, [])
    token = pat or gh_token
    if token and projects:
        try:
            fresh.update(project_stats(token, [p["repo"] for p in projects]))
            print("Projects: ok")
        except Exception as exc:
            print(f"Projects: failed ({exc}); using cached values", file=sys.stderr)
    try:
        fresh.update(leetcode_stats(profile.get("leetcode_user", "")))
        print("LeetCode: ok")
    except Exception as exc:
        print(f"LeetCode: failed ({exc}); using cached values", file=sys.stderr)

    values = dict(cache.get("values", {}))
    values.update(fresh)

    updated = cache.get("updated") or now.strftime("%d %b %Y")
    if values != cache.get("values"):
        updated = now.strftime("%d %b %Y")
    CACHE.write_text(json.dumps({"values": values, "updated": updated}, indent=1) + "\n")

    hero = profile.get("hero", {})
    (ASSETS / "hero.svg").write_text(svg3d.render_hero(
        hero.get("name", "ARCHIT GUPTA"),
        hero.get("tagline", "AI ENGINEER · BACKEND · PRODUCT BUILDER"),
        hero.get("stack", "FastAPI · Node/TS · PostgreSQL · PyTorch · Cursor · Claude"),
    ))

    tiles = [
        (manual.get("modules", "15+"), "backend modules", "in one platform"),
        (values.get("leetcode", "250+"), "LeetCode problems", "solved"),
        (values.get("contributions", "—"), f"contributions in {now.year}", "incl. private work"),
        (manual.get("hackathons", "5+"), "national hackathons", "& challenges"),
        (manual.get("cgpa", "8.8"), "CGPA", "B.Tech CSE '27"),
        (manual.get("certs", "20+"), "AI certifications", "Infosys Springboard"),
    ]
    (ASSETS / "stats-strip.svg").write_text(svg3d.render_stats_strip(tiles, updated))
    (ASSETS / "stats-strip-mobile.svg").write_text(svg3d.render_stats_strip(tiles, updated, "mobile"))

    weeks = values.get("weeks")
    if not weeks and not (ASSETS / "skyline-mobile.svg").exists():
        # Placeholder until the first successful API run: an empty 12-month grid.
        start = (now - timedelta(days=364)).date()
        start -= timedelta(days=(start.weekday() + 1) % 7)
        days = [start + timedelta(days=k) for k in range((now.date() - start).days + 1)]
        weeks = [[(d.isoformat(), 0, (d.weekday() + 1) % 7) for d in days[k:k + 7]] for k in range(0, len(days), 7)]
    if weeks:
        values_weeks = weeks
        extra = {"year": now.year, "year_total": values.get("contributions"),
                 "all_time": values.get("all_time"), "breakdown": values.get("breakdown")}
        (ASSETS / "skyline.svg").write_text(svg3d.render_skyline(values_weeks, extra, updated))
        (ASSETS / "skyline-mobile.svg").write_text(svg3d.render_skyline(values_weeks, extra, updated, "mobile"))
    if values.get("languages") or not (ASSETS / "languages.svg").exists():
        (ASSETS / "languages.svg").write_text(svg3d.render_languages(values.get("languages") or [], updated))

    if values.get("leetcode"):
        (ASSETS / "leetcode.svg").write_text(svg3d_extra.render_leetcode(
            values["leetcode"], values.get("leetcode_split") or [0, 0, 0],
            values.get("leetcode_totals") or [0, 0, 0], values.get("leetcode_rank"),
            profile.get("leetcode_user", ""), updated,
        ))

    cards = ASSETS / "projects"
    cards.mkdir(exist_ok=True)
    live = values.get("projects") or {}
    for p in projects:
        (cards / f'{p["slug"]}.svg').write_text(svg3d_extra.render_project_card(p, live.get(p["repo"])))

    # Light-mode twin of every graphic (hand-made ones included)
    for f in list(ASSETS.glob("*.svg")) + list(cards.glob("*.svg")):
        if f.stem.endswith("-light"):
            continue
        f.with_name(f"{f.stem}-light.svg").write_text(svg3d_extra.to_light(f.read_text()))

    update_readme_block(activity_markdown(values, now.year))
    print("done")


if __name__ == "__main__":
    main()
