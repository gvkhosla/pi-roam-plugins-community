"""python3 test_check.py : the answers to what people may send, without the network."""
import urllib.error
import check

P = lambda name, about, key, stars=0: dict(name=name, about=about, key=key, project="/".join(key.split("/")[:2]), maker=key.split("/")[0], url="https://github.com/" + key, stars=stars)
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
a = j(body("https://github.com/bo/kit")); r += [ok(a["state"] == "needs-work" and "2 plugins" in a["text"], "a project with several: which one?")]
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
full = dict(MAP[0], picture=True, install="x")
r += [ok("Picked" in check.picked("ann/usage", [full]), "a pick"), ok("needs a picture" in check.picked("ann/usage", [dict(full, picture=False)]) and "install" not in check.picked("ann/usage", [dict(full, picture=False)]), "a pick without a picture")]
raise SystemExit(0 if all(r) else 1)
