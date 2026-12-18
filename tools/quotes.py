"""Check every passage an Act or order put into these Acts against that Act or order's own text.

An amendment that inserts or substitutes words quotes them: 'for "Secretary of State" substitute
"Lord Chancellor"'. So each inserted passage in data/acts/*.json should appear, word for word, in
the text of the Act or order its annotation credits, as first enacted or made. This is a check
between two documents, so it can find what the history alone cannot: a passage credited to the
wrong source, or words in the revised text that the source never wrote.

Texts are compared by letters (as lower case), digits and brackets only, so quotation marks,
dashes and spacing do not count; Lean's `letters` does the same, byte for byte. Passages with
fewer than two words or eight letters are too short to say anything and are only counted.

For each passage found, the lines of the source that hold it are kept as an excerpt, so that
Lean can check the match (tools/gen_lean.py writes Leancharta/Quotations.lean from them).

Writes data/quotes.json. Downloads sources into data/raw/made/, with their sha256 in the manifest.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clml  # noqa: E402
import fetch  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "made"
MIN_LETTERS, MIN_WORDS = 8, 2


def fold(s: str) -> str:
    """Lean's `letters`, on UTF-8 bytes: a-z and digits and brackets kept, A-Z lowered, all else dropped."""
    out = []
    for b in s.encode("utf-8"):
        if 97 <= b <= 122 or 48 <= b <= 57 or b in (40, 41):
            out.append(chr(b))
        elif 65 <= b <= 90:
            out.append(chr(b + 32))
    return "".join(out)


def fold_map(s: str) -> tuple[str, list[int]]:
    """fold(s), and for each kept letter the index of the character of s it came from."""
    out, where = [], []
    for i, ch in enumerate(s):
        f = fold(ch)
        out.append(f)
        where += [i] * len(f)
    return "".join(out), where


def source_text(sid: str, manifest: dict):
    """The source as first enacted or made, falling back to its current text if there is no such version."""
    kind = sid.split("/")[0]
    tries = ["made", "enacted"] if kind.endswith("si") or kind in ("ssi", "wsi", "nisr") else ["enacted", "made"]
    for v in tries + [None]:
        url = f"{fetch.BASE}/{sid}/{v}/data.xml" if v else f"{fetch.BASE}/{sid}/data.xml"
        path = RAW / f"{sid.replace('/', '-')}-{v or 'current'}.xml"
        try:
            fetch.save(manifest, path, url, False)
        except Exception:
            continue
        return clml.load(path), v or "current"
    return None, None


def cited(via: str, pid: str) -> bool:
    """Is the provision pid one that the annotation's "via" (such as "Sch. 16 para. 156") names?
    Annotations cite loosely: "2(1)" for article 2(1) of an order, "Sch." for an order's only Schedule."""
    pid = pid or ""
    for part in re.split(r"[;,]|\band\b", via):
        sch = re.search(r"Sch\.\s*(\d+[A-Z]?)\b", part)
        bare_sch = "Sch." in part and not sch
        para = re.search(r"paras?\.\s*(\d+[A-Z]?)", part)
        unit = re.search(r"\b(ss?|arts?|regs?)\.\s*(\d+[A-Z]?)", part)
        bare = re.match(r"\s*(\d+[A-Z]?)\b", part) if not (sch or para or unit or bare_sch) else None
        if para and (sch and f"schedule-{sch.group(1)}-" in pid or not sch) and re.search(rf"paragraph-{para.group(1)}\b", pid):
            return True
        if bare_sch and not para and pid.startswith("schedule"):
            return True
        if sch and not para and pid.startswith(f"schedule-{sch.group(1)}"):
            return True
        if unit:
            kind = {"s": "section", "ss": "section", "art": "article", "arts": "article", "reg": "regulation", "regs": "regulation"}[unit.group(1)]
            if pid == f"{kind}-{unit.group(2)}":
                return True
        if bare and pid in (f"article-{bare.group(1)}", f"section-{bare.group(1)}", f"regulation-{bare.group(1)}"):
            return True
    return False


def shifts(before: str, new: str, after: str) -> list[str]:
    """The same insertion read at other places. Putting "or the " after "the " is putting "the or "
    ... before it: where the inserted words end as the text before them ends (or begin as the text
    after them begins), the diff could have cut them either way. Returns every such reading."""
    out = [new]
    for k in range(1, len(new) + 1):
        if before.endswith(new[-k:]):
            out.append(new[-k:] + new[:-k])
        if after.startswith(new[:k]):
            out.append(new[k:] + new[:k])
    return out


def parts_of(new: str) -> list[str]:
    """A passage cut at its line breaks, keeping lines long enough to check."""
    return [ln for ln in new.split("\n") if len(fold(ln)) >= MIN_LETTERS]


def find(f: str, provisions: list) -> list:
    """Each provision holding the folded passage f, with where it starts and ends in its text."""
    hits = []
    for q in provisions:
        ft, where = fold_map(q["text"])
        i = ft.find(f)
        if i >= 0:
            hits.append((q, where[i], where[i + len(f) - 1] + 1))
    return hits


def excerpt(text: str, start: int, end: int) -> str:
    """The whole lines of text from the one holding start to the one holding end - 1."""
    a = text.rfind("\n", 0, start) + 1
    b = text.find("\n", end - 1)
    return text[a:len(text) if b < 0 else b]


def text_before(p: dict, n: int) -> str:
    """A provision's text just before its n-th edit."""
    t = p["enacted"]
    for e in p["edits"][:n]:
        t = e["new"] if e["op"] == "create" else None if e["op"] == "omit" else t[:e["pos"]] + e["new"] + t[e["pos"] + len(e["old"]):]
    return t or ""


def main():
    canon = json.loads((ROOT / "data" / "canon.json").read_text())
    mpath = ROOT / "data" / "MANIFEST.json"
    manifest = json.loads(mpath.read_text())
    docs, out, short = {}, [], 0
    try:
        for act in canon["acts"]:
            d = json.loads((ROOT / "data" / "acts" / f"{act['id'].replace('/', '-')}.json").read_text())
            for p in d["provisions"]:
                for n, e in enumerate(p["edits"]):
                    if e["kind"] not in ("act", "instrument") or e["op"] not in ("splice", "create"):
                        continue
                    f = fold(e["new"])
                    if len(f) < MIN_LETTERS or len(re.findall(r"\S*[^\W_]\S*", e["new"])) < MIN_WORDS:
                        short += 1
                        continue
                    sid = e["source"]
                    if sid not in docs:
                        print(f"  reading {sid}")
                        docs[sid] = source_text(sid, manifest)
                    doc, version = docs[sid]
                    rec = {"act": act["id"], "lean": act["lean"], "provision": p["id"], "edit": n, "day": e["day"],
                           "source": sid, "source_title": d["sources"][sid]["title"], "via": e["via"],
                           "passage": e["new"], "version": version}
                    if doc is None:
                        out.append({**rec, "status": "no source text"})
                        continue
                    before = after = ""
                    if e["op"] == "splice" and not e["old"]:  # an insertion: what stood either side of it
                        t = text_before(p, n)
                        before, after = t[:e["pos"]], t[e["pos"]:]
                    readings = shifts(before, e["new"], after) if before or after else [e["new"]]
                    mine = [q for q in doc["provisions"] if cited(e["via"], q["id"])]
                    found = None
                    for where, status in ((mine, "in the cited provision"), (doc["provisions"], "elsewhere in the source")):
                        for r in readings:
                            hits = find(fold(r), where)
                            if hits:
                                q, a, b = hits[0]
                                found = {"status": status, "found_in": q["id"], "parts": [r], "shifted": r != e["new"],
                                         "excerpt": excerpt(q["text"], a, b)}
                                break
                        if found:
                            break
                        ps = parts_of(e["new"])  # words put in at two places of one amendment
                        if status == "in the cited provision" and len(ps) > 1:
                            for q in mine:
                                spans = [find(fold(x), [q]) for x in ps]
                                if all(spans):
                                    lo, hi = min(h[0][1] for h in spans), max(h[0][2] for h in spans)
                                    found = {"status": "in the cited provision, in parts", "found_in": q["id"],
                                             "parts": ps, "shifted": False, "excerpt": excerpt(q["text"], lo, hi)}
                                    break
                        if found:
                            break
                    if found:
                        out.append({**rec, **found})
                    else:
                        out.append({**rec, "status": "not found"})
    finally:
        mpath.write_text(json.dumps(dict(sorted(manifest.items())), indent=1) + "\n")
    (ROOT / "data" / "quotes.json").write_text(json.dumps({"too_short": short, "passages": out}, ensure_ascii=False, indent=1) + "\n")
    by = {}
    for o in out:
        by[o["status"]] = by.get(o["status"], 0) + 1
    print(f"{len(out)} passages checked ({short} too short to check): " + ", ".join(f"{v} {k}" for k, v in by.items()))
    for o in out:
        if o["status"] != "in the cited provision" or o.get("shifted"):
            print(f"  {o['status']}{' (read one place over)' if o.get('shifted') else ''}: {o['lean']} {o['provision']} {o['day']} {o['source_title']} {o['via']} | {o['passage'][:70]!r}"
                  + (f" | found in {o['found_in']}" if o.get("found_in") else ""))


if __name__ == "__main__":
    main()
