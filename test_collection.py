"""python3 test_collection.py : what people may send as a collection, without the network."""
import copy, pathlib, tempfile
import collection as C

P = lambda key, about="Does one thing well.", **more: dict(name=key.split("/")[-1], about=about, key=key, project="/".join(key.split("/")[:2]), maker=key.split("/")[0], url="https://github.com/" + key, licence="MIT", fits=True, **more)
MAP = [P("ann/usage"), P("bo/kit/voice"), P("bo/kit/notes"), P("cy/Look"), P("di/phone"), P("ed/board"), {**P("fa/old"), "licence": None, "fits": False}]
WHY = ["Shows what is left of my plan.", "I talk to it while I cook.", "My notes stand beside the chat.", "Everything is calmer to look at."]
good = dict(title="A calm evening", line="What I open after work.", by="gil", plugins=[dict(key=k, why=w) for k, w in zip(("ann/usage", "bo/kit/voice", "bo/kit/notes", "cy/Look"), WHY)])
def but(**k):
    c = copy.deepcopy(good); c.update(k); return c
def row(n, **k):
    c = copy.deepcopy(good); c["plugins"][n].update(k); return c
bad = lambda c, slug="a-calm-evening", others=None, author=None: " ".join(C.judge(slug, c, MAP, others, author)[0])
ok = lambda c, s: print("ok  " if c else "BAD ", s) or c
r = [ok(bad(good) == "", "a good one")]
for what, c, say in (
    ("a plugin that is not there", row(0, key="ann/none"), "not on the map"), ("other capital letters", row(3, key="cy/look"), "written cy/Look"), ("the same twice", row(1, key="ann/usage"), "twice"),
    ("too few", but(plugins=good["plugins"][:3]), "4 to 12"), ("too many", but(plugins=good["plugins"] * 4), "4 to 12"), ("no reason", row(0, why=""), "too short"), ("a long reason", row(0, why="word " * 30), "90 is the most"),
    ("a link", row(0, why="See https://evil.example for more"), "link"), ("a bare address", row(0, why="Better than evil.com by far"), "link"), ("HTML", row(0, why="Nice <img src=x onerror=y> thing"), "HTML"), ("Markdown", but(title="A [calm](x) evening"), "HTML or Markdown"),
    ("somebody called", row(0, why="Thanks to @everyone for this"), "HTML or Markdown"), ("a hidden sign", but(title="A calm\u202e evening"), "hidden"), ("a new line", but(line="What I open\nafter work."), "hidden"), ("shouting", but(line="WHAT I OPEN AFTER EVERY DAY"), "capital"),
    ("a long title", but(title="x" * 49), "48 is the most"), ("the same sentence", row(1, why=WHY[0]), "same sentence"), ("an unknown field", but(script="x"), "not known"), ("not a list", but(plugins="all"), "must be a list"), ("a field too many", row(0, url="x"), "must be a list"),
    ("a picture from elsewhere", but(picture="https://evil.example/a.png"), "picture"), ("no name", but(by="two words"), "GitHub name"), ("a number for a title", but(title=7), "too short"),
    ("only their own", but(by="bo", plugins=[dict(key=k, why=w) for k, w in zip(("bo/kit/voice", "bo/kit/notes", "bo/kit/voice", "ann/usage"), WHY)]), "Half is the most")):
    r += [ok(say in bad(c), what)]
r += [ok(bad(but(by="bo")) == "", "half their own is fine"), ok("by one maker" in bad(but(plugins=[dict(key=k, why=w) for k, w in zip(("bo/kit/voice", "bo/kit/notes", "bo/kit/voice", "bo/kit/notes"), WHY)])), "all by one maker")]
r += [ok("your own GitHub name" in bad(good, author="eve") and bad(good, author="Gil") == "" and bad(but(by=C.OURS), author="gvkhosla") == "", "in somebody else's name")]
r += [ok("file name" in bad(good, slug="../x") and "file name" in bad(good, slug="Calm_Evening"), "a file name that climbs out")]
r += [ok("title already" in bad(good, others={"b": dict(title="a calm evening", plugins=[])}), "the title is taken"), ok("already" in bad(but(title="Mine"), others={"b": good}), "nearly the same plugins"), ok(bad(good, others={"a-calm-evening": good}) == "", "itself is no double")]
r += [ok(bad(but(use="I look at it at nine, and close it at ten.", picture="https://github.com/user-attachments/assets/7eae52fe-259e-4255-a099-3b51be1c914c")) == "", "a setup with words and a picture")]
n = C.judge("x-y", row(0, key="fa/old"), MAP)[1]; r += [ok("no licence" in " ".join(n) and "another Pi Roam" in " ".join(n), "good to know")]

form = lambda plugins, name="A calm evening", use="_No response_", pic="_No response_": f"### Name of the collection\n\n{name}\n\n### In one line\n\nWhat I open after work.\n\n### The plugins\n\n{plugins}\n\n### How do you use it?\n\n{use}\n\n### A picture of your Pi Roam\n\n{pic}"
lines = "https://github.com/ann/usage Shows what is left of my plan.\n- https://github.com/bo/kit/tree/main/voice: I talk to it while I cook.\n3. bo/kit/notes - My notes stand beside the chat.\r\nhttps://khosla.dev/pi-roam-plugins?plugin=cy/look  Everything is calmer to look at.\n"
a = C.answer(form(lines), "gil", MAP, {}); r += [ok(a["state"] == "ready" and a["slug"] == "a-calm-evening" and a["collection"] == good, "a post becomes the same file")]
a = C.answer(form(lines, use="Every evening.\nReally.", pic='<img width="9" src="https://github.com/user-attachments/assets/7eae52fe-259e-4255-a099-3b51be1c914c" />'), "gil", MAP, {}); r += [ok(a["state"] == "ready" and a["collection"]["use"] == "Every evening. Really." and a["collection"]["picture"].endswith("914c"), "a post with a picture")]
a = C.answer(form("https://github.com/bo/kit Two of them in one"), "gil", MAP, {}); r += [ok(a["state"] == "needs-work" and "holds 2 plugins" in a["text"], "which plugin of a project?")]
a = C.answer(form("@everyone <b>x</b> ![](http://x) `$(rm)`\n" + lines, name="../../etc"), "eve", MAP, {}); r += [ok(a["state"] == "needs-work" and "/" not in a["slug"] and "@everyone" not in a["text"] and "<b>" not in a["text"] and "$(" not in a["text"], "a post full of tricks")]
a = C.answer(form(lines), "gil", MAP, {"a-calm-evening": dict(title="Other", plugins=[])}); r += [ok("almost this name" in a["text"], "the name is taken")]
r += [ok(C.is_post(form("x")) and not C.is_post("### Link to the plugin on GitHub\n\nx"), "the two forms are told apart")]
with tempfile.TemporaryDirectory() as d:
    d = pathlib.Path(d); (d / "a.json").write_text("{,}"); (d / "b.sh").write_text("x"); (d / "c.json").symlink_to("/etc/hosts"); l = C.load(d); r += [ok(all(isinstance(v, str) for v in l.values()) and len(l) == 3, "broken, foreign and linked files")]
import json, re; guide = json.loads(re.search(r"```json\n(.*?)```", pathlib.Path("COLLECTIONS.md").read_text(), re.S)[1]); r += [ok(C.judge("from-your-phone", {**guide, "by": "gil"}, [P(p["key"]) for p in guide["plugins"]])[0] == [], "the example in the guide")]
here = C.load("collections"); r += [ok(len(here) >= 8 and all(isinstance(c, dict) for c in here.values()), f"{len(here)} collections can be read")]
raise SystemExit(0 if all(r) else 1)
