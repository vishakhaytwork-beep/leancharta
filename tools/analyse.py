"""Three readings of the histories in data/acts/*.json. Writes data/analysis.json.

lasting      For each Act as enacted, and for each Act or order that changed it: how many words
             it wrote, how much of that is still there today, and when the rest was removed and
             by whom. Measured on characters, so a word cut in two is not counted twice.
offices      Which offices each provision names on each day, for the provisions whose office
             names were ever changed: where a power moved, and when.
time_limits  Every period written into a provision ("one year", "two successive sessions",
             "60 days"), from when to when it stood there, and what changed it.

Mechanical, from the text alone. It says what the words were, not what they meant in practice.
Standard library only.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORD = re.compile(r"\S*[^\W_]\S*")  # a word has a letter or a digit: ". . ." is not words
DOTS = re.compile(r"(?:\.\s*){3,}")
OFFICES = ["Lord Chancellor", "Secretary of State"]
NUM = r"(?:one|two|three|four|five|six|seven|eight|nine|ten|twelve|fourteen|twenty|twenty-one|twenty-eight|thirty|forty|sixty|ninety|\d+)"
PERIOD = re.compile(rf"\b{NUM}\s+(?:successive\s+)?(?:years?|months?|weeks?|days?|sessions?)\b", re.I)
# Text that quotes other laws' periods rather than setting its own: the instructions of an amending
# Act, and the texts of derogations and reservations, which describe the law they derogate from.
NOT_OWN = {("ukpga/Geo6/12-13-14/103", "section-1")}
NOT_OWN_PREFIX = ("schedule-3",)


def words(s: str) -> int:
    return len(WORD.findall(s))


def ink(s: str) -> int:
    """Characters that carry words: the dots a repeal leaves behind are not counted."""
    return len(DOTS.sub("", s))


def load():
    canon = json.loads((ROOT / "data" / "canon.json").read_text())
    for act in canon["acts"]:
        yield json.loads((ROOT / "data" / "acts" / f"{act['id'].replace('/', '-')}.json").read_text())


def start(a: dict) -> str:
    """The day the history starts: enactment, or the first version with text if there is no enacted text."""
    return a.get("base_day", a["enacted"])


def states(enacted_day: str, p: dict):
    """The provision's text after each day's amendments: [(day, text or None, edits that day)]."""
    out, t = [(enacted_day, p["enacted"], [])], p["enacted"]
    for e in p["edits"]:
        if e["op"] == "create":
            t = e["new"]
        elif e["op"] == "omit":
            t = None
        else:
            t = t[:e["pos"]] + e["new"] + t[e["pos"] + len(e["old"]):]
        if out[-1][0] == e["day"]:
            out[-1] = (e["day"], t, out[-1][2] + [e])
        else:
            out.append((e["day"], t, [e]))
    return out


def threads(enacted_day: str, p: dict):
    """Runs of text with who wrote them, when they came, when they went and who removed them."""
    live = [{"w": p["enacted"], "src": "enacted", "b": enacted_day, "d": None, "by": None}] if p["enacted"] else []
    dead = []
    for e in p["edits"]:
        src = e["source"] or e["kind"]
        if e["op"] in ("create", "omit"):
            for x in live:
                x.update(d=e["day"], by=src)
            dead += live
            live = [{"w": e["new"], "src": src, "b": e["day"], "d": None, "by": None}] if e["op"] == "create" else []
            continue
        pos, end, out, c = e["pos"], e["pos"] + len(e["old"]), [], 0
        new = {"w": e["new"], "src": src, "b": e["day"], "d": None, "by": None}
        placed = False
        for x in live:
            a0, n = c, len(x["w"])
            c += n
            i, j = min(n, max(0, pos - a0)), min(n, max(0, end - a0))
            if i:
                out.append({**x, "w": x["w"][:i]})
            if not placed and pos < c:
                out.append(new)
                placed = True
            if j > i:
                dead.append({**x, "w": x["w"][i:j], "d": e["day"], "by": src})
            if j < n:
                out.append({**x, "w": x["w"][j:]})
        if not placed:
            out.append(new)
        live = [x for x in out if x["w"]]
    return live, dead


def lasting(acts):
    """Per Act as enacted, and per Act or order that changed it: words written, share still there,
    when the rest went and who took it out, and how many words of others' text it took out."""
    titles = {sid: s["title"] for d in acts for sid, s in d["sources"].items()}
    kinds = {sid: s["kind"] for d in acts for sid, s in d["sources"].items()}
    src, per_act = {}, []

    def entry(sid):
        return src.setdefault(sid, {"id": sid, "title": titles.get(sid, sid), "kind": kinds.get(sid, "?"),
                                    "first": None, "words": 0, "chars": 0, "kept": 0, "removed": {},
                                    "took_out": 0, "acts": set()})

    for d in acts:
        a = d["act"]
        enacted = still = 0
        for p in d["provisions"]:
            live, dead = threads(start(a), p)
            for x in dead:  # the words each source took out, whoever wrote them
                if x["by"] in titles:
                    entry(x["by"])["took_out"] += words(x["w"])
            for x in live + dead:
                if x["src"] == "enacted":
                    enacted += ink(x["w"])
                    still += ink(x["w"]) if x["d"] is None else 0
                elif x["src"] in titles:
                    s = entry(x["src"])
                    s["chars"] += ink(x["w"])
                    if x["d"] is None:
                        s["kept"] += ink(x["w"])
                    else:
                        key = (x["d"], x["by"])
                        s["removed"][key] = s["removed"].get(key, 0) + ink(x["w"])
            for e in p["edits"]:
                if e["source"] in titles:
                    s = entry(e["source"])
                    s["words"] += words(e["new"])
                    s["first"] = min(s["first"] or e["day"], e["day"])
                    s["acts"].add(a["title"])
        per_act.append({"act": a["id"], "title": a["title"], "enacted": a["enacted"],
                        "base": a.get("base", "enacted"), "base_day": a.get("base_day", a["enacted"]),
                        "words": sum(words(p["enacted"] or "") for p in d["provisions"]),
                        "kept": round(still / enacted, 4) if enacted else 0})
    out = []
    for s in src.values():
        removed = [{"day": day, "by": by, "by_title": titles.get(by, by), "share": round(n / s["chars"], 4)}
                   for (day, by), n in sorted(s["removed"].items()) if n and s["chars"]]
        out.append({"id": s["id"], "title": s["title"], "kind": s["kind"], "first": s["first"], "words": s["words"],
                    "kept": round(s["kept"] / s["chars"], 4) if s["words"] else None, "removed": removed,
                    "took_out": s["took_out"], "acts": sorted(s["acts"])})
    out.sort(key=lambda s: (s["first"], s["id"]))
    return {"acts": per_act, "sources": out}


def offices(acts):
    rows, changes = [], {}
    for d in acts:
        a = d["act"]
        for p in d["provisions"]:
            # a power moving: a short change that takes an office's name out or puts one in (not a
            # whole new section that happens to mention an office, nor a derogation's text)
            touched = [e for e in p["edits"] if e["kind"] != "editorial" and not p["id"].startswith(NOT_OWN_PREFIX)
                       and len(e["old"]) < 80 and len(e["new"]) < 80
                       and any(o in e["old"] or o in e["new"] for o in OFFICES)]
            if not touched:
                continue
            spans = []
            for day, text, _ in states(start(a), p):
                named = [o for o in OFFICES if text and o in text]
                if spans and spans[-1]["offices"] == named and spans[-1]["exists"] == (text is not None):
                    continue
                if spans:
                    spans[-1]["to"] = day
                spans.append({"from": day, "to": None, "offices": named, "exists": text is not None})
            rows.append({"act": a["id"], "act_title": a["title"], "provision": p["id"], "title": p["title"], "spans": spans})
            for e in touched:
                g = changes.setdefault((e["day"], e["source"]), {"day": e["day"], "source": e["source"],
                                                                 "title": d["sources"].get(e["source"], {}).get("title", e["source"]),
                                                                 "provisions": {}})
                q = g["provisions"].setdefault(p["id"], {"from": set(), "to": set()})
                q["from"].update(o for o in OFFICES if o in e["old"])
                q["to"].update(o for o in OFFICES if o in e["new"])
    # each provision's change, as the offices named before and after it
    ch = [{**g, "provisions": [{"id": pid, "from": sorted(q["from"]), "to": sorted(q["to"])} for pid, q in g["provisions"].items()]}
          for g in sorted(changes.values(), key=lambda g: g["day"])]
    return {"offices": OFFICES, "rows": rows, "changes": ch}


def quote(text: str, m) -> str:
    """The clause around a match: back to the line start or a semicolon, on to the line end."""
    a = max(text.rfind("\n", 0, m.start()), text.rfind(";", 0, m.start())) + 1
    b = text.find("\n", m.end())
    b = len(text) if b < 0 else b
    s = text[a:b].strip()
    if len(s) > 240:
        at = m.start() - a
        lo = max(0, at - 110)
        hi = min(len(s), lo + 230)
        if lo:  # start and end on whole words
            lo = s.find(" ", lo) + 1
        if hi < len(s):
            hi = s.rfind(" ", 0, hi)
        s = ("…" if lo else "") + s[lo:hi] + ("…" if hi < len(s) else "")
    return s


def time_limits(acts):
    out = []
    for ai, d in enumerate(acts):
        a = d["act"]
        for pi, p in enumerate(d["provisions"]):
            if (a["id"], p["id"]) in NOT_OWN or p["id"].startswith(NOT_OWN_PREFIX):
                continue
            open_, done = {}, []
            for day, text, eds in states(start(a), p):
                by = next((e["source"] for e in eds if e["kind"] in ("act", "instrument")), None)
                seen = {}
                for m in PERIOD.finditer(text or ""):
                    k = re.sub(r"\s+", " ", m.group(0).lower())
                    seen.setdefault(k, quote(text, m))
                for k in list(open_):
                    if k not in seen:
                        o = open_.pop(k)
                        done.append({**o, "until": day, "until_by": by})
                for k, q in seen.items():
                    if k not in open_:
                        open_[k] = {"phrase": k, "quote": q, "from": day, "from_by": by}
                    else:  # quote the latest words that still hold the period
                        open_[k]["quote"] = q
            done += [{**o, "until": None, "until_by": None} for o in open_.values()]
            for o in done:
                out.append({"act": a["id"], "act_title": a["title"], "provision": p["id"], "title": p["title"],
                            "_order": (ai, pi), **o})
    titles = {sid: s["title"] for d in acts for sid, s in d["sources"].items()}
    for o in out:
        o["from_title"] = titles.get(o["from_by"]) if o["from_by"] else None
        o["until_title"] = titles.get(o["until_by"]) if o["until_by"] else None
    out.sort(key=lambda o: (o["_order"], o["from"]))
    for o in out:
        del o["_order"]
    return out


def main():
    acts = list(load())
    out = {"lasting": lasting(acts), "offices": offices(acts), "time_limits": time_limits(acts)}
    (ROOT / "data" / "analysis.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    L = out["lasting"]
    for a in L["acts"]:
        start_ = "as enacted" if a["base"] == "enacted" else f"on record from {a['base_day']}"
        print(f"{a['title']}: {a['words']} words {start_}, {a['kept']:.0%} of them still there")
    gone = [s for s in L["sources"] if s["kept"] == 0]
    print(f"{len(L['sources'])} Acts and orders changed these Acts; every word written by {len(gone)} of them is gone")
    print(f"{len(out['offices']['rows'])} provisions changed which office they name, on {len(out['offices']['changes'])} occasions")
    print(f"{len(out['time_limits'])} periods written into provisions, {sum(1 for o in out['time_limits'] if o['until'])} of them since removed")


if __name__ == "__main__":
    main()
