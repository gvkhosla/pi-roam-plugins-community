"""Checks the collections: python3 collection.py [folder]   every collections/*.json (a pull request, run by .github/workflows/collections.yml)
and the posts made with the form "Share a collection" (check.py hands them over). Somebody with write access looks at a post and gives it the label "accept": then the same check runs once more and writes the file.
What people write is data: it is read, never run, and a text that holds a link or HTML is refused, not repaired."""
import base64, datetime, json, os, pathlib, re, sys, unicodedata
from check import MAP, MARK, http, safe

OURS, OWNER = "RoamHub", "gvkhosla"
TITLE, LINE, WHY, USE, LEAST, MOST = 48, 100, 90, 600, 4, 12
KEY = re.compile(r"[\w.-]+/[\w.-]+(?:/[\w.@+-]+)*")
PICTURE = re.compile(r"https://github\.com/user-attachments/assets/[0-9a-f-]{36}")
STATES = {"collection", "ready", "needs-work"}
HEADINGS = ("Name of the collection", "In one line", "The plugins", "How do you use it?", "A picture of your Pi Roam")


def wrong(text, longest, least=4):
    """What is wrong with a text, or nothing."""
    if not isinstance(text, str) or len(text.strip()) < least:
        return "is missing or too short"
    if len(text.strip()) > longest:
        return f"has {len(text.strip())} characters, {longest} is the most"
    if re.search(r"https?:|www\.|\b[\w-]+\.(com|org|net|io|ai|app|sh|dev|co|xyz)\b", text, re.I):
        return "has a link in it, please leave it out"
    if re.search(r"[<>`\[\]{}|\\*#@]", text):
        return "has signs for HTML or Markdown in it, please use plain words"
    if any(unicodedata.category(c) in ("Cc", "Cf", "Cs", "Co", "Cn", "So", "Zl", "Zp") for c in text):
        return "has emoji or hidden signs in it, please use plain words"
    letters = [c for c in text if c.isalpha()]
    if len(letters) > 12 and sum(c.isupper() for c in letters) > len(letters) * .6:
        return "is in capital letters"


def judge(slug, c, plugins, others=(), author=None):
    """(what must change, what is good to know). others: {slug: collection}. author: who sends it, when that is known."""
    bad, note = [], []
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug) or len(slug) > 48:
        bad.append("The file name may only have small letters, numbers and single hyphens, like `from-your-phone.json`.")
    if not isinstance(c, dict):
        return bad + ["The file must hold one object, like the example in the guide."], note
    extra = set(c) - {"title", "line", "by", "use", "picture", "plugins"}
    if extra:
        bad.append("These fields are not known: " + ", ".join(sorted(safe(str(x), 30) for x in extra)) + ".")
    for field, name, longest in (("title", "The title", TITLE), ("line", "The line under the title", LINE)):
        w = wrong(c.get(field), longest)
        if w:
            bad.append(f"{name} {w}.")
    if "use" in c and wrong(c["use"], USE):
        bad.append(f"“How I use it” {wrong(c['use'], USE)}.")
    if "picture" in c and not PICTURE.fullmatch(str(c["picture"])):
        bad.append("The picture must be one that you dropped into a post here on GitHub (its address starts with github.com/user-attachments/assets/).")
    by = c.get("by")
    if by != OURS and not re.fullmatch(r"[A-Za-z0-9](-?[A-Za-z0-9]){0,38}", str(by)):
        bad.append("`by` must be your GitHub name.")
    elif author and author.lower() != OWNER and str(by).lower() != author.lower():
        bad.append(f"`by` must be your own GitHub name, {safe(author)}.")
    rows = c.get("plugins")
    if not isinstance(rows, list) or not all(isinstance(r, dict) and set(r) == {"key", "why"} for r in rows):
        return bad + ["`plugins` must be a list, each with a `key` and a `why`."], note
    if not LEAST <= len(rows) <= MOST:
        bad.append(f"There are {len(rows)} plugins. It should be {LEAST} to {MOST}, and most good ones have 5 to 8.")
    here, seen, makers = {p["key"].lower(): p for p in plugins}, set(), []
    for r in rows:
        key = str(r["key"]); p = here.get(key.lower()); name = safe(key, 120)
        if not p:
            bad.append(f"{name} is not on the map. Is it spelled right? If it is new, [add the plugin](https://github.com/{OWNER}/pi-roam-plugins-community/issues/new?template=submit.yml) first.")
        elif p["key"] != key:
            bad.append(f"{name} should be written {p['key']}.")
        if key.lower() in seen:
            bad.append(f"{name} is in it twice.")
        seen.add(key.lower()); makers.append(key.split("/")[0].lower())
        w = wrong(r["why"], WHY, 12)
        if w:
            bad.append(f"The sentence for {name} {w}.")
        elif p and re.sub(r"\W+", " ", r["why"]).strip().lower() == re.sub(r"\W+", " ", p["about"]).strip().lower()[:WHY]:
            note.append(f"The sentence for {name} is its own description. What does it do for you?")
        if p and not p.get("licence"):
            note.append(f"{name} shows no licence.")
        if p and p.get("fits") is False:
            note.append(f"{name} asks for another Pi Roam than the one that is out.")
    whys = [str(r["why"]).strip().lower() for r in rows]
    if len(set(whys)) < len(whys):
        bad.append("Two plugins have the same sentence.")
    own = makers.count(str(by).lower())
    if own * 2 > len(rows):
        bad.append(f"{own} of the {len(rows)} plugins are your own. Half is the most, so add some by other people that you use with them.")
    elif len(rows) >= LEAST and len(set(makers)) < 2:
        bad.append("All of them are by one maker. Add at least one by somebody else.")
    for s, o in (others or {}).items():
        if s == slug or not isinstance(o, dict):
            continue
        if str(o.get("title", "")).strip().lower() == str(c.get("title", "")).strip().lower():
            bad.append(f"There is a collection with this title already, `{s}`.")
        same = seen & {str(r.get("key", "")).lower() for r in o.get("plugins", []) if isinstance(r, dict)}
        if len(seen) and len(same) * 4 > len(seen) * 3:
            bad.append(f"Most of these plugins are in the collection `{s}` already. Would you rather change that one?")
    return bad, note


def load(folder):
    """{slug: collection, or the reason why it cannot be read}"""
    out = {}
    for f in sorted(pathlib.Path(folder).iterdir()) if pathlib.Path(folder).is_dir() else []:
        if f.is_symlink() or not f.is_file() or f.suffix != ".json" or f.stat().st_size > 20000:
            out[f.stem] = "only .json files up to 20 KB belong into this folder"
            continue
        try:
            out[f.stem] = json.loads(f.read_text("utf-8"))
        except ValueError as e:
            out[f.stem] = f"this is not JSON (line {getattr(e, 'lineno', '?')}): is there a comma too many or too few?"
    return out


def text(c):
    return json.dumps(c, ensure_ascii=False, indent=2) + "\n"


# ---- posts made with the form

def sections(body):
    parts = re.split(r"^### (.*)$", (body or "").replace("\r", ""), flags=re.M)
    return {h.strip(): "" if t.strip() == "_No response_" else t.strip() for h, t in zip(parts[1::2], parts[2::2])}


def is_post(body):
    return HEADINGS[0] in sections(body) and HEADINGS[2] in sections(body)


def find(place, plugins):
    """The plugin meant by a link or by owner/project/folder: its key, or why not."""
    m = re.search(r"[?&]plugin=([\w./@+-]+)", place) or re.search(r"/pi-roam-plugins/p/([\w./@+-]+)", place)
    if m:
        key = m[1]
    else:
        m = re.search(r"(?:github\.com/|^)([\w.-]+/[\w.-]+)(?:/(?:tree|blob)/[^/\s]+)?((?:/[\w.@+-]+)*)", place)
        if not m:
            return None, "I cannot read which plugin is meant by: " + safe(place, 80)
        key = m[1].removesuffix(".git") + m[2].removesuffix("/plugin.json")
    key = key.strip("/"); low = key.lower()
    one = [p for p in plugins if p["key"].lower() == low]
    if one:
        return one[0]["key"], None
    many = [p for p in plugins if p["project"].lower() == low]
    if len(many) == 1:
        return many[0]["key"], None
    if many:
        return None, f"{safe(key, 100)} holds {len(many)} plugins. Which one? For example `{many[0]['key']}`."
    return key, None


def from_post(body, author, plugins):
    """(slug, collection, what could not be read)"""
    s, rows, bad = sections(body), [], []
    for line in s.get(HEADINGS[2], "").split("\n"):
        line = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", line).strip()
        if not line:
            continue
        place, _, why = line.partition(" ")
        key, w = find(place.strip("<>,;:"), plugins)
        if w:
            bad.append(w); continue
        rows.append(dict(key=key, why=re.sub(r"^\s*(?:[-–—:|,]\s*)+", "", why).strip()))
    one = lambda h: re.sub(r"\s+", " ", s.get(h, "")).strip()
    title = one(HEADINGS[0])
    slug = "-".join(re.findall(r"[a-z0-9]+", unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()))[:48].strip("-") or "collection"
    c = dict(title=title, line=one(HEADINGS[1]), by=OURS if author.lower() == OWNER else author)
    if one(HEADINGS[3]):
        c["use"] = one(HEADINGS[3])
    if one(HEADINGS[4]):
        m = PICTURE.search(s[HEADINGS[4]])
        c["picture"] = m[0] if m else "no picture from GitHub"
    return slug, {**c, "plugins": rows}, bad


def answer(body, author, plugins, others):
    """dict(state, slug, collection, text)"""
    slug, c, bad = from_post(body, author, plugins)
    more, note = judge(slug, c, plugins, others)
    bad += more
    if slug in others:
        bad.append(f"There is a collection with almost this name already, `{slug}`. Please choose another name.")
    if bad:
        say = "Thank you. A few things before it can go online:\n\n" + "\n".join("- " + b for b in bad) + "\n\nEdit the post, and I look again."
    else:
        say = f"Everything needed is there. Somebody looks at it, and then it gets a page of its own under {MAP}/collections, with your name on it."
    if note:
        say += "\n\nGood to know:\n" + "\n".join("- " + n for n in note)
    return dict(state="needs-work" if bad else "ready", slug=slug, collection=c, text=say)


def fresh(repo, number, token, minutes=15):
    """Was the post changed just now? Then it may not be the one that was looked at when the label was given."""
    owner, name = repo.split("/")
    asked = {"query": "query($o:String!,$n:String!,$i:Int!){repository(owner:$o,name:$n){issue(number:$i){lastEditedAt}}}", "variables": {"o": owner, "n": name, "i": number}}
    at = http("https://api.github.com/graphql", "POST", asked, token)["data"]["repository"]["issue"]["lastEditedAt"]
    return bool(at) and datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.fromisoformat(at.replace("Z", "+00:00")) < datetime.timedelta(minutes=minutes)


def post(event, token):
    """A post was made, edited or given a label."""
    issue, repo = event["issue"], event["repository"]["full_name"]
    api = f"https://api.github.com/repos/{repo}"
    call = lambda path, method="GET", body=None: http(api + path, method, body, token)
    accept = event["action"] == "labeled" and event.get("label", {}).get("name") == "accept"
    if event["action"] == "labeled" and not accept:
        return
    number = issue["number"]
    plugins = http(MAP + "/plugins.json")["plugins"]
    out = answer(issue["body"], issue["user"]["login"], plugins, load("collections"))
    names = [l["name"] for l in issue["labels"] if l["name"] not in STATES | {"accept"}] + ["collection", out["state"]]
    change = dict(labels=names, title="Collection: " + safe(out["collection"]["title"], TITLE))
    say = MARK + "\n" + out["text"]
    late = accept and out["state"] == "ready" and fresh(repo, number, token)
    if late:
        say = MARK + "\nThis post was changed in the last 15 minutes. Please read it once more, then give it the label `accept` again."
    if accept and out["state"] == "ready" and not late:
        call(f"/contents/collections/{out['slug']}.json", "PUT", dict(message=f"Collection: {safe(out['collection']['title'], TITLE)} by {out['collection']['by']} (#{number})", content=base64.b64encode(text(out["collection"]).encode()).decode()))
        change |= dict(state="closed", state_reason="completed")
        say = MARK + f"\nIt is in, thank you. Its page comes with the next update, usually within about two hours: {MAP}/collections/{out['slug']}\n\nTo change it later, edit its file in the folder `collections`."
    call(f"/issues/{number}", "PATCH", change)
    old = next((c for c in call(f"/issues/{number}/comments?per_page=100") if c["user"]["login"] == "github-actions[bot]" and c["body"].startswith(MARK)), None)
    call(f"/issues/comments/{old['id']}" if old else f"/issues/{number}/comments", "PATCH" if old else "POST", dict(body=say))
    print(out["state"], out["slug"], "accepted" if accept and out["state"] == "ready" else "")


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else "collections"
    old = load("collections") if folder != "collections" else {}
    new, plugins = load(folder), http(MAP + "/plugins.json")["plugins"]
    lines, failed = [], False
    for slug, c in new.items():
        if folder != "collections" and old.get(slug) == c:
            continue
        mine = os.environ.get("AUTHOR") or None
        if slug in old and isinstance(old[slug], dict) and mine and mine.lower() != OWNER and str(old[slug].get("by")).lower() != mine.lower():
            mine = None  # somebody mends another person's collection: the name stays, and a person looks at it
            if isinstance(c, dict) and c.get("by") != old[slug].get("by"):
                lines.append(f"- **{safe(slug)}** not yet: `by` must stay as it is."); failed = True
        bad, note = ([c], []) if isinstance(c, str) else judge(slug, c, plugins, {s: o for s, o in new.items() if isinstance(o, dict)}, mine)
        failed = failed or bool(bad)
        lines.append(f"- **{safe(slug)}** " + ("is fine" if not bad else "not yet:") + "".join(f"\n  - {b}" for b in bad) + "".join(f"\n  - Good to know: {n}" for n in note))
    say = "\n".join(lines) or "No collection changed."
    print(say)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(say + "\n")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
