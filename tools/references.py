"""Find the references these Acts make, and check that what they point at is still there.

internal   "section 14(1)(a)", "subsection (4)", "Schedule 3": checked against the same Act's text
           as it stands today. A reference fails if the section, subsection or Schedule is gone
           (absent, or reduced to the dots a repeal leaves).
external   "the Army Act 1955": the Act is looked up on legislation.gov.uk, which marks the title
           of an Act repealed as a whole "(repealed)". A reference to such an Act is listed.

Only text in force today is read. A failed reference is a place for a person to look, not a
mistake: an Act may mention a repealed Act on purpose, as the Act that repealed it does.

Writes data/references.json. Lookups are cached in data/raw/lookups/ and the manifest.
"""
import json
import re
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "lookups"
DOTS = re.compile(r"^[\s.…]*$")
NUM = r"\d+[A-Z]*"
SECTION = re.compile(rf"\bsections? ({NUM})((?:\(\w+\))*)(?! of the| of that| of this Act)(?!\w)")
SUBSECTION = re.compile(rf"\bsubsections? \((\d+[A-Z]*)\)(?! of section)")
SCHEDULE = re.compile(rf"\bSchedule ({NUM})\b(?! to the| to that)")
ACT = re.compile(r"\b(?:the )?((?:[A-Z][\w'’()-]*(?: (?:and|of|the|for|in|on|to|with|by|[A-Z(][\w'’(),-]*))*) Act,? (?:1[5-9]\d\d|20\d\d))\b")


def live(text) -> bool:
    return text is not None and not DOTS.match(text)


def parts(text: str) -> dict:
    """The numbered subsections of a section's text and the lines under each: {"1": "...", "1A": ...}."""
    out, cur = {}, None
    for line in (text or "").split("\n"):
        m = re.match(rf"\(([A-Z]?{NUM})\) ", line)  # (1), (1A), and (A1) for a subsection put before (1)
        if m:
            cur = m.group(1)
            out[cur] = line[m.end():]
        elif cur:
            out[cur] += "\n" + line
    return out


ELSEWHERE = re.compile(r"\b(?:of|to|in),? (?:the|that)\b[^;\n]{0,90}?\b(?:Act|Order|Regulations|Measure|Treaty|Convention|Protocol|Agreement|Rules)\b")
AMENDING = re.compile(r"\b(?:is|are) (?:amended|repealed|revoked) as follows\b|\b(?:omit|insert|substitute|for)\b “|\bomit\b|\b(?:insert|substitute)\b(?:—|-|:)", re.I)


def elsewhere(text: str, m) -> bool:
    """Does the rest of the clause say the section is another law's: "section 109(4) of the
    Constitutional Reform Act 2005", "section 2(2) of, or paragraph 1A of Schedule 2 to, the
    European Communities Act 1972", "of that Act"?"""
    tail = text[m.end():m.end() + 140]
    tail = re.split(r";|\n", tail)[0]
    return bool(ELSEWHERE.match(tail.lstrip(" ,(0-9A-Za-z)").rjust(0)) or ELSEWHERE.search(tail[:120]))


def internal(d: dict) -> list:
    today = {p["id"]: p["today"] for p in d["provisions"]}
    out = []

    def target(sec, sub):
        t = today.get(f"section-{sec}")
        if not live(t):
            return "section gone" if f"section-{sec}" in today else "no such section"
        if sub:
            first = re.match(r"\((\w+)\)", sub).group(1)
            ps = parts(t)
            if ps and first not in ps:
                return "no such subsection"
            if ps and not live(ps.get(first)):
                return "subsection gone"
        return None

    for p in d["provisions"]:
        t = p["today"]
        if not live(t) or AMENDING.search(t):  # an amending provision names the sections of the Act it amends
            continue
        own = re.fullmatch(r"section-(\w+)", p["id"])
        for m in SECTION.finditer(t):
            if elsewhere(t, m):
                continue
            why = target(m.group(1), m.group(2))
            out.append({"from": p["id"], "words": m.group(0), "to": f"section-{m.group(1)}{m.group(2)}", "fails": why,
                        "quote": context(t, m)})
        if own:
            for m in SUBSECTION.finditer(t):
                why = target(own.group(1), f"({m.group(1)})")
                out.append({"from": p["id"], "words": m.group(0), "to": f"section-{own.group(1)}({m.group(1)})", "fails": why,
                            "quote": context(t, m)})
        for m in SCHEDULE.finditer(t):
            if elsewhere(t, m):
                continue
            ids = [k for k in today if k.startswith(f"schedule-{m.group(1)}-") or k == f"schedule-{m.group(1)}"]
            why = None if any(live(today[k]) for k in ids) else ("schedule gone" if ids else "no such schedule")
            out.append({"from": p["id"], "words": m.group(0), "to": f"schedule-{m.group(1)}", "fails": why, "quote": context(t, m)})
    return out


def context(text: str, m) -> str:
    a = max(text.rfind("\n", 0, m.start()) + 1, m.start() - 120)
    b = min(len(text), m.end() + 120)
    e = text.find("\n", m.end())
    b = b if e < 0 else min(b, e)
    return ("…" if a > 0 and text[a - 1] != "\n" else "") + text[a:b] + ("…" if b < len(text) and text[b] != "\n" else "")


def lookup(title: str, manifest: dict) -> dict:
    """legislation.gov.uk's record of an Act by its short title: its id, and whether it is repealed."""
    name, year = re.match(r"(.+?),? (\d{4})$", title).groups()
    q = urllib.parse.urlencode({"title": name})
    path = RAW / (re.sub(r"[^\w]+", "-", title).strip("-") + ".feed")
    try:  # the Acts of that year whose titles match; the year in the path is the one that filters
        body = fetch.save(manifest, path, f"{fetch.BASE}/primary/{year}/data.feed?{q}", False).decode("utf-8")
    except Exception as e:
        return {"title": title, "status": f"lookup failed: {e}"}
    best = None
    for entry in re.findall(r"<entry>(.*?)</entry>", body, re.S):
        t = re.search(r"<title>([^<]+)</title>", entry)
        i = re.search(r'<id>http://www.legislation.gov.uk/id/([^<]+)</id>', entry)
        if not t or not i:
            continue
        clean = re.sub(r"\s*\(repealed\)\s*$", "", t.group(1)).strip()
        if norm(clean) == norm(title):
            best = {"title": title, "id": i.group(1), "repealed": t.group(1).strip().endswith("(repealed)"), "status": "found"}
            break
    return best or {"title": title, "status": "not found"}


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower().replace("[", "").replace("]", ""))


def external(d: dict, manifest: dict, cache: dict) -> list:
    out = []
    for p in d["provisions"]:
        t = p["today"]
        if not live(t):
            continue
        for m in ACT.finditer(t):
            title = re.sub(r"^(?:the|The) ", "", m.group(1)).replace(",", "")
            if norm(title) == norm(d["act"]["title"]):
                continue
            if title not in cache:
                cache[title] = lookup(title, manifest)
            r = cache[title]
            q = context(t, m)
            a0 = t.rfind("\n", 0, m.start()) + 1
            b0 = t.find("\n", m.end())
            clause = t[a0:len(t) if b0 < 0 else b0]  # the whole line, and whether the provision amends another law
            on_purpose = bool(AMENDING.search(t) or re.search(
                r"repeal|revok|ceases? to have effect|continues? to have effect|saving|as it had effect|immediately before|"
                r"the whole Act|extent of repeal|was made under|made under section|by virtue of section", clause, re.I))
            out.append({"from": p["id"], "words": m.group(1), "act": title, "id": r.get("id"), "status": r["status"],
                        "repealed": r.get("repealed"), "about_its_repeal": on_purpose if r.get("repealed") else None, "quote": q})
    return out


def main():
    canon = json.loads((ROOT / "data" / "canon.json").read_text())
    mpath = ROOT / "data" / "MANIFEST.json"
    manifest = json.loads(mpath.read_text())
    out, cache = [], {}
    try:
        for act in canon["acts"]:
            d = json.loads((ROOT / "data" / "acts" / f"{act['id'].replace('/', '-')}.json").read_text())
            i, e = internal(d), external(d, manifest, cache)
            out.append({"act": act["id"], "title": d["act"]["title"], "internal": i, "external": e})
            print(f"{d['act']['title']}: {len(i)} internal references, {sum(1 for x in i if x['fails'])} point at nothing; "
                  f"{len(e)} to other Acts, {sum(1 for x in e if x['repealed'])} to repealed Acts "
                  f"({sum(1 for x in e if x['repealed'] and not x['about_its_repeal'])} not about the repeal), "
                  f"{sum(1 for x in e if x['status'] != 'found')} not found")
    finally:
        mpath.write_text(json.dumps(dict(sorted(manifest.items())), indent=1) + "\n")
    (ROOT / "data" / "references.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
