#!/usr/bin/env python3
"""
Regenerates every live graphic in the profile README.

  assets/hero.svg          3D hero banner (static, rebuilt for consistency)
  assets/stats-strip.svg   3D stat tiles (LeetCode, contributions, manual values)
  assets/skyline.svg       3D contribution skyline, same numbers as the green graph
  assets/languages.svg     3D language bars from your repositories
  assets/activity/         where this year's commits went: a summary card and one row per repo
  README.md                the block between <!--ACTIVITY:START--> and <!--ACTIVITY:END-->

Data sources
  PROFILE_TOKEN (classic PAT, read:user)  -> includes private contributions, like your graph
  GITHUB_TOKEN  (Actions default)          -> public contributions only
  LeetCode GraphQL                         -> problems solved
Anything that fails keeps its last good value from data/cache.json.
"""
import html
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
import svg3d_activity  # noqa: E402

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
        commitContributionsByRepository(maxRepositories:100) {{
          repository {{ nameWithOwner url isPrivate description primaryLanguage {{ name }} }}
          contributions(first:100) {{ totalCount nodes {{ occurredAt commitCount }} }} }} }}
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

    # Private repos are only ever stored as one number. A token without the `repo`
    # scope gets no entry for them at all, so count whatever the total still holds.
    repos = []
    for r in yr["commitContributionsByRepository"]:
        if r["repository"]["isPrivate"]:
            continue
        months, last = [0] * 12, ""
        for n in r["contributions"]["nodes"]:
            months[int(n["occurredAt"][5:7]) - 1] += n["commitCount"]
            last = max(last, n["occurredAt"][:10])
        repos.append({
            "name": r["repository"]["nameWithOwner"],
            "url": r["repository"]["url"],
            "lang": (r["repository"]["primaryLanguage"] or {}).get("name"),
            "commits": r["contributions"]["totalCount"],
            "months": months,
            "last": last,
        })
    repos.sort(key=lambda r: -r["commits"])
    private_commits = max(0, yr["totalCommitContributions"] - sum(r["commits"] for r in repos))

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
        "private_commits": private_commits,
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


ROWS = 5  # public repos that get their own row


def activity_cards(values, now, updated, accents):
    """Write assets/activity/*.svg and return the README block that shows them."""
    out = ASSETS / "activity"
    out.mkdir(exist_ok=True)
    b = values.get("breakdown") or {}
    repos = values.get("repos") or []
    private = values.get("private_commits") or 0
    top, rest = repos[:ROWS], repos[ROWS:]
    other = sum(r["commits"] for r in rest)
    total = sum(r["commits"] for r in repos) + private

    colors = svg3d_activity.pick_colors(top, accents)
    rows = []
    for r in top:
        last = svg3d_activity.day(r.get("last") or "")
        sub = " · ".join(t for t in (r.get("lang"), last and f"last commit {last}") if t)
        rows.append({"title": r["name"].split("/")[-1], "sub": sub, "commits": r["commits"],
                     "months": r.get("months"), "link": r["url"]})
    segments = [(r["commits"], c) for r, c in zip(top, colors)]
    if other:
        segments.append((other, svg3d_activity.OTHER))
        colors.append(svg3d_activity.OTHER)
        merged = [sum(m) for m in zip(*(r.get("months") or [0] * 12 for r in rest))]
        rows.append({"title": f"{len(rest)} more public repo" + ("" if len(rest) == 1 else "s"),
                     "sub": "Everything else in the open",
                     "commits": other, "months": merged,
                     "link": f"https://github.com/{rest[0]['name'].split('/')[0]}?tab=repositories"})
    if private:
        segments.append((private, svg3d_activity.PRIVATE))
        colors.append(svg3d_activity.PRIVATE)
        rows.append({"title": "Private repositories", "sub": "Work that isn't public", "commits": private,
                     "months": None, "link": None})
    peak = max((n for r in rows for n in r["months"] or []), default=0)

    files = {}
    for suffix, layout in (("", "desktop"), ("-mobile", "mobile")):
        files[f"summary{suffix}"] = svg3d_activity.render_summary(
            now.year, total, b.get("prs", 0), len(repos), segments, updated, layout)
        for i, (r, c) in enumerate(zip(rows, colors), 1):
            files[f"row-{i}{suffix}"] = svg3d_activity.render_row(r, c, peak, total, now.month, layout)
    for f in out.glob("*.svg"):  # rows from an earlier, longer list
        if f.stem.removesuffix("-light") not in files:
            f.unlink()
    for name, svg in files.items():
        (out / f"{name}.svg").write_text(svg)

    def picture(name, alt):
        src = f"./assets/activity/{name}"
        return (f'<picture><source media="(max-width: 700px) and (prefers-color-scheme: light)" srcset="{src}-mobile-light.svg" />'
                f'<source media="(max-width: 700px)" srcset="{src}-mobile.svg" />'
                f'<source media="(prefers-color-scheme: light)" srcset="{src}-light.svg" />'
                f'<img src="{src}.svg" alt="{html.escape(alt)}" width="100%" /></picture>')

    lines = ['<div align="center">', "", picture("summary", f"{total} commits in {now.year}")]
    for i, r in enumerate(rows, 1):
        pic = picture(f"row-{i}", f'{r["title"]}: {r["commits"]} commits')
        lines.append(f'<a href="{html.escape(r["link"])}">{pic}</a>' if r["link"] else pic)
    return "\n".join([*lines, "", "</div>"])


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

    activity = activity_cards(values, now, updated, {p["repo"]: p["accent"] for p in projects if p.get("accent")})

    # Light-mode twin of every graphic (hand-made ones included)
    for f in list(ASSETS.glob("*.svg")) + list(cards.glob("*.svg")) + list((ASSETS / "activity").glob("*.svg")):
        if f.stem.endswith("-light"):
            continue
        f.with_name(f"{f.stem}-light.svg").write_text(svg3d_extra.to_light(f.read_text()))

    update_readme_block(activity)
    print("done")


if __name__ == "__main__":
    main()
