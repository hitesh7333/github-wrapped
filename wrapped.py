#!/usr/bin/env python3
"""github-wrapped — turn a public GitHub profile into a fun "Wrapped" report.

Usage:
    python3 wrapped.py hitesh7333
    python3 wrapped.py hitesh7333 --html wrapped.html
    python3 wrapped.py --demo

Only the Python standard library is used. Data comes from the public GitHub REST
API (no token needed, but unauthenticated requests are limited to 60 per hour).
"""

from __future__ import annotations

import argparse
import html
import json
import sys
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timezone

API = "https://api.github.com"
USER_AGENT = "github-wrapped/1.0"

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
CYAN = "\033[36m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
MAGENTA = "\033[35m"

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


# --------------------------------------------------------------------------- #
# Data loading
# --------------------------------------------------------------------------- #

def parse_time(value):
    """Parse a GitHub ISO timestamp like 2026-12-26T06:00:00Z."""
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def api_get(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_profile(username):
    """Fetch public user info, owned repos (up to 1000), and recent public events (up to 300)."""
    user = api_get(f"{API}/users/{username}")

    repos = []
    for page in range(1, 11):
        batch = api_get(
            f"{API}/users/{username}/repos?per_page=100&page={page}&type=owner&sort=updated"
        )
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break

    events = []
    for page in range(1, 4):
        batch = api_get(f"{API}/users/{username}/events/public?per_page=100&page={page}")
        if not batch:
            break
        events.extend(batch)
        if len(batch) < 100:
            break

    return user, repos, events


def demo_profile():
    """Built-in sample data so the tool runs without network access."""
    user = {
        "login": "octo-demo",
        "name": "Octo Demo",
        "avatar_url": "",
        "bio": "Sample profile for github-wrapped",
        "created_at": "2021-03-14T10:00:00Z",
        "followers": 42,
        "public_repos": 5,
    }
    repos = [
        {"name": "pixel-notes", "description": "Markdown notes that sparkle.",
         "language": "TypeScript", "size": 900, "stargazers_count": 38, "forks_count": 6,
         "fork": False, "created_at": "2023-01-10T10:00:00Z", "pushed_at": "2026-11-20T10:00:00Z",
         "topics": ["notes", "markdown"], "html_url": "https://github.com/octo-demo/pixel-notes"},
        {"name": "chat-bot", "description": "Tiny FAQ chatbot.",
         "language": "Python", "size": 400, "stargazers_count": 12, "forks_count": 2,
         "fork": False, "created_at": "2024-05-02T10:00:00Z", "pushed_at": "2026-10-02T10:00:00Z",
         "topics": ["ai", "python"], "html_url": "https://github.com/octo-demo/chat-bot"},
        {"name": "mini-db", "description": "A toy key-value store.",
         "language": "Go", "size": 300, "stargazers_count": 4, "forks_count": 0,
         "fork": False, "created_at": "2025-02-11T10:00:00Z", "pushed_at": "2026-09-11T10:00:00Z",
         "topics": ["database"], "html_url": "https://github.com/octo-demo/mini-db"},
        {"name": "landing-page", "description": "Personal site.",
         "language": "CSS", "size": 200, "stargazers_count": 1, "forks_count": 0,
         "fork": False, "created_at": "2022-08-11T10:00:00Z", "pushed_at": "2026-08-11T10:00:00Z",
         "topics": ["html"], "html_url": "https://github.com/octo-demo/landing-page"},
        {"name": "style-guide", "description": None,
         "language": "JavaScript", "size": 120, "stargazers_count": 0, "forks_count": 0,
         "fork": False, "created_at": "2026-07-01T10:00:00Z", "pushed_at": "2026-12-01T10:00:00Z",
         "topics": [], "html_url": "https://github.com/octo-demo/style-guide"},
    ]
    events = []
    for i in range(18):
        day = f"2026-12-{10 + (i % 9):02d}T{9 + (i % 8):02d}:00:00Z"
        if i < 12:
            etype = "PushEvent"
        elif i < 15:
            etype = "CreateEvent"
        else:
            etype = "IssuesEvent"
        events.append({"type": etype, "created_at": day})
    return user, repos, events


# --------------------------------------------------------------------------- #
# Summarising
# --------------------------------------------------------------------------- #

def pick_persona(own, languages, stars, pushes, forks):
    if len(languages) >= 4:
        return "The Polyglot", "You speak more programming languages than a translator app."
    if stars >= 50:
        return "The Star Magnet", "Your code gets starred while you sleep."
    if pushes >= 25:
        return "The Commit Machine", "Green squares everywhere. Your keyboard fears you."
    if own and forks == 0 and len(own) >= 5:
        return "The Original Builder", "Fresh ideas, shipped from scratch."
    if own:
        return "The Rising Developer", "Small steps today, big repos tomorrow."
    return "The Explorer", "Every great journey starts with a first commit."


def build_summary(user, repos, events):
    login = user.get("login") or "unknown"
    own = [r for r in repos if not r.get("fork")]

    total_stars = sum(r.get("stargazers_count", 0) or 0 for r in repos)
    total_forks = sum(r.get("forks_count", 0) or 0 for r in repos)
    total_size_kb = sum(r.get("size", 0) or 0 for r in own)

    # Languages weighted by repository size (proves which languages take the most space).
    lang_weight = Counter()
    for repo in own:
        language = repo.get("language")
        if language:
            lang_weight[language] += max(repo.get("size", 0) or 0, 1)
    lang_total = sum(lang_weight.values()) or 1
    languages = [
        {"name": name, "share": round(weight / lang_total * 100, 1)}
        for name, weight in lang_weight.most_common(6)
    ]

    topic_counts = Counter()
    for repo in own:
        for topic in (repo.get("topics") or []):
            topic_counts[topic] += 1
    top_topics = [name for name, _ in topic_counts.most_common(6)]

    # Best repository: most starred, or most recently pushed when nothing is starred yet.
    star_repo = max(repos, key=lambda r: r.get("stargazers_count", 0) or 0, default=None)
    if star_repo is not None and not (star_repo.get("stargazers_count") or 0):
        star_repo = max(repos, key=lambda r: r.get("pushed_at") or "", default=None)

    top_project = None
    if star_repo is not None:
        owner = (user.get("login") or "")
        top_project = {
            "name": star_repo.get("name") or "",
            "description": star_repo.get("description") or "",
            "stars": star_repo.get("stargazers_count", 0) or 0,
            "forks": star_repo.get("forks_count", 0) or 0,
            "url": star_repo.get("html_url") or f"https://github.com/{owner}/{star_repo.get('name', '')}",
            "language": star_repo.get("language") or "",
        }

    first_repo = min(repos, key=lambda r: r.get("created_at") or "9999", default=None)
    newest_repo = max(repos, key=lambda r: r.get("created_at") or "", default=None)

    account_since = (user.get("created_at") or "")[:10]
    account_years = 0.0
    created_dt = parse_time(user.get("created_at"))
    if created_dt:
        account_years = round((datetime.now(timezone.utc) - created_dt).days / 365.25, 1)

    # Recent public activity (GitHub keeps about 90 days of public events).
    type_counts = Counter()
    active_day_set = set()
    weekday_counts = Counter()
    hour_counts = Counter()
    for event in events:
        etype = event.get("type") or ""
        type_counts[etype] += 1
        when = parse_time(event.get("created_at"))
        if when is None:
            continue
        active_day_set.add(when.date().isoformat())
        weekday_counts[when.weekday()] += 1
        hour_counts[when.hour] += 1

    most_active_day = WEEKDAYS[max(weekday_counts, key=weekday_counts.get)] if weekday_counts else None
    top_hour = max(hour_counts, key=hour_counts.get) if hour_counts else None
    top_events = [{"type": name, "count": count} for name, count in type_counts.most_common(4)]

    persona, tagline = pick_persona(
        own, languages, total_stars, type_counts.get("PushEvent", 0), total_forks
    )

    followers = user.get("followers") or 0
    score = min(100, 30 + len(own) * 4 + min(total_stars, 15) * 2 + min(followers, 10) * 2 + len(languages) * 4)

    return {
        "login": login,
        "name": user.get("name") or "",
        "avatar_url": user.get("avatar_url") or "",
        "bio": user.get("bio") or "",
        "profile_url": f"https://github.com/{login}",
        "account_since": account_since,
        "account_years": account_years,
        "repos_total": len(repos),
        "own_repos": len(own),
        "forked_repos": len(repos) - len(own),
        "total_stars": total_stars,
        "total_forks": total_forks,
        "followers": followers,
        "total_size_kb": total_size_kb,
        "languages": languages,
        "top_topics": top_topics,
        "top_project": top_project,
        "first_repo": {
            "name": (first_repo or {}).get("name", ""),
            "date": ((first_repo or {}).get("created_at") or "")[:10],
        } if first_repo else None,
        "newest_repo": {
            "name": (newest_repo or {}).get("name", ""),
            "date": ((newest_repo or {}).get("created_at") or "")[:10],
        } if newest_repo else None,
        "recent_events": len(events),
        "recent_pushes": type_counts.get("PushEvent", 0),
        "active_days": len(active_day_set),
        "most_active_day": most_active_day,
        "top_hour": top_hour,
        "top_events": top_events,
        "persona": persona,
        "tagline": tagline,
        "score": score,
    }


# --------------------------------------------------------------------------- #
# Terminal output
# --------------------------------------------------------------------------- #

def print_report(summary, color=True):
    def paint(text, code):
        return f"{code}{text}{RESET}" if color else text

    rule = "─" * 56
    print()
    print(paint("  GITHUB WRAPPED", BOLD + MAGENTA) + paint(f"  ·  {summary['login']}", BOLD))
    print(paint("  " + rule, DIM))
    print(f"  {paint('Persona', DIM)}   {paint(summary['persona'], BOLD + CYAN)}")
    print(paint(f"            \"{summary['tagline']}\"", DIM))
    print()
    print(paint("  REPOS", BOLD + YELLOW))
    print(
        f"    Stars {paint(str(summary['total_stars']), BOLD)}  ·  "
        f"Forks {paint(str(summary['total_forks']), BOLD)}  ·  "
        f"Repos {summary['repos_total']} ({summary['own_repos']} own, {summary['forked_repos']} forked)"
    )
    since = summary["account_since"] or "—"
    print(f"    Followers {summary['followers']}  ·  On GitHub since {since} ({summary['account_years']} yrs)")
    print()

    print(paint("  LANGUAGES", BOLD + YELLOW))
    if summary["languages"]:
        for language in summary["languages"]:
            filled = max(0, min(20, round(language["share"] / 100 * 20)))
            bar = paint("█" * filled, GREEN) + paint("░" * (20 - filled), DIM)
            print(f"    {language['name'][:12]:<12} {bar} {language['share']:>5.1f}%")
    else:
        print(paint("    No language data yet.", DIM))
    print()

    print(paint("  RECENT ACTIVITY", BOLD + YELLOW) + paint("  (last 90 days, public)", DIM))
    print(
        f"    {summary['recent_events']} events  ·  {summary['active_days']} active days  ·  "
        f"{summary['recent_pushes']} pushes"
    )
    if summary["most_active_day"]:
        hour_text = ""
        if summary["top_hour"] is not None:
            hour_text = f"  ·  Top hour: {summary['top_hour']:02d}:00 UTC"
        print(f"    Busiest day: {summary['most_active_day']}{hour_text}")
    if summary["top_events"]:
        event_text = "  ".join(f"{item['type']} ({item['count']})" for item in summary["top_events"])
        print(f"    Top events: {event_text}")
    print()

    top = summary.get("top_project")
    if top:
        print(paint("  TOP PROJECT", BOLD + YELLOW))
        print(f"    {paint(top['name'], BOLD)}  —  {top['stars']} stars · {top['forks']} forks")
        if top.get("description"):
            print(paint(f"    {top['description']}", DIM))
        print(paint(f"    {top['url']}", DIM))
        print()

    if summary.get("top_topics"):
        print(paint("  TOPICS", BOLD + YELLOW))
        print("    " + "  ".join("#" + topic for topic in summary["top_topics"]))
        print()

    print(paint(f"  BUILDER SCORE  {summary['score']} / 100", BOLD + CYAN))
    print(paint("  " + rule, DIM))
    print(paint("  Generated by github-wrapped · public data only", DIM))
    print()


# --------------------------------------------------------------------------- #
# HTML output
# --------------------------------------------------------------------------- #

WRAPPED_CSS = """
* { box-sizing: border-box; }
body {
  margin: 0; min-height: 100vh; padding: 32px 16px;
  background: radial-gradient(900px 480px at 15% -10%, #2b1b5e 0%, #0b1020 60%);
  color: #e9ecf7; font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  display: flex; justify-content: center;
}
.wrap { width: 100%; max-width: 860px; display: flex; flex-direction: column; gap: 16px; }
.topbar { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }
.avatar { width: 64px; height: 64px; border-radius: 18px; object-fit: cover; border: 2px solid rgba(255,255,255,.15); }
.headline { font-size: 13px; letter-spacing: 2.5px; text-transform: uppercase; color: #a78bfa; font-weight: 800; margin: 0 0 4px; }
.title { margin: 0; font-size: 30px; font-weight: 800; letter-spacing: -0.5px; }
.sub { margin: 4px 0 0; color: #9aa6c4; font-size: 14px; }
.persona {
  background: linear-gradient(135deg, rgba(94,234,212,.14), rgba(167,139,250,.16));
  border: 1px solid rgba(167,139,250,.35); border-radius: 18px; padding: 20px 22px;
}
.persona .kicker { margin: 0 0 6px; }
.persona .name { margin: 0; font-size: 26px; font-weight: 800; color: #5eead4; }
.persona .tag { margin: 6px 0 0; color: #c8d0e8; font-size: 15px; }
.kicker { font-size: 11px; letter-spacing: 1.8px; text-transform: uppercase; color: #8e9bbd; font-weight: 800; margin: 0 0 10px; }
.grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
.card { background: #121a2e; border: 1px solid #24304d; border-radius: 16px; padding: 16px 18px; }
.stat .num { font-size: 30px; font-weight: 800; line-height: 1.1; font-variant-numeric: tabular-nums; }
.stat .lbl { font-size: 12px; color: #8e9bbd; margin-top: 4px; }
.stat:nth-child(1) .num { color: #5eead4; }
.stat:nth-child(2) .num { color: #a78bfa; }
.stat:nth-child(3) .num { color: #fbbf24; }
.stat:nth-child(4) .num { color: #ff8fab; }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.lang { display: flex; align-items: center; gap: 10px; margin-bottom: 10px; font-size: 13px; }
.lang:last-child { margin-bottom: 0; }
.lang-name { width: 96px; flex-shrink: 0; color: #c8d0e8; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.bar { flex: 1; height: 10px; background: #1d2740; border-radius: 999px; overflow: hidden; }
.bar span { display: block; height: 100%; background: linear-gradient(90deg, #5eead4, #a78bfa); border-radius: 999px; }
.lang-share { width: 48px; text-align: right; color: #8e9bbd; font-variant-numeric: tabular-nums; }
.pill { display: inline-block; padding: 4px 10px; border-radius: 999px; background: #1a2440; border: 1px solid #2b3960; font-size: 12px; color: #c8d0e8; margin: 0 6px 6px 0; }
.muted { color: #8e9bbd; font-size: 13px; margin: 0; }
.top h3 { margin: 0 0 4px; font-size: 19px; }
.top .meta { margin: 10px 0 4px; font-size: 13px; color: #fbbf24; font-weight: 700; }
.top a { color: #5eead4; font-size: 13px; text-decoration: none; word-break: break-all; }
.top a:hover { text-decoration: underline; }
.score { display: flex; justify-content: space-between; align-items: center; gap: 14px; flex-wrap: wrap; }
.score .num { font-size: 36px; font-weight: 800; color: #5eead4; }
.score .track { height: 12px; background: #1d2740; border-radius: 999px; overflow: hidden; margin-top: 8px; }
.score .track span { display: block; height: 100%; background: linear-gradient(90deg, #fbbf24, #ff6b81, #a78bfa, #5eead4); border-radius: 999px; }
.footer { text-align: center; color: #6f7b9b; font-size: 12px; padding: 6px 0 4px; }
.footer a { color: #9aa6c4; }
@media (max-width: 700px) {
  .grid { grid-template-columns: repeat(2, 1fr); }
  .two { grid-template-columns: 1fr; }
  .title { font-size: 24px; }
}
"""


def build_html(summary):
    esc = html.escape
    login = esc(summary["login"])
    display_name = esc(summary["name"] or summary["login"])

    avatar_html = ""
    if summary.get("avatar_url"):
        avatar_html = f'<img class="avatar" src="{esc(summary["avatar_url"])}" alt="">'

    lang_rows = ""
    for language in summary["languages"]:
        lang_rows += (
            '<div class="lang">'
            f'<span class="lang-name">{esc(language["name"])}</span>'
            f'<span class="bar"><span style="width:{language["share"]}%"></span></span>'
            f'<span class="lang-share">{language["share"]:.1f}%</span>'
            '</div>'
        )
    if not lang_rows:
        lang_rows = '<p class="muted">No language data yet.</p>'

    events_html = "".join(
        f'<span class="pill">{esc(item["type"])} · {item["count"]}</span>'
        for item in summary["top_events"]
    ) or '<p class="muted">No recent public events.</p>'

    topics_html = "".join(
        f'<span class="pill">#{esc(topic)}</span>' for topic in summary["top_topics"]
    )

    top_html = ""
    top = summary.get("top_project")
    if top:
        top_html = (
            '<div class="card top">'
            '<p class="kicker">Top project</p>'
            f'<h3>{esc(top["name"])}</h3>'
            f'<p class="muted">{esc(top["description"])}</p>'
            f'<p class="meta">{top["stars"]} stars · {top["forks"]} forks</p>'
            f'<a href="{esc(top["url"])}" target="_blank" rel="noopener">{esc(top["url"])}</a>'
            '</div>'
        )

    activity_line = (
        f'{summary["recent_events"]} public events · {summary["active_days"]} active days · '
        f'{summary["recent_pushes"]} pushes'
    )
    if summary["most_active_day"]:
        activity_line += f' · busiest on {summary["most_active_day"]}'

    body = (
        '<div class="wrap">'
        '<header class="topbar">'
        + avatar_html
        + '<div>'
        '<p class="headline">GitHub Wrapped</p>'
        f'<h1 class="title">{display_name}</h1>'
        f'<p class="sub">@{login} · on GitHub since {esc(summary["account_since"] or "—")} '
        f'({summary["account_years"]} yrs)</p>'
        '</div>'
        '</header>'

        '<section class="persona">'
        '<p class="kicker">Your developer persona</p>'
        f'<p class="name">{esc(summary["persona"])}</p>'
        f'<p class="tag">“{esc(summary["tagline"])}”</p>'
        '</section>'

        '<section class="grid">'
        f'<div class="card stat"><div class="num">{summary["repos_total"]}</div><div class="lbl">Repositories ({summary["own_repos"]} own)</div></div>'
        f'<div class="card stat"><div class="num">{summary["total_stars"]}</div><div class="lbl">Stars earned</div></div>'
        f'<div class="card stat"><div class="num">{summary["followers"]}</div><div class="lbl">Followers</div></div>'
        f'<div class="card stat"><div class="num">{summary["total_forks"]}</div><div class="lbl">Forks</div></div>'
        '</section>'

        '<section class="two">'
        '<div class="card"><p class="kicker">Languages by repo size</p>' + lang_rows + '</div>'
        '<div class="card"><p class="kicker">Recent activity · last 90 days</p>'
        f'<p class="muted" style="margin-bottom:10px">{esc(activity_line)}</p>'
        + events_html
        + (('<p class="kicker" style="margin-top:14px">Topics</p>' + topics_html) if topics_html else "")
        + '</div>'
        '</section>'

        + top_html
        + '<section class="card score">'
        '<div><p class="kicker">Builder score</p>'
        '<p class="muted">A just-for-fun mix of repos, stars, followers, and languages.</p></div>'
        f'<div class="num">{summary["score"]}<span class="muted" style="font-size:14px"> / 100</span>'
        f'<div class="track"><span style="width:{summary["score"]}%"></span></div></div>'
        '</section>'

        '<p class="footer">Generated by '
        '<a href="https://github.com/hitesh7333/github-wrapped">github-wrapped</a> · public data only</p>'
        '</div>'
    )

    return (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f'<title>GitHub Wrapped · {login}</title>\n'
        '<style>' + WRAPPED_CSS + '</style>\n</head>\n<body>\n' + body + '\n</body>\n</html>\n'
    )


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Turn a public GitHub profile into a Wrapped-style report.",
    )
    parser.add_argument("username", nargs="?", help="GitHub username (public profile)")
    parser.add_argument("--demo", action="store_true", help="use built-in sample data (no network)")
    parser.add_argument("--html", metavar="FILE", help="also write a standalone HTML report to FILE")
    parser.add_argument("--json", action="store_true", help="print the summary as JSON")
    parser.add_argument("--no-color", action="store_true", help="disable ANSI colors")
    args = parser.parse_args(argv)

    if args.demo:
        user, repos, events = demo_profile()
    elif args.username:
        try:
            user, repos, events = fetch_profile(args.username)
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                print(f"User not found: {args.username}", file=sys.stderr)
            elif exc.code == 403:
                print("GitHub API rate limit reached. Wait a while or run with --demo.", file=sys.stderr)
            else:
                print(f"GitHub API error: HTTP {exc.code}", file=sys.stderr)
            return 1
        except urllib.error.URLError as exc:
            print(f"Network error: {exc.reason}. Try --demo for sample output.", file=sys.stderr)
            return 1
    else:
        parser.print_help()
        return 2

    summary = build_summary(user, repos, events)

    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        use_color = not args.no_color and hasattr(sys.stdout, "isatty") and sys.stdout.isatty()
        print_report(summary, color=use_color)

    if args.html:
        try:
            with open(args.html, "w", encoding="utf-8") as handle:
                handle.write(build_html(summary))
            print(f"HTML report written to {args.html}")
        except OSError as exc:
            print(f"Could not write {args.html}: {exc}", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
