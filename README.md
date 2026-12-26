# github-wrapped

Turn any **public GitHub profile** into a fun "Wrapped"-style report — in your terminal, as HTML, or as JSON.

Think of a year-in-review, but for a developer's GitHub: persona, top languages, recent activity, top project, and a just-for-fun builder score.

---

## Quick start

**Requirements:** Python 3.9+ — no third-party packages.

```bash
# Terminal report
python3 wrapped.py hitesh7333

# Also write a shareable HTML report
python3 wrapped.py hitesh7333 --html wrapped.html

# Try it offline with sample data
python3 wrapped.py --demo
```

## Example output (trimmed)

```text
  GITHUB WRAPPED  ·  octo-demo
  ────────────────────────────────────────────────────────
  Persona   The Polyglot
            "You speak more programming languages than a translator app."

  REPOS
    Stars 55  ·  Forks 8  ·  Repos 5 (5 own, 0 forked)
    Followers 42  ·  On GitHub since 2021-03-14 (5.8 yrs)

  LANGUAGES
    TypeScript   ████████░░░░░░░░░░░░  41.3%
    Python       ███░░░░░░░░░░░░░░░░░  18.3%
    ...

  RECENT ACTIVITY  (last 90 days, public)
    18 events  ·  9 active days  ·  12 pushes
    Busiest day: Monday  ·  Top hour: 15:00 UTC
    Top events: PushEvent (12)  CreateEvent (3)  IssuesEvent (3)

  TOP PROJECT
    pixel-notes  —  38 stars · 6 forks
    Markdown notes that sparkle.
    https://github.com/octo-demo/pixel-notes

  BUILDER SCORE  62 / 100
```

## What it reports

| Section | What it shows |
|---|---|
| Persona | A playful title (Polyglot, Commit Machine, Star Magnet, …) based on your stats |
| Repos | Stars, forks, own vs forked repos, followers, account age |
| Languages | Top 6 languages weighted by repository size |
| Recent activity | Public events from the last ~90 days: pushes, active days, busiest weekday, top hour, event types |
| Top project | Most starred repo (or most recently pushed if nothing is starred yet) |
| Topics | Most used repository topics |
| Builder score | A just-for-fun 0–100 score |

## Options

```text
python3 wrapped.py [username] [--demo] [--html FILE] [--json] [--no-color]
```

- `--demo` — use built-in sample data, no network needed
- `--html FILE` — write a standalone dark-themed HTML report
- `--json` — print the raw summary as JSON
- `--no-color` — disable ANSI colors in the terminal

## How it works

- Uses the public GitHub REST API (`/users/{name}`, `/users/{name}/repos`, `/users/{name}/events/public`)
- Only the Python standard library: `urllib`, `json`, `collections`, `html`
- No token needed. Unauthenticated requests are limited to **60 per hour** per IP; the tool makes 3–6 requests per run.

## Project structure

```text
wrapped.py   # Fetching, summarising, terminal output, and HTML output
README.md
```

## License

MIT
