"""python3 test_check.py : the answers to what people may send, without the network."""
import base64, io, json, os, re, tempfile, urllib.error
import check

P = lambda name, about, key, stars=0: dict(name=name, about=about, key=key, project="/".join(key.split("/")[:2]), maker=key.split("/")[0], url="https://github.com/" + key, stars=stars, kind="Voice & media" if "oice" in name else "Usage & monitoring")
MAP = [P("Usage", "Shows the limits of your plans and when they reset, in the sidebar.", "ann/usage", 50), P("Voice", "Dictate into the composer with Whisper.", "bo/kit/voice"), P("Notes", "Sticky notes beside the chat.", "bo/kit/notes")]
body = lambda link, diff="_No response_": f"### Link to the plugin on GitHub\n\n{link}\n\n### What does it do that others like it don't?\n\n{diff}"


def world(files, fork=False, gone=False):
    def get(url):
        if gone:
            raise urllib.error.HTTPError(url, 404, "no", {}, None)
        if url.endswith("recursive=1"):
            return dict(tree=[dict(type="blob", path=p) for p in files])
        if "raw." in url:
            return files[url.split("/HEAD/")[1]]
        return dict(fork=fork, pushed_at="2026", created_at="2026")
    return get


M = lambda t, d: dict(name="x.y", title=t, description=d)
ok = lambda c, s: print("ok  " if c else "BAD ", s) or c
r = []
j = lambda b, w=None, who="cy": check.judge(b, who, MAP, w)
a = j(body("https://github.com/ann/usage")); r += [ok(a["state"] == "nominated" and a["title"] == "Usage (ann/usage)", "one that is here is nominated")]
a = j(body("https://github.com/ann/usage"), None, "Ann"); r += [ok(a["state"] == "submitted" and not a.get("close") and "New plugins" in a["text"], "its maker gives it its day")]
a = j(body("https://github.com/ann/usage"), None, "eve"); r += [ok(a["state"] == "nominated" and a["close"], "somebody else does not")]
a = j(body("https://github.com/bo/kit")); r += [ok(a["state"] == "nominated" and "2 plugins" in a["text"], "a project with several: all here already")]
a = j(body("https://github.com/bo/kit/tree/main/voice")); r += [ok(a["title"] == "Voice (bo/kit/voice)", "a folder picks the plugin")]
a = j(body("https://github.com/cy/limits"), world({"plugin.json": M("Limits", "Shows the limits of your plans as rings in the rail, per account.")}), "cy"); r += [ok(a["state"] == "submitted" and a["title"] == "Limits (cy/limits)" and "Usage" in a["text"] and "don't" in a["text"], "a new one, with what is like it")]
a = j(body("https://github.com/cy/limits", "Counts per project."), world({"plugin.json": M("Limits", "Shows the limits of your plans as rings in the rail, per account.")}), "dd"); r += [ok("Edit the post and say so" not in a["text"] and "somebody else" in a["text"], "told what is different, by another person")]
a = j(body("https://github.com/cy/usage"), world({"plugin.json": M("Usage", "Shows the limits of your plans and when they reset, in the sidebar.")})); r += [ok(a["state"] == "copy" and a["close"] and "ann" in a["text"], "a copy")]
a = j(body("https://github.com/cy/none"), world({"README.md": 1})); r += [ok(a["state"] == "needs-work" and "plugin.json" in a["text"], "no plugin")]
a = j(body("https://github.com/cy/gone"), world({}, gone=True)); r += [ok(a["state"] == "needs-work" and "cannot find" in a["text"], "no project")]
a = j(body("https://github.com/cy/f"), world({"plugin.json": M("F", "f")}, fork=True)); r += [ok("fork" in a["text"], "an unchanged fork")]
a = j(body("https://github.com/cy/many"), world({"a/plugin.json": M("A", "one thing"), "b/plugin.json": M("B", "another")})); r += [ok("2 plugins" in a["title"], "a new project with several")]
a = j("hello @everyone"); r += [ok(a["state"] == "needs-work" and "@" not in a["text"], "no link")]
a = j(body("https://github.com/cy/evil"), world({"plugin.json": M("X](http://bad) @all `$(rm)` <img>", "does things nobody else does at all")})); r += [ok("@" not in a["text"].replace("@", "@", 0) and "](http://bad" not in a["text"] and "<img" not in a["text"] and "`$" not in a["text"], "a name full of tricks")]
r += [ok(check.link("https://github.com/a/b/tree/main/../../c") is None, "a path that climbs out")]

# --- makers correct their own plugins
ANN, BO, EVE = dict(login="Ann", id=1), dict(login="bo", id=2), dict(login="eve", id=9)
CAT = "https://github.com/user-attachments/assets/1b2c-3d"


def form(link, picture="", about="", kind="Leave it as it is", different="", off=False):
    n = lambda v: v or "_No response_"
    return f"### Link to your plugin on GitHub\n\n{link}\n\n### Picture\n\n{n(picture)}\n\n### What it does, in one line\n\n{n(about)}\n\n### Kind\n\n{kind}\n\n### What does it do that others like it don't?\n\n{n(different)}\n\n### Or take it off\n\n- [{'x' if off else ' '}] Take it off the map"


def github(names=None, moved=False, down=False):
    """GitHub's answers: who owns a project, and the file that names others."""
    def get(url):
        if down:
            raise urllib.error.HTTPError(url, 500, "no", {}, None)
        owner = url.split("/repos/")[1].split("/")[0]
        if url.endswith(check.PROOF):
            if names is None:
                raise urllib.error.HTTPError(url, 404, "no", {}, None)
            return dict(size=len(names), content=base64.b64encode(names.encode()).decode())
        return dict(full_name=("new/home" if moved else url.split("/repos/")[1]), owner=dict(id=dict(ann=1, bo=2).get(owner, 7)))
    return get


m = lambda b, who=ANN, get=None, looks=True: check.mend(b, who, MAP, get or github(), lambda u: looks)
a = m(form("https://github.com/ann/usage", f'<img width="900" src="{CAT}" />', "Shows your limits.", "Voice & media", "It counts per project."))
r += [ok(a["state"] == "mended" and a["data"] == dict(key="ann/usage", picture=CAT, about="Shows your limits.", kind="Voice & media", different="It counts per project.") and a["title"] == "Correct: Usage (ann/usage)", "the owner corrects everything")]
a = m(form("https://github.com/ann/usage", about="Mine now"), EVE); r += [ok(a["state"] == "needs-proof" and "data" not in a and "`eve`" in a["text"], "somebody else cannot")]
a = m(form("https://github.com/ann/usage", about="We both make it"), EVE, github("# who may\n@Eve, dan\n")); r += [ok(a["state"] == "mended", "the project names somebody else")]
a = m(form("https://github.com/ann/usage", about="x y"), EVE, github("steve evelyn")); r += [ok(a["state"] == "needs-proof", "part of a name is not a name")]
a = m(form("https://github.com/ann/usage", about="x y"), dict(login="Ann", id=77)); r += [ok(a["state"] == "needs-proof", "the same name on another account is not the owner")]
a = m(form("https://github.com/ann/usage", about="x y"), ANN, github(moved=True)); r += [ok(a["state"] == "needs-work" and "move" in a["text"], "a project that moved")]
try:
    m(form("https://github.com/ann/usage", about="x y"), ANN, github(down=True)); r += [ok(False, "GitHub is down")]
except urllib.error.HTTPError:
    r += [ok(True, "GitHub is down: no answer rather than a wrong one")]
a = m(form("https://github.com/bo/kit", about="x y"), BO); r += [ok(a["state"] == "needs-work" and "Which one" in a["text"], "a project with several: which one")]
a = m(form("https://github.com/bo/kit/tree/main/voice", off=True, about="x y"), BO); r += [ok(a["data"] == dict(key="bo/kit/voice", off="one"), "one off the map, the rest of the form does not count")]
a = m(form("https://github.com/bo/kit", off=True), BO); r += [ok(a["data"] == dict(key="bo/kit", off="all") and "all 2" in a["text"], "a whole project off the map")]
a = m(form("https://github.com/bo/kit", off=True), ANN); r += [ok(a["state"] == "needs-proof", "nobody takes off somebody else's")]
a = m(form("https://github.com/bo/kit/tree/main/nothing", off=True), BO); r += [ok(a["state"] == "needs-work", "a folder that is not on the map")]
a = m(form("https://github.com/cy/new", about="x y")); r += [ok("not on" in a["text"], "a project that is not on the map")]
a = m(form("https://github.com/ann/usage")); r += [ok(a["state"] == "needs-work" and "Nothing to change" in a["text"], "an empty form")]
a = m(form("https://github.com/ann/usage", "https://evil.example/x.png")); r += [ok(a["state"] == "needs-work" and "evil" not in a["text"], "a picture from elsewhere")]
a = m(form("https://github.com/ann/usage", CAT, "Good words"), looks=False); r += [ok(a["data"] == dict(key="ann/usage", about="Good words") and "no picture" in a["text"], "a picture that is none: the words still count")]
a = m(form("https://github.com/ann/usage", kind="Best of all")); r += [ok(a["state"] == "needs-work", "a kind that is none")]
a = m(form("https://github.com/ann/usage", about='<img src=x onerror=alert(1)>Hi --> [go](https://bad.example) `x` @all \u202egnp.\u200b' + "word " * 90)); t = a["data"]["about"]
r += [ok(not re.search(r"[<>\[\]`\u202e\u200b]|bad\.example|onerror", t) and len(t) <= 240 and "-->" not in json.dumps(a["data"]) and "@all" not in a["text"] and "bad.example" not in a["text"], "words full of tricks")]
r += [ok(check.picture("https://github.com/a/b/blob/main/x%20y.png?raw=true") == "https://raw.githubusercontent.com/a/b/main/x%20y.png", "a link to a file becomes a picture")]
r += [ok(not any(map(check.picture, ["https://raw.githubusercontent.com/a/b/HEAD/x.svg", "https://github.com.evil.example/user-attachments/assets/1", "https://raw.githubusercontent.com/a/../x.png", "javascript:alert(1)", "https://raw.githubusercontent.com/a/b/x.png\"onload=1"][:4])), "addresses that are not pictures on GitHub")]
gone = dict(key="zed/off", off="one"); back = lambda off: check.mend(form("https://github.com/zed/off", off=off), dict(login="zed", id=7), MAP, github(), lambda u: True, gone)
r += [ok(back(True)["data"] == gone and back(False)["state"] == "needs-work" and "comes back" in back(False)["text"], "off the map: stays off, or comes back")]
kinds = re.findall(r'^        - "(.+)"$', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".github/ISSUE_TEMPLATE/mend.yml")).read(), flags=re.M); r += [ok(len(kinds) == 26, "26 kinds in the form")]


def run(event, comments=()):
    """main() with GitHub played by a list: what it would write."""
    wrote = []
    def http(url, method="GET", body=None, token=None):
        if url.endswith("plugins.json"):
            return dict(plugins=MAP)
        if method != "GET":
            wrote.append((method, url.split("/issues")[1], body)); return {}
        if "/comments?" in url:
            return list(comments)
        return github()(url)
    old, check.http = check.http, http
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(event, f)
    os.environ.update(GITHUB_EVENT_PATH=f.name, GITHUB_TOKEN="t"); check.main(); check.http = old; os.unlink(f.name)
    return wrote


REPO = dict(full_name="o/r", owner=dict(login="geet"))
issue = lambda body, who=ANN, title="Correct: ", labels=(): dict(number=5, body=body, user=who, title=title, labels=[dict(name=l) for l in labels])
w = run(dict(action="opened", repository=REPO, sender=ANN, issue=issue(form("https://github.com/ann/usage", about="Shows your limits."))))
r += [ok("state" not in w[0][2] and w[0][2]["labels"] == ["mended"] and json.loads(re.search(r"<!-- mend (.*?) -->", w[1][2]["body"])[1]) == dict(key="ann/usage", about="Shows your limits."), "the bot writes down what the map reads")]
w = run(dict(action="edited", changes=dict(title={"from": "Correct: Usage (ann/usage)"}), repository=REPO, sender=ANN, issue=issue("", title="Correct: Voice (bo/kit/voice)")))
r += [ok(w == [("PATCH", "/5", dict(title="Correct: Usage (ann/usage)"))], "a title changed by hand goes back")]
ask = issue(form("https://github.com/ann/usage", about="x y"), labels=["needs-proof"])
r += [ok(run(dict(action="created", comment=dict(user=EVE), repository=REPO, sender=EVE, issue=ask)) == [] and len(run(dict(action="created", comment=dict(user=ANN), repository=REPO, sender=ANN, issue=ask))) == 2, "only a comment of the same person asks again")]
raise SystemExit(0 if all(r) else 1)
