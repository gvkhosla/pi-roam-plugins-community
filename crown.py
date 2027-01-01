"""Tells the plugins of the day that they won, once each. The page decides who did (won.json); this only writes it under their post."""
import os, re
from check import MAP, http

MARK, api = "<!-- day -->", f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/issues"
call = lambda path, method="GET", body=None: http(api + path, method, body, os.environ["GITHUB_TOKEN"])
for w in http(MAP + "/won.json")[-7:]:
    if not (isinstance(w["post"], int) and re.fullmatch(r"[\w./@+-]+", w["key"]) and re.fullmatch(r"\d{4}-\d\d-\d\d", w["day"])):
        continue
    if any(c["body"].startswith(MARK) for c in call(f"/{w['post']}/comments?per_page=100")):
        continue
    call(f"/{w['post']}/comments", "POST", dict(body=f"{MARK}\n🏁 **Plugin of the day**, {w['day']}, with {int(w['upvotes'])} upvotes. It wears a gold flag on [the map]({MAP}). A badge for the README:\n\n```\n[![Pi Roam plugin of the day]({MAP}/day.svg)]({MAP}?plugin={w['key']})\n```"))
    print("told", w["key"])
