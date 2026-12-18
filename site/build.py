"""Build the site's data from data/acts/*.json.

Writes:
  site/data.json        what site/threads.js draws (checked in, so CI can tell when it is stale)
  site/dist/index.html  the same page in one file, with the data and script inlined, for sharing

Standard library only. Run from anywhere: python3 site/build.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"


def main():
    canon = json.loads((ROOT / "data" / "canon.json").read_text())
    acts, provisions, sources = [], [], {}
    for i, act in enumerate(canon["acts"]):
        d = json.loads((ROOT / "data" / "acts" / f"{act['id'].replace('/', '-')}.json").read_text())
        acts.append({"id": act["id"], "title": d["act"]["title"], "short": act["lean"], "enacted": d["act"]["enacted"],
                     "today": d["act"]["today"], "why": act["why"]})
        for sid, s in d["sources"].items():
            sources[sid] = {"title": s["title"], "kind": s["kind"]}
        for p in d["provisions"]:
            provisions.append({
                "act": i, "id": p["id"], "title": p["title"], "enacted": p["enacted"],
                # [day, kind, source, position, characters removed, words put in]
                "edits": [[e["day"], e["kind"], e["source"], e["pos"], len(e["old"]), e["new"]] if e["op"] == "splice"
                          else [e["day"], e["kind"], e["source"], e["op"]] + ([e["new"]] if e["op"] == "create" else [])
                          for e in p["edits"]],
            })
    data = {"acts": acts, "sources": dict(sorted(sources.items())), "provisions": provisions}
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    (SITE / "data.json").write_text(text + "\n")

    page = (SITE / "index.html").read_text()
    script = (SITE / "threads.js").read_text()
    safe = text.replace("</", "<\\/")  # a "</script>" inside the data must not end the script
    inline = f'<script>window.CHARTA = {safe};</script>\n<script type="module">\n{script}\n</script>'
    page = page.replace('<script type="module" src="threads.js"></script>', inline)
    (SITE / "dist").mkdir(exist_ok=True)
    (SITE / "dist" / "index.html").write_text(page)
    print(f"site/data.json: {len(provisions)} provisions, {sum(len(p['edits']) for p in provisions)} edits, "
          f"{len(sources)} sources, {len(text) // 1024} KB; site/dist/index.html written")


if __name__ == "__main__":
    main()
