"""Read legislation.gov.uk XML (CLML) into provisions of plain text.

A provision is a section of the body (a P1), an Article of a Schedule that has them
(a Chapter, as in Schedule 1 to the Human Rights Act), a paragraph of any other Schedule
(a P1), or the loose text of a Part or Schedule that has no paragraphs.

Text is written the same way for every version, so two versions differ only where their
words do: one line per <Text>, subsections numbered "(1) ", paragraphs "(a) ", runs of
whitespace as one space. Headings are kept apart, as each provision's title.

While writing, it records where each <Addition>, <Substitution> and <Repeal> falls in the
text, and where each <CommentaryRef> points: that is how a change is traced to the Act or
order that made it. Standard library only.
"""
import re
import xml.etree.ElementTree as ET

NS = "{http://www.legislation.gov.uk/namespaces/legislation}"
UKM = "{http://www.legislation.gov.uk/namespaces/metadata}"
CHANGE = {"Addition", "Substitution", "Repeal"}
NUMBERED = {"P1", "P2", "P3", "P4", "P5", "P6", "P7"}
SILENT = {"Pnumber", "Title", "Number", "TitleBlock", "Reference", "Footnotes", "Footnote",
          "MarginNotes", "MarginNote", "FootnoteRef", "MarginNoteRef", "CommentaryRef", "Commentaries"}


def tag(e) -> str:
    return e.tag.rsplit("}", 1)[-1]


def plain(e) -> str:
    return re.sub(r"\s+", " ", "".join(e.itertext())).strip() if e is not None else ""


class Writer:
    def __init__(self):
        self.out, self.n = [], 0
        self.fresh, self.space, self.prefix = True, False, ""
        self.spans = []  # [start, end, commentary ref, change id]

    def put(self, s: str):
        self.out.append(s)
        self.n += len(s)

    def words(self, s: str | None):
        if not s:
            return
        for tok in re.findall(r"\s+|\S+", s):
            if tok.isspace():
                self.space = not self.fresh
                continue
            if self.fresh and self.prefix:
                self.put(self.prefix)
                self.prefix = ""
            elif self.space:
                self.put(" ")
            self.put(tok)
            self.fresh = self.space = False

    def line(self):
        if not self.fresh:
            self.put("\n")
        self.fresh, self.space = True, False

    def text(self) -> str:
        return "".join(self.out)


def write(e, w: Writer, root: bool):
    t = tag(e)
    if ended(e):  # kept in the XML for context, but its time ended before this version's day
        for r in e.iter(NS + "CommentaryRef"):
            w.spans.append([w.n, w.n, r.get("Ref"), None])
        return
    if t == "CommentaryRef":
        w.spans.append([w.n, w.n, e.get("Ref"), None])
        return
    if t in SILENT:
        for r in e.iter(NS + "CommentaryRef"):  # a ref inside a heading or number still points here
            w.spans.append([w.n, w.n, r.get("Ref"), None])
        for r in e.iter():
            if tag(r) in CHANGE and r.get("CommentaryRef"):
                w.spans.append([w.n, w.n, r.get("CommentaryRef"), r.get("ChangeId")])
        return
    if t in NUMBERED and not root:
        num = e.find(NS + "Pnumber")
        if num is not None:
            w.line()
            write(num, w, False)  # records its refs
            n = plain(num)
            w.prefix = f"({n}) " if t != "P1" else f"{n} "
    if t in ("Text", "P", "Para", "ListItem", "tr"):
        w.line()
    if t in ("td", "th") and not w.fresh:  # a table row is one line, its cells parted by " | "
        w.space = True
        w.words("|")
        w.space = True
    span = None
    if t in CHANGE:
        span = [w.n, None, e.get("CommentaryRef"), e.get("ChangeId")]
    w.words(e.text)
    for c in e:
        write(c, w, False)
        w.words(c.tail)
    if span:
        span[1] = w.n
        w.spans.append(span)
    if t in ("Text", "P", "Para", "ListItem", "tr"):
        w.line()


def finish(w: Writer) -> tuple[str, list]:
    s = w.text()
    body = s.rstrip("\n")
    spans = []
    for a, b, ref, cid in w.spans:
        b = a if b is None else b
        a, b = min(a, len(body)), min(b, len(body))
        while a < b and body[a] in " \n":
            a += 1
        while b > a and body[b - 1] in " \n":
            b -= 1
        spans.append([a, b, ref, cid])
    return body, spans


DAY: list = [None]  # the day of the version being read, "yyyy-mm-dd"; None for the current one


def ended(e) -> bool:
    """Match="false" marks text that does not apply on the version's day. If its end date is on or
    before that day it has been repealed or has expired, and is left out. Otherwise it is not yet in
    force (most of the Human Rights Act until 2 October 2000): its words are still the Act's, and
    are kept."""
    if e.get("Match") != "false" or not e.get("RestrictEndDate"):
        return False
    return DAY[0] is None or e.get("RestrictEndDate") <= DAY[0]


def heading(e) -> str:
    """The title a provision is known by."""
    t = tag(e)
    if t == "Chapter":
        return " ".join(x for x in (plain(e.find(NS + "Number")), plain(e.find(NS + "Title"))) if x)
    parent = PARENT.get(e)
    if t == "P1" and parent is not None and tag(parent) == "P1group":
        return plain(parent.find(NS + "Title"))
    if t in ("Part", "Schedule"):
        num = plain(e.find(NS + "Number"))
        ttl = plain(e.find(NS + "Title")) or plain(e.find(f"{NS}TitleBlock/{NS}Title"))
        return " ".join(x for x in (num, ttl) if x)
    return ""


PARENT: dict = {}


def provisions(root) -> list[dict]:
    """Every provision in document order: {id, title, text, spans}."""
    PARENT.clear()
    for p in root.iter():
        for c in p:
            PARENT[c] = p
    units = []

    def unit(e, uid):
        w = Writer()
        write(e, w, True)
        text, spans = finish(w)
        units.append({"id": uid, "title": heading(e), "text": text, "spans": spans})

    def loose(container, uid, roots):
        """Text in a Part or Schedule that sits in no provision of its own."""
        w = Writer()
        for c in container:  # an annotation on the Part's own heading explains its text
            if tag(c) in ("Number", "Title", "TitleBlock"):
                write(c, w, False)

        def go(e):
            if e in roots:
                return
            if ended(e):  # and so has everything inside it
                for r in e.iter(NS + "CommentaryRef"):
                    w.spans.append([w.n, w.n, r.get("Ref"), None])
                return
            t = tag(e)
            if t in ("Text", "P", "Para", "ListItem", "Tabular") and not any(r in roots for r in e.iter() if r is not e):
                write(e, w, False)
                return
            if t in SILENT:
                return
            for c in e:
                go(c)

        for c in container:
            if tag(c) not in ("Number", "Title", "TitleBlock", "Reference"):
                go(c)
        text, spans = finish(w)
        # a Part whose words are all repealed stays, empty, so the repeal can be traced to its maker
        if text or spans:
            units.append({"id": uid, "title": heading(container), "text": text, "spans": spans})

    # The preamble: in old Acts it can hold the Act's main words (the Bill of Rights' declarations).
    pre = root.find(f".//{NS}PrimaryPreamble")
    if pre is not None and not ended(pre):
        w = Writer()
        write(pre, w, True)
        text, spans = finish(w)
        if text or spans:
            units.append({"id": "preamble", "title": "Preamble", "text": text, "spans": spans})
    body = root.find(f".//{NS}Body")
    if body is not None:
        for p1 in body.iter(NS + "P1"):
            if ended(p1) or any(ended(a) for a in ancestors(p1)):
                continue
            if not any(tag(a) == "P1" for a in ancestors(p1)):
                unit(p1, p1.get("id"))
    if body is not None:  # words of the body in no section of their own
        top = {p for p in body.iter(NS + "P1") if not any(tag(x) == "P1" for x in ancestors(p))}
        loose(body, "body-text", top)
    for sch in root.iter(NS + "Schedule"):
        num = re.search(r"(\d+[A-Z]*)", plain(sch.find(NS + "Number"))) or re.search(r"(\d+[A-Z]*)", sch.get("id") or "")
        sid = f"schedule-{num.group(1)}" if num else "schedule"  # an instrument's only Schedule has no number
        # Articles (of the Convention, say) are units whether the XML wraps them in a Chapter or a
        # Pblock; versions of the same Act do both, so they are named by their number, not their XML id.
        articles = [c for c in sch.iter() if tag(c) in ("Chapter", "Pblock") and ARTICLE.match(plain(c.find(NS + "Number")) or plain(c.find(NS + "Title")))]
        roots = set(articles) or {p for p in sch.iter(NS + "P1") if not any(tag(a) == "P1" for a in ancestors(p))}
        for r in [x for x in sch.iter() if x in roots]:
            if ended(r) or any(ended(a) for a in ancestors(r)):
                continue
            if r in articles:
                n = ARTICLE.match(plain(r.find(NS + "Number")) or plain(r.find(NS + "Title"))).group(1)
                unit(r, f"{part_id(r, sid)}-article-{n}")
            else:
                unit(r, r.get("id"))
        parts = list(sch.iter(NS + "Part"))
        for part in [sch] + parts:
            loose(part, (part_id(part, sid) if part is not sch else sid) + "-text", roots | (set(parts) - {part}))
    return units


def roman(r: str) -> int:
    v = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
    return sum(-v[a] if v[a] < v[b] else v[a] for a, b in zip(r, r[1:] + "I")) if r else 0


ARTICLE = re.compile(r"\s*article\s+(\d+[A-Z]?)", re.I)


def part_id(e, sid: str) -> str:
    """schedule-1-part-II for anything inside Part II of Schedule 1; the Schedule's id if no Part."""
    for p in ([e] if tag(e) == "Part" else []) + list(ancestors(e)):
        if tag(p) == "Part":
            m = re.search(r"([IVXLC]+|\d+)\s*$", plain(p.find(NS + "Number")).upper())
            n = (str(roman(m.group(1))) if not m.group(1).isdigit() else m.group(1)) if m else p.get("id")
            return f"{sid}-part-{n}"
    return sid


def ancestors(e):
    p = PARENT.get(e)
    while p is not None:
        yield p
        p = PARENT.get(p)


DATE = re.compile(r"\((\d{1,2})\.(\d{1,2})\.(\d{4})")
VERB = re.compile(r"\b(substituted|inserted|repealed|omitted|added|revoked|renumbered|ceased to have effect|amended)\b")


def commentaries(root) -> dict:
    """id -> {type, text, day, verb, source, via}. day is yyyymmdd or None."""
    out = {}
    for c in root.iter(NS + "Commentary"):
        text = plain(c)
        days = [int(f"{y}{int(mo):02d}{int(d):02d}") for d, mo, y in DATE.findall(text)]
        days += [int(f"{y}{int(mo):02d}{int(d):02d}") for d, mo, y in re.findall(r"\band (\d{1,2})\.(\d{1,2})\.(\d{4})", text)]
        day = days[0] if days else None
        cit = c.find(f".//{NS}Citation")
        src = None
        if cit is not None and cit.get("URI"):
            src = {
                "id": cit.get("URI").split("/id/", 1)[-1],
                "class": cit.get("Class") or "",
                "title": cit.get("Title") or plain(cit),
                "year": cit.get("Year"),
            }
        via = ""
        if cit is not None:
            for sub in c.iter(NS + "CitationSubRef"):
                if sub.get("CitationRef") == cit.get("id"):
                    via = plain(sub)
                    if sub.get("Operative") == "true":
                        break
        v = VERB.search(text)
        out[c.get("id")] = {"type": c.get("Type"), "text": text, "day": day, "days": sorted(set(days)),
                            "verb": v.group(1) if v else None, "source": src, "via": via}
    return out


def meta(root) -> dict:
    title = root.find(".//{http://purl.org/dc/elements/1.1/}title")
    ed = root.find(f".//{UKM}EnactmentDate")
    return {"title": title.text if title is not None else "",
            "enacted": ed.get("Date") if ed is not None else None}


def load(path, day: str | None = None) -> dict:
    """Read one version. day is the version's own date, which decides what text has ended."""
    DAY[0] = day
    root = ET.parse(path).getroot()
    return {"meta": meta(root), "provisions": provisions(root), "commentaries": commentaries(root)}
