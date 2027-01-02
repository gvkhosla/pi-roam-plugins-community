"""Answers a submission (judge) and a maker's correction of their own plugin (mend). A submission: is the plugin on the map already, is it a copy, does it hold a plugin of Pi Roam's, what is like it. What people write is data: it is read from the event file, never run, and only names that fit a strict pattern are repeated."""
import base64, json, os, re, sys, unicodedata, urllib.error, urllib.parse, urllib.request

MAP = "https://roamhub.dev"
MARK = "<!-- check -->"
MEND = "https://github.com/gvkhosla/pi-roam-plugins-community/issues/new?template=mend.yml"
STOP = set("a an the for to of in on and or with your you it its is are that this from by as at pi roam plugin plugins adds shows lets session sessions agent agents".split())
STATES = {"submitted", "nominated", "copy", "needs-work", "needs-proof", "mended"}
PROOF = ".github/pi-roam-plugins.txt"  # a maker's own project names there who may correct its plugins


def http(url, method="GET", body=None, token=None):
    head = {"user-agent": "pi-roam-plugins-community", "accept": "application/vnd.github+json"}
    if token:
        head["authorization"] = "Bearer " + token
    request = urllib.request.Request(url, None if body is None else json.dumps(body).encode(), head, method=method)
    with urllib.request.urlopen(request, timeout=40) as answer:
        text = answer.read()
    return json.loads(text) if text else None


def parse(body):
    """The two answers of the form."""
    parts = re.split(r"^### .*$", (body or "").replace("\r", ""), flags=re.M)
    take = lambda n: parts[n].strip() if len(parts) > n else ""
    different = take(2)
    return take(1), "" if different == "_No response_" else different


def link(text):
    """owner/project and the folder in it, or None."""
    m = re.search(r"github\.com/([A-Za-z0-9][\w-]{0,38})/([\w.-]{1,100})(?:/(?:tree|blob)/[^/\s]+/([\w./@+-]+))?", text or "")
    if not m:
        return None
    path = (m[3] or "").strip("/").removesuffix("plugin.json").strip("/")
    if ".." in path.split("/"):
        return None
    return m[1] + "/" + m[2].removesuffix(".git"), path


flat = lambda s: re.sub(r"\W+", " ", s or "").strip().lower()
words = lambda s: {w for w in re.findall(r"[^\W_]{3,}", (s or "").lower()) if w not in STOP}
safe = lambda s, n=80: re.sub(r"[^\w .,:+&/()'’–-]", "", re.sub(r"\s+", " ", s or "")).replace("://", " ").strip()[:n]
page = lambda key: MAP + "/p/" + urllib.parse.quote(key, safe="/@+~")
here = lambda p: f"[{safe(p['name'])}]({page(p['key'])}) by {p['maker']}"


def copy_of(manifest, project, plugins):
    """Same name and same opening words as somebody else's."""
    name, about = flat(manifest["title"]), flat(manifest["description"])
    for p in plugins:
        if p["project"].lower() == project.lower() or p["maker"].lower() == project.split("/")[0].lower():
            continue
        if len(about) > 24 and flat(p["about"])[:60] == about[:60] and (flat(p["name"]) == name or len(about) > 45):
            return p
    return None


def similar(manifest, project, plugins, n=3):
    title, mine = words(manifest["title"]), words(manifest["title"] + " " + manifest["description"])
    rated = []
    for p in plugins:
        if p["project"].lower() == project.lower():
            continue
        t, o = words(p["name"]), words(p["name"] + " " + p["about"])
        score = 3 * len(title & t) / max(1, len(title)) + 4 * len(mine & o) / max(6, len(mine | o)) + min(1, (p.get("stars") or 0) / 100)
        if title & t or len(mine & o) >= 2:
            rated.append((score, p))
    return [p for s, p in sorted(rated, key=lambda x: -x[0])[:n] if s > .7]


def manifests(project, path, get):
    """The plugins in a project: [(folder, manifest)], and why there are none."""
    try:
        about = get(f"https://api.github.com/repos/{project}")
    except urllib.error.HTTPError as e:
        return [], "I cannot find this project. Is the link right, and is the project public?" if e.code == 404 else None
    tree = get(f"https://api.github.com/repos/{project}/git/trees/HEAD?recursive=1")["tree"]
    found = []
    for f in tree:
        if f["type"] != "blob" or f["path"].split("/")[-1] != "plugin.json" or re.search(r"node_modules/|(^|/)(tests?|fixtures?|examples?|templates?)/|\.[\w-]+-plugin/", f["path"]):
            continue
        folder = f["path"].removesuffix("plugin.json").strip("/")
        if path and folder != path and not folder.startswith(path + "/"):
            continue
        found.append((folder, f["path"]))
    out = []
    for folder, file in found[:40]:
        try:
            m = get(f"https://raw.githubusercontent.com/{project}/HEAD/{urllib.parse.quote(file)}")
        except Exception:
            continue
        if isinstance(m, dict) and all(isinstance(m.get(k), str) and m[k].strip() for k in ("name", "title", "description")):
            out.append((folder, m))
    if not out:
        return [], "I find no `plugin.json` with a `name`, `title` and `description` there. Pi Roam needs one: [how to write a plugin](https://github.com/earendil-works/pi/blob/main/apps/roam/docs/writing-plugins.md)."
    if about.get("fork") and not about.get("pushed_at", "") > about.get("created_at", ""):
        return [], "This project is a fork without changes of its own. Please send the original."
    return out, ""


def judge(body, author, plugins, get):
    """What to say and do: dict(state, title, text, close)."""
    at, different = parse(body)
    where = link(at)
    if not where:
        return dict(state="needs-work", text="I cannot read a GitHub link there. Edit the post, and I look again. It should look like `https://github.com/you/your-plugin`.")
    project, path = where
    known = [p for p in plugins if p["project"].lower() == project.lower()]
    one = next((p for p in known if p["key"].lower() == (project + "/" + path).lower()), None) if path else known[0] if len(known) == 1 else None
    if one and author.lower() == one["project"].split("/")[0].lower():
        # Its maker shows it to everybody: it stands under New plugins for that day. Once; the map remembers.
        return dict(state="submitted", title=f"{safe(one['name'])} ({one['key']})", text=f"{here(one)} goes to the top of [New plugins]({MAP}/#today) within about two hours, and everybody can upvote it. That works once for each plugin. Tell people about it!" + ("" if different else "\n\nWhat does yours do that others don't? Edit the post and say so: it is shown with your plugin."))
    if one:
        return dict(state="nominated", drop=True, close=True, title=f"{safe(one['name'])} ({one['key']})", text=f"{here(one)} is on the map already, so there is nothing left to do. Its stars, version and picture are read again by themselves. Is something wrong on its page, and is it yours? [Correct it]({MEND}).")
    if known and not path:
        few = "\n".join(f"- {here(p)}: `{p['url']}`" for p in known[:30])
        return dict(state="nominated", drop=True, close=True, text=f"This project is on the map with {len(known)} plugins, and new ones in it are found without anybody's help. These are here:\n\n{few}")
    found, why = manifests(project, path, get)
    if why is None:
        raise RuntimeError("GitHub did not answer")
    if why:
        return dict(state="needs-work", text=why + "\n\nEdit the post, and I look again.")
    if len(found) > 1 and path not in [f for f, _ in found]:
        name = project.split("/")[1]
        return dict(state="submitted", title=f"{safe(name)}, {len(found)} plugins ({project})", text=f"Found {len(found)} plugins: {', '.join(safe(m['title']) for _, m in found[:12])}. They come onto [the map]({MAP}) within about two hours.")
    folder, m = next((x for x in found if x[0] == path), found[0])
    twin = copy_of(m, project, plugins)
    if twin:
        return dict(state="copy", close=True, text=f"This has the same name and description as {here(twin)}, so I cannot tell them apart yet. **Is yours a remix? Those are very welcome.** Write into the `description` of its `plugin.json` what yours does differently, give it a name of its own if you like, and name the original in the README. Then edit this post, and I look again.")
    key, like = project + ("/" + folder if folder else ""), similar(m, project, plugins)
    text = f"Everything needed is there. **{safe(m['title'])}** comes onto the map within about two hours, with [a page of its own]({page(key)}). It also stands under [New plugins]({MAP}/#today), where everybody can upvote it."
    if like:
        text += "\n\nLike it, and already there:\n" + "\n".join("- " + here(p) for p in like)
        if not different:
            text += "\n\nWhat does yours do that these don't? Edit the post and say so: it is shown with your plugin."
    return dict(state="submitted", title=f"{safe(m['title'])} ({key})", text=text + ("" if author.lower() == project.split("/")[0].lower() else "\n\nThank you for sending somebody else's work."))


# --- makers correct their own plugins

def fields(body):
    """What stands under each heading of the form, the first time it is there."""
    parts, out = re.split(r"^### (.*)$", (body or "").replace("\r", ""), flags=re.M), {}
    for name, text in zip(parts[1::2], parts[2::2]):
        out.setdefault(name.strip(), "" if text.strip() == "_No response_" else text.strip())
    return out


def clean(text, n):
    """Plain words in one line: no links, no HTML, no Markdown, no hidden letters. live/community.py does the same again."""
    text = "".join(" " if unicodedata.category(c) in ("Cc", "Zl", "Zp") else "" if unicodedata.category(c) in ("Cf", "Co", "Cs") else c for c in text or "")
    text = re.sub(r"<[^>]*>|\b(?:https?|javascript|data):\S+|\bwww\.\S+|[<>\[\]`*#|\\]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= n else text[: n - 1].rsplit(" ", 1)[0].rstrip(" ,.;:") + "…"


def picture(text):
    """The first picture on GitHub's own hosts in what was dropped or pasted, as an address we can show, or None."""
    for u in re.findall(r"https://[^\s\"'()<>\[\]\\]+", text or ""):
        m = re.fullmatch(r"https://github\.com/([\w.-]+/[\w.-]+)/(?:blob|raw)/([^?#]+)(?:\?[^#]*)?", u)
        if m:
            u = f"https://raw.githubusercontent.com/{m[1]}/{m[2]}"
        if len(u) < 400 and ".." not in u and (re.fullmatch(r"https://github\.com/user-attachments/assets/[\w-]+", u) or re.fullmatch(r"https://(raw|user-images)\.githubusercontent\.com/[\w./%@+~-]+\.(png|jpe?g|webp|gif)", u, re.I)):
            return u
    return None


def looks(url):
    """Is there a picture at this address? By its first bytes, whatever its name says."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"Range": "bytes=0-31", "User-Agent": "pi-roam-plugins-community"}), timeout=20) as r:
            b = r.read(32)
    except Exception:
        return False
    return b[:8] == b"\x89PNG\r\n\x1a\n" or b[:3] == b"\xff\xd8\xff" or b[:4] == b"GIF8" or b[:4] == b"RIFF" and b[8:12] == b"WEBP"


def theirs(project, author, get):
    """May this account speak for the project? True when GitHub says it owns it, or when the project itself names it in PROOF. None: no such project, or it moved."""
    try:
        about = get(f"https://api.github.com/repos/{project}")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    if about["full_name"].lower() != project.lower():
        return None
    if about["owner"]["id"] == author["id"]:
        return True
    try:
        file = get(f"https://api.github.com/repos/{project}/contents/{PROOF}")
        names = base64.b64decode(file["content"]).decode("utf-8", "replace") if isinstance(file, dict) and file.get("size", 0) < 5000 else ""
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        names = ""
    return author["login"].lower() in {n.lstrip("@").lower() for n in re.split(r"[\s,;]+", names)}


def mend(body, author, plugins, get, looks=looks, before=None):
    """What to say and do about a correction. data: what the map reads from the bot's own answer, which nobody else can edit. before: the data of the last time."""
    f = fields(body)
    where = link(f.get("Link to your plugin on GitHub"))
    if not where:
        return dict(state="needs-work", text="I cannot read a GitHub link there. Edit the post, and I look again. It should look like `https://github.com/you/your-plugin`.")
    project, path = where
    known = [p for p in plugins if p["project"].lower() == project.lower() and p["url"].startswith("https://github.com/")]
    off = bool(re.search(r"^\s*- \[[xX]\]", f.get("Or take it off", ""), flags=re.M))
    if before and before.get("off") and (project + "/" + path).strip("/").lower() == before["key"].lower() and not any(p["key"].lower() == before["key"].lower() for p in known):
        if off:
            return dict(state="mended", text="It stays off the map for as long as this post is open.", data=before)
        return dict(state="needs-work", text="It comes back with the next update, usually within about two hours. If something should be different then, edit this post again.")
    if not known:
        return dict(state="needs-work", text=f"This project is not on [the map]({MAP}). Is the link right? If the plugin is missing there, [add it](https://github.com/gvkhosla/pi-roam-plugins-community/issues/new?template=submit.yml).")
    one = next((p for p in known if p["key"].lower() == (project + "/" + path).lower()), None) if path else known[0] if len(known) == 1 else None
    if not one and (path or not off):
        few = "\n".join(f"- {here(p)}: `{p['url']}`" for p in known[:40])
        return dict(state="needs-work", text=f"Which one do you mean? This project has {len(known)} plugins on the map. Put the link of one into the post, and I look again:\n\n{few}")
    shot, say = picture(f.get("Picture")), []
    change = dict(about=clean(f.get("What it does, in one line"), 240), different=clean(f.get("What does it do that others like it don't?"), 220), picture=shot, kind=f.get("Kind") if f.get("Kind") in {p["kind"] for p in plugins} else None)
    if f.get("Picture") and not shot:
        say.append("I can only show pictures that are on GitHub. Drop the picture itself into the post.")
    elif shot and not looks(shot):
        change["picture"] = None
        say.append("I find no picture at that link. PNG, JPEG, WebP and GIF work.")
    change = {k: v for k, v in change.items() if v and not off}
    if not change and not off:
        return dict(state="needs-work", text="\n\n".join(say or ["Nothing to change yet. Fill in what should be different, and I look again."]) + "\n\nEdit the post, and I look again.")
    mine = theirs(project, author, get)
    if mine is None:
        return dict(state="needs-work", text="GitHub shows no public project at that link. Did it move? Put its address of today into the post, and I look again.")
    if not mine:
        owner = project.split("/")[0]
        return dict(state="needs-proof", text=f"Nearly there. I only change a plugin for the people who make it, and I cannot see that this account may speak for `{project}`. Either way is enough:\n\n- `{owner}` opens this post instead, or\n- the project gets a file `{PROOF}` with your GitHub name in it: `{author['login']}`\n\nThen write a comment here, and I look again.")
    key = one["key"] if one else known[0]["project"]
    lines = [f"Take {'it' if one else f'all {len(known)} plugins of this project'} off the map"] if off else []
    for k, name in (("picture", "Picture"), ("about", "What it does"), ("kind", "Kind"), ("different", "What is different")):
        if k in change:
            lines.append(f"{name}: " + (f"[this one]({change[k]})" if k == "picture" else safe(change[k], 240)))
    name = safe(one["name"]) if one else safe(project.split("/")[1])
    text = f"Thank you. {'This' if off else f'The [page of {name}]({page(key)})'} changes with the next update, usually within about two hours:\n\n" + "\n".join("- " + l for l in lines)
    text += "".join("\n\n" + s for s in say) + "\n\n**Leave this post open:** it holds as long as it is. Edit it to change something, close it to go back to what your project says."
    return dict(state="mended", title=f"{'Take off' if off else 'Correct'}: {name} ({key})", text=text, data=dict(key=key, **({"off": "one" if one else "all"} if off else change)))


def main():
    event = json.load(open(os.environ["GITHUB_EVENT_PATH"]))
    issue, token = event["issue"], os.environ["GITHUB_TOKEN"]
    api = f"https://api.github.com/repos/{event['repository']['full_name']}/issues"
    call = lambda path, method="GET", body=None: http(api + path, method, body, token)
    number, get = issue["number"], lambda url: http(url, token=token if url.startswith("https://api.github.com/") else None)
    if "comment" in event and (event["comment"]["user"]["id"] != issue["user"]["id"] or "needs-proof" not in {l["name"] for l in issue["labels"]}):
        return
    if event["action"] == "edited" and "body" not in event.get("changes", {}):
        # The map finds a plugin by the title this script gave the post, so nobody else may point it at another one.
        was = event.get("changes", {}).get("title", {}).get("from", "")
        if re.search(r"\([\w./@+~-]+\)$", was) and event["sender"]["login"] != event["repository"]["owner"]["login"]:
            call(f"/{number}", "PATCH", dict(title=was))
        return
    import collection
    if collection.is_post(issue["body"]):
        return collection.post(event, token)
    plugins = http(MAP + "/plugins.json")["plugins"]
    correct = "Link to your plugin on GitHub" in fields(issue["body"])
    old = next((c for c in call(f"/{number}/comments?per_page=100") if c["user"]["login"] == "github-actions[bot]" and c["body"].startswith(MARK)), None)
    last = re.search(r"^<!-- mend (.*) -->$", old["body"], flags=re.M) if old else None
    out = mend(issue["body"], issue["user"], plugins, get, before=json.loads(last[1]) if last else None) if correct else judge(issue["body"], issue["user"]["login"], plugins, get)
    key = None if correct else re.search(r"\(([^()]+)\)$", out.get("title", ""))
    if key:
        others = [i for i in call("?state=open&per_page=100") if i["number"] != number and "pull_request" not in i and not i["title"].startswith(("Correct: ", "Take off: ")) and i["title"].lower().endswith("(" + key[1].lower() + ")")]
        if others:
            out = dict(state="nominated", drop=True, close=True, text=f"This one was sent in already: #{min(i['number'] for i in others)}.")
    labels = [l["name"] for l in issue["labels"] if l["name"] not in STATES] + ([] if out.get("drop") else [out["state"]])
    change = dict(labels=labels, state="closed" if out.get("close") else "open")
    if correct:
        del change["state"]  # open or closed is the maker's own switch
    elif out.get("close"):
        change["state_reason"] = "not_planned"
    if out.get("title"):
        change["title"] = out["title"]
    call(f"/{number}", "PATCH", change)
    text = MARK + "\n" + ("<!-- mend " + json.dumps(out["data"], sort_keys=True) + " -->\n" if out.get("data") else "") + out["text"]
    call(f"/comments/{old['id']}" if old else f"/{number}/comments", "PATCH" if old else "POST", dict(body=text))
    print(out["state"], out.get("title", ""))


def dropped():
    """When the check breaks off, the post must not keep the labels of an earlier one: the map would go on trusting it."""
    event = json.load(open(os.environ["GITHUB_EVENT_PATH"]))
    issue = event["issue"]
    http(f"https://api.github.com/repos/{event['repository']['full_name']}/issues/{issue['number']}", "PATCH", dict(labels=[l["name"] for l in issue["labels"] if l["name"] not in STATES]), os.environ["GITHUB_TOKEN"])


if __name__ == "__main__":
    try:
        main()
    except Exception:
        dropped()
        raise
