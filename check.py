"""Answers a submission: is the plugin on the map already, is it a copy, does it hold a plugin of Pi Roam's, what is like it. What people write is data: it is read from the event file, never run, and only names that fit a strict pattern are repeated."""
import json, os, re, sys, urllib.error, urllib.parse, urllib.request

MAP = "https://khosla.dev/pi-roam-plugins"
MARK = "<!-- check -->"
STOP = set("a an the for to of in on and or with your you it its is are that this from by as at pi roam plugin plugins adds shows lets session sessions agent agents".split())
STATES = {"submitted", "nominated", "copy", "needs-work"}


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
here = lambda p: f"[{safe(p['name'])}]({MAP}?plugin={urllib.parse.quote(p['key'])}) by {p['maker']}"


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
    vote = "**Vote with 👍 on the post at the top.** The ones with the most votes lead the page each week."
    known = [p for p in plugins if p["project"].lower() == project.lower()]
    one = next((p for p in known if p["key"].lower() == (project + "/" + path).lower()), None) if path else known[0] if len(known) == 1 else None
    if one:
        return dict(state="nominated", title=f"{safe(one['name'])} ({one['key']})", text=f"{here(one)} is on the map, and now up for the picks of the week.\n\n{vote}")
    if known and not path:
        few = "\n".join(f"- {here(p)}: `{p['url']}`" for p in known[:30])
        return dict(state="needs-work", text=f"This project is on the map with {len(known)} plugins, and new ones in it are found without anybody's help. To put one of them up for the picks, edit the post and link its own folder:\n\n{few}")
    found, why = manifests(project, path, get)
    if why is None:
        raise RuntimeError("GitHub did not answer")
    if why:
        return dict(state="needs-work", text=why + "\n\nEdit the post, and I look again.")
    if len(found) > 1 and path not in [f for f, _ in found]:
        name = project.split("/")[1]
        return dict(state="submitted", title=f"{safe(name)}, {len(found)} plugins ({project})", text=f"Found {len(found)} plugins: {', '.join(safe(m['title']) for _, m in found[:12])}. They come onto [the map]({MAP}) within about two hours.\n\nTo put one up for the picks of the week, send its own folder after that.")
    folder, m = next((x for x in found if x[0] == path), found[0])
    twin = copy_of(m, project, plugins)
    if twin:
        return dict(state="copy", close=True, text=f"This has the same name and description as {here(twin)}, so it does not go on the map twice. If yours is another plugin, give its `plugin.json` a description of its own, edit this post, and I look again.")
    key, like = project + ("/" + folder if folder else ""), similar(m, project, plugins)
    text = f"Everything needed is there. **{safe(m['title'])}** comes onto [the map]({MAP}?plugin={urllib.parse.quote(key)}) within about two hours."
    if like:
        text += "\n\nLike it, and already there:\n" + "\n".join("- " + here(p) for p in like)
        if not different:
            text += "\n\nWhat does yours do that these don't? Edit the post and say so: it is shown with your plugin."
    return dict(state="submitted", title=f"{safe(m['title'])} ({key})", text=f"{text}\n\n{vote}" + ("" if author.lower() == project.split("/")[0].lower() else "\n\nThank you for sending somebody else's work."))


def picked(key, plugins):
    """What the label `pick` means for this plugin: a pick needs a picture and an install in one line."""
    p = next((p for p in plugins if p["key"].lower() == key.lower()), None)
    if not p:
        return "Chosen, and it leads the page once it is on the map."
    lacks = [t for t, has in (("a picture in its README, from the project itself", p.get("picture")), ("an install in one line: a `plugin.json` at the top of the project, or its folder under `chord.plugins` in `package.json`", p.get("install"))) if not has]
    if lacks:
        return "Chosen for the picks of the week, but it still needs " + " and ".join(lacks) + ". Once that is there, it goes to the front by itself."
    return f"🏁 **Picked.** It leads [the page]({MAP}) from the next update on. A badge for the README:\n\n```\n[![Picked on the Pi Roam map]({MAP}/picked.svg)]({MAP}?plugin={key})\n```"


def main():
    event = json.load(open(os.environ["GITHUB_EVENT_PATH"]))
    issue, token = event["issue"], os.environ["GITHUB_TOKEN"]
    api = f"https://api.github.com/repos/{event['repository']['full_name']}/issues"
    call = lambda path, method="GET", body=None: http(api + path, method, body, token)
    number, get = issue["number"], lambda url: http(url, token=token if url.startswith("https://api.github.com/") else None)
    if event["action"] == "labeled":
        key = re.search(r"\(([\w.-]+/[\w./@+-]+)\)$", issue["title"])
        if key:
            call(f"/{number}/comments", "POST", dict(body=picked(key[1], http(MAP + "/plugins.json")["plugins"])))
        return
    if event["action"] == "edited" and "body" not in event.get("changes", {}):
        return
    plugins = http(MAP + "/plugins.json")["plugins"]
    out = judge(issue["body"], issue["user"]["login"], plugins, get)
    key = re.search(r"\(([^()]+)\)$", out.get("title", ""))
    if key:
        others = [i for i in call("?state=open&per_page=100") if i["number"] != number and "pull_request" not in i and i["title"].lower().endswith("(" + key[1].lower() + ")")]
        if others:
            out = dict(state="nominated", drop=True, close=True, text=f"This one has a post already: #{min(i['number'] for i in others)}. Please give your 👍 there, so that the votes stay together.")
    labels = [l["name"] for l in issue["labels"] if l["name"] not in STATES] + ([] if out.get("drop") else [out["state"]])
    change = dict(labels=labels, state="closed" if out.get("close") else "open")
    if out.get("close"):
        change["state_reason"] = "not_planned"
    if out.get("title"):
        change["title"] = out["title"]
    call(f"/{number}", "PATCH", change)
    text = MARK + "\n" + out["text"]
    old = next((c for c in call(f"/{number}/comments?per_page=100") if c["user"]["login"] == "github-actions[bot]" and c["body"].startswith(MARK)), None)
    call(f"/comments/{old['id']}" if old else f"/{number}/comments", "PATCH" if old else "POST", dict(body=text))
    print(out["state"], out.get("title", ""))


if __name__ == "__main__":
    main()
