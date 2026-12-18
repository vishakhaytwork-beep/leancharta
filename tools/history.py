"""Build every provision's history from the versions tools/fetch.py downloaded.

For each provision, take its text as enacted and in every later version. Where two
versions differ, the difference is cut into edits (find these exact words at this place,
put those words there). Each edit is traced to the Act or order that made it through the
annotation legislation.gov.uk attaches to the changed words. An edit with no annotation is
kept, marked "unexplained", and listed in data/unexplained.json for a person to look at.

The edits are then replayed from the enacted text. If any provision does not come out
exactly as printed today, the script stops: the history is wrong, not the law.

Writes data/acts/<act>.json and data/unexplained.json.
"""
import difflib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clml  # noqa: E402
import fetch  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "acts"

INSTRUMENT_CLASSES = ("StatutoryInstrument", "StatutoryRule", "Order", "Regulation")


MANIFEST: dict = {}


def enactment(sid: str) -> int | None:
    """The day an Act received Royal Assent, or an order was made, from its own metadata.
    Used only when an annotation gives no date, as most written before 1991 do not."""
    try:
        body = fetch.save(MANIFEST, RAW / "sources" / f"{sid.replace('/', '-')}.xml", f"{fetch.BASE}/{sid}/data.xml", False)
    except Exception:  # an id legislation.gov.uk cannot resolve to one document: no date from it
        return None
    m = re.search(rb'<ukm:(?:EnactmentDate|Made) Date="(\d{4})-(\d{2})-(\d{2})"', body)
    return int(b"".join(m.groups())) if m else None


def title_of(sid: str, given: str) -> str:
    """An annotation sometimes cites an Act or order only by number ("S.I. 2001/3500", "2002 c. 26").
    Then its own metadata gives the title."""
    if not re.match(r"^(S\.\s?I\.|S\.R\.|\d{4} c\.)", given or ""):
        return given
    try:
        body = fetch.save(MANIFEST, RAW / "sources" / f"{sid.replace('/', '-')}.xml", f"{fetch.BASE}/{sid}/data.xml", False)
    except Exception:
        return given
    m = re.search(rb"<dc:title>([^<]+)</dc:title>", body)
    return m.group(1).decode("utf-8").strip() if m else given


def when(c, lo: int, hi: int) -> int:
    """The day an edit is dated: the annotation's own date in the window (lo, hi]; failing that,
    the day its source was enacted, if that falls in the window; failing that, hi."""
    if c and c["day"] and lo < c["day"] <= hi:
        return c["day"]
    if c and not c["days"]:
        e = enactment(c["source"]["id"])
        if e and lo < e <= hi:
            return e
    return hi


def kind_of(cls: str) -> str:
    return "instrument" if any(k in cls for k in INSTRUMENT_CLASSES) else "act"


def iso(day: int) -> str:
    s = str(day)
    return f"{s[:4]}-{s[4:6]}-{s[6:]}"


def num(date: str) -> int:
    return int(date.replace("-", ""))


TOKEN = re.compile(r"\w+|\s+|[^\w\s]")


def hunks(a: str, b: str) -> list[tuple[int, int, int, int]]:
    """Where a and b differ, by words, as (a0, a1, b0, b1) character ranges."""
    ta, tb = TOKEN.findall(a), TOKEN.findall(b)
    oa = [0]
    for t in ta:
        oa.append(oa[-1] + len(t))
    ob = [0]
    for t in tb:
        ob.append(ob[-1] + len(t))
    ops = difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes()
    out = []
    for op, i1, i2, j1, j2 in ops:
        if op == "equal":
            continue
        # join to the last hunk if only spaces stand between them
        if out and all(t.isspace() for t in ta[out[-1][1]:i1]) and ta[out[-1][1]:i1] == tb[out[-1][3]:j1]:
            out[-1] = (out[-1][0], i2, out[-1][2], j2)
        else:
            out.append((i1, i2, j1, j2))
    return [(oa[i1], oa[i2], ob[j1], ob[j2]) for i1, i2, j1, j2 in out]


def blame(text, spans, notes, b0, b1, lo, hi, cosmetic=False):
    """The textual annotation that explains the new words text[b0:b1], made in the window (lo, hi].

    Looked for in rings, closest first, taking only annotations dated in the window: one on the
    words themselves (or on the spot where words were cut); one on the same line, such as a
    "repealed" note on the number of a subsection; and, only if exactly one Act or order changed
    this provision in the window, that one. Failing all three, an annotation on the words
    themselves with a date outside the window (settle() lists those), unless the change is only
    typesetting: then nothing, and the edit is editorial."""
    def textual(tier):
        out = []
        for s in tier:
            c = notes.get(s[2])
            if c and c["type"] == "F" and c["source"]:
                out.append(c)
        return out

    def within(cs):
        """Those made in the window, each dated by the day it falls in it (an annotation may give two:
        "28.3.2009 for specified purposes and 31.10.2009 otherwise")."""
        out = []
        for c in cs:
            ds = [d for d in c["days"] if lo < d <= hi]
            if ds:
                out.append({**c, "day": max(ds)})
        return out

    latest = lambda cs: max(cs, key=lambda c: c["day"] or 0)
    def touches(s):
        if s[0] == s[1]:  # a marker: on the spot, or inside the new words
            return b0 - 1 <= s[0] <= b1 + 1
        return (s[0] < b1 and s[1] > b0) if b1 > b0 else (s[0] <= b0 + 1 and s[1] >= b0 - 1)

    on = textual([s for s in spans if touches(s)])
    if within(on):
        return latest(within(on))
    ls = text.rfind("\n", 0, b0) + 1
    le = text.find("\n", b1)
    le = len(text) if le < 0 else le
    line = within(textual([s for s in spans if ls <= s[0] <= le]))
    if line:
        return latest(line)
    anywhere = within(textual(spans))
    if len({c["source"]["id"] for c in anywhere}) == 1:
        return latest(anywhere)
    # an undated annotation (most written before 1991) on the words themselves is dated by when()
    undated = [c for c in on if not c["days"]]
    if undated:
        return undated[-1]
    if on and not cosmetic:
        return latest(on)
    return None


def named(uid: str, notes: dict, lo: int, hi: int):
    """For a provision that came or went whole: an annotation of the version, made in the window,
    that names it ("S. 2 repealed", "Ss. 1-3 omitted") or the whole Act ("Act repealed"), if
    exactly one Act or order made such annotations."""
    m = re.fullmatch(r"section-(\d+[A-Z]*)", uid)
    pats = [r"^Act (repealed|omitted)", r"^Whole Act"]
    if m:
        n = re.escape(m.group(1))
        pats += [rf"^S\. {n}\b", rf"^Ss\. [^(]*\b{n}\b"]
    if uid == "preamble":
        pats.append(r"^Preamble")
    hits = []
    for c in notes.values():
        if c["type"] != "F" or not c["source"]:
            continue
        ds = [d for d in c["days"] if lo < d <= hi]
        if ds and any(re.search(p, c["text"]) for p in pats):
            hits.append({**c, "day": max(ds)})
    if len({h["source"]["id"] for h in hits}) == 1:
        return max(hits, key=lambda h: h["day"])
    return None


def fold(s: str) -> str:
    """Letters, digits and brackets only: what is left when typesetting is set aside."""
    return re.sub(r"[^a-z0-9()]", "", s.lower())


def history(versions: list[tuple[int, dict]], uid: str, sources: dict, stats: dict) -> tuple[str | None, list]:
    """versions: [(day, parsed version)], enacted first. Returns (enacted text, edits)."""
    def get(v):
        for p in v["provisions"]:
            if p["id"] == uid:
                return p
        return None

    first = get(versions[0][1])
    prev, prev_day = (first["text"] if first else None), versions[0][0]
    edits = []
    for day, v in versions[1:]:
        p = get(v)
        cur = p["text"] if p else None
        if cur == prev:
            prev_day = day
            continue
        notes = v["commentaries"]
        made = []  # (day, a0, a1, new, note)
        if prev is None or cur is None:
            spans = p["spans"] if p else []
            c = blame(cur or "", spans, notes, 0, len(cur or ""), prev_day, day) if p else None
            if c is None:
                c = named(uid, notes, prev_day, day)
            d = when(c, prev_day, day)
            op = "create" if prev is None else "omit"
            edits.append(edit(d, op, 0, "", cur or "", c, sources, stats) | {"_seen": day, "_ann": c["days"] if c else []})
        else:
            for a0, a1, b0, b1 in hunks(prev, cur):
                c = blame(cur, p["spans"], notes, b0, b1, prev_day, day, fold(prev[a0:a1]) == fold(cur[b0:b1]))
                gone = c is None and not fold(cur[b0:b1]) and fold(prev[a0:a1])
                if gone:  # words removed, perhaps with the whole section or Act: "Act repealed (...)"
                    c = named(uid, notes, 0, day)
                    if c:
                        c = {**c, "days": []}  # the version's day stands: the words lasted until then
                d = when(c, prev_day, day)
                if c and c["day"] and not (prev_day < c["day"] <= day):
                    stats["outside_window"] += 1
                made.append((d, a0, a1, cur[b0:b1], c))
            # apply in date order; earlier cuts shift what lies to their right
            made.sort(key=lambda m: (m[0], m[1]))
            text, shifts = prev, []
            for d, a0, a1, new, c in made:
                pos = a0 + sum(delta for at, delta in shifts if at < a0)  # hunks never overlap
                old = prev[a0:a1]
                assert text[pos:pos + len(old)] == old, (uid, day)
                text = text[:pos] + new + text[pos + len(old):]
                shifts.append((a0, len(new) - len(old)))
                edits.append(edit(d, "splice", pos, old, new, c, sources, stats) | {"_seen": day, "_ann": c["days"] if c else []})
            assert text == cur, (uid, day)
        prev, prev_day = cur, day
    return (first["text"] if first else None), edits


def settle(edits: list, uid: str, act: str, out: list) -> None:
    """Where an official version shows words before the day their own annotation gives (a version of
    text not yet in force can already carry later amendments), date the edit by the annotation if
    that keeps the provision's edits in order, and list it either way."""
    for i, e in enumerate(edits):
        seen, ann = e.pop("_seen"), e.pop("_ann")
        day = num(e["day"])
        if not ann or any(a == day for a in ann):
            continue
        later = [a for a in ann if a > day]
        if not later:
            # the version shows the change after the annotation's date: the words lasted until the
            # version (as a repeal saved for a time does), so the version's day stands
            continue
        lo = num(edits[i - 1]["day"]) if i else 0
        hi = min((num(x["day"]) for x in edits[i + 1:]), default=99991231)
        best = min(later)
        moved = lo <= best <= hi
        if moved:
            e["day"] = iso(best)
        out.append({"act": act, "provision": uid, "version": iso(seen), "annotation": iso(best),
                    "dated": e["day"], "op": e["op"], "words": (e["new"] or e["old"])[:160], "note": e["note"]})


def edit(day, op, pos, old, new, c, sources, stats):
    """One edit. Its kind says what explains it: an Act, an instrument (an order made under an
    Act), "editorial" (no annotation, and only spacing, quotation marks or punctuation differ),
    or "unexplained" (no annotation, and words differ)."""
    e = {"day": iso(day), "op": op, "pos": pos, "old": old, "new": new}
    if c:
        s = c["source"]
        kind = kind_of(s["class"])
        if s["id"] not in sources:
            sources[s["id"]] = {"title": title_of(s["id"], s["title"]), "class": s["class"], "year": s["year"], "kind": kind}
        e.update(kind=kind, source=s["id"], via=c["via"], note=c["text"])
    elif op == "splice" and fold(old) == fold(new):
        e.update(kind="editorial", source=None, via="", note="")
    else:
        e.update(kind="unexplained", source=None, via="", note="")
    stats[e["kind"]] = stats.get(e["kind"], 0) + 1
    return e


def replay(enacted, edits):
    t, last = enacted, ""
    for e in edits:
        assert e["day"] >= last, "edits out of order"
        last = e["day"]
        if e["op"] == "create":
            assert t is None
            t = e["new"]
        elif e["op"] == "omit":
            assert t is not None
            t = None
        else:
            assert t[e["pos"]:e["pos"] + len(e["old"])] == e["old"]
            t = t[:e["pos"]] + e["new"] + t[e["pos"] + len(e["old"]):]
    return t


def align(a: dict, b: dict) -> list:
    """Two prints may label the same words differently: the text as enacted of an old Act can put its
    declarations in the body where the revised text calls them a preamble, or leave section I
    unnumbered. Rename provisions of version a that b does not have to b's names for them, pairing
    them by how alike their words are (at least 60%, best pairs first). Returns the renamings."""
    have_b = {p["id"] for p in b["provisions"]}
    have_a = {p["id"] for p in a["provisions"]}
    lone_a = [p for p in a["provisions"] if p["id"] not in have_b]
    lone_b = [p for p in b["provisions"] if p["id"] not in have_a]
    words = lambda t: re.findall(r"\w+", t.lower())
    scored = []
    for pa in lone_a:
        for pb in lone_b:
            r = difflib.SequenceMatcher(None, words(pa["text"]), words(pb["text"]), autojunk=False).ratio()
            if r >= 0.6:
                scored.append((r, pa["id"], pb["id"]))
    done, out = set(), []
    for r, ia, ib in sorted(scored, reverse=True):
        if ia in done or ib in done:
            continue
        done |= {ia, ib}
        for p in a["provisions"]:
            if p["id"] == ia:
                p["id"] = ib
        out.append((ia, ib, round(r, 2)))
    return out


def main():
    canon = json.loads((ROOT / "data" / "canon.json").read_text())
    mpath = ROOT / "data" / "MANIFEST.json"
    MANIFEST.update(json.loads(mpath.read_text()))
    OUT.mkdir(parents=True, exist_ok=True)
    unexplained, mismatched = [], []
    for act in canon["acts"]:
        d = RAW / act["id"].replace("/", "-")
        enacted = clml.load(d / "enacted.xml")
        current = clml.load(d / "current.xml")
        dated = sorted(p.stem for p in d.glob("????-??-??.xml"))
        start = num(enacted["meta"]["enacted"] or current["meta"]["enacted"] or act["royal_assent"])
        later = [(num(v), clml.load(d / f"{v}.xml", v)) for v in dated]
        base = "enacted"
        if not any(p["text"] for p in enacted["provisions"]):
            # no text of the Act as enacted (legislation.gov.uk has only an image of it): the history
            # starts from its first version with text, and claims nothing before that
            versions, base = later, "first revised version"
        else:
            renamed = align(enacted, later[0][1]) if later else []
            for ia, ib, r in renamed:
                print(f"  {act['lean']}: the enacted text's {ia} is the revised text's {ib} ({r:.0%} alike)")
            versions = [(start, enacted)] + later
        today = versions[-1][1]
        # every provision ever seen, in today's order, then the ones since removed
        order = [p["id"] for p in today["provisions"]]
        for _, v in versions:
            for p in v["provisions"]:
                if p["id"] not in order:
                    order.append(p["id"])
        sources, stats = {}, {"act": 0, "instrument": 0, "editorial": 0, "unexplained": 0, "outside_window": 0}
        provs = []
        for uid in order:
            first, edits = history(versions, uid, sources, stats)
            settle(edits, uid, act["id"], mismatched)
            last = next((p for p in today["provisions"] if p["id"] == uid), None)
            title = last["title"] if last else next(p["title"] for _, v in reversed(versions) for p in v["provisions"] if p["id"] == uid)
            now = last["text"] if last else None
            assert replay(first, edits) == now, f"{uid} does not replay"
            provs.append({"id": uid, "title": title, "enacted": first, "today": now, "edits": edits})
            for e in edits:
                if e["kind"] == "unexplained":
                    unexplained.append({"act": act["id"], "provision": uid, **{k: e[k] for k in ("day", "op", "old", "new")}})
        out = {
            "act": {"id": act["id"], "lean": act["lean"], "title": act["title"], "enacted": iso(start),
                    "base": base, "base_day": iso(versions[0][0]),
                    "versions": [iso(x) for x, _ in versions[1:]], "today": iso(versions[-1][0])},
            "sources": dict(sorted(sources.items())),
            "provisions": provs,
        }
        (OUT / f"{act['id'].replace('/', '-')}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
        changed = sum(1 for p in provs if p["edits"])
        total = sum(len(p["edits"]) for p in provs)
        print(f"{act['title']}: {len(provs)} provisions, {changed} changed, {total} edits: "
              f"{stats['act']} by Acts, {stats['instrument']} by orders ({len(sources)} sources), "
              f"{stats['editorial']} editorial, {stats['unexplained']} unexplained. "
              f"{stats['outside_window']} annotation dates fall outside their version window. All replay.")
    (ROOT / "data" / "unexplained.json").write_text(json.dumps(unexplained, ensure_ascii=False, indent=1) + "\n")
    mpath.write_text(json.dumps(dict(sorted(MANIFEST.items())), indent=1) + "\n")
    (ROOT / "data" / "mismatched_dates.json").write_text(json.dumps(mismatched, ensure_ascii=False, indent=1) + "\n")
    print(f"{len(mismatched)} changes appear in the official versions on a different day from their own annotation: data/mismatched_dates.json")


if __name__ == "__main__":
    main()
