"""List the changes Parliament has made to each Act that legislation.gov.uk has not yet written into
its text, from the "changes affecting" feeds tools/fetch.py downloaded.

The feed records a change as Applied="false" while the editors have not yet worked it into the
revised text; RequiresApplied="false" marks changes that never need writing in (such as a
commencement). Only changes that need writing in and have not been are listed. The feed covers
changes recorded from about 2002 on.

Writes data/outstanding.json.
"""
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ATOM = "{http://www.w3.org/2005/Atom}"
UKM = "{http://www.legislation.gov.uk/namespaces/metadata}"


def main():
    canon = json.loads((ROOT / "data" / "canon.json").read_text())
    out = []
    for act in canon["acts"]:
        d = ROOT / "data" / "raw" / act["id"].replace("/", "-")
        seen = 0
        for f in sorted(d.glob("feed-*.xml")):
            for entry in ET.parse(f).getroot().iter(ATOM + "entry"):
                e = entry.find(f".//{UKM}Effect")
                if e is None:
                    continue
                seen += 1
                if e.get("Applied") != "false" or e.get("RequiresApplied") != "true":
                    continue
                title = (entry.findtext(ATOM + "title") or "").split(" effect on ")[0]
                dates = sorted({x.get("Date") for x in e.iter() if x.tag.endswith("InForce") and x.get("Date")})
                out.append({
                    "act": act["id"],
                    "provision": e.get("AffectedProvisions"),
                    "type": e.get("Type"),
                    "by": e.get("AffectingURI", "").split("/id/", 1)[-1],
                    "by_title": title,
                    "by_provision": e.get("AffectingProvisions"),
                    "extent": e.get("AffectingEffectsExtent"),
                    "in_force": dates,
                    # a change to the words, as against one to how they apply ("excluded", "modified", "applied")
                    "textual": bool(re.match(r"\s*(words?\s+)?(substituted|inserted|omitted|repealed|added|amended|renumbered|revoked)\b", e.get("Type") or "", re.I)),
                })
        print(f"{act['title']}: {seen} recorded changes, {sum(1 for o in out if o['act'] == act['id'])} not yet in the text")
    (ROOT / "data" / "outstanding.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    for o in out:
        print(f"  {o['provision']}: {'changes the words' if o['textual'] else 'changes how it applies'}: {o['type']} by {o['by_title']} {o['by_provision']} ({', '.join(o['in_force']) or 'no in-force date'})")


if __name__ == "__main__":
    main()
