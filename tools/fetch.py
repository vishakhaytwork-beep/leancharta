"""Download every version of every Act in data/canon.json from legislation.gov.uk.

For each Act it saves, under data/raw/<act>/:
  current.xml       the Act as it stands today (also lists the dates of every version)
  enacted.xml       the Act as first passed
  <yyyy-mm-dd>.xml  the Act as it stood from that day
  feed-<n>.xml      the "changes affecting this Act" feed, one file per page

Each file's address, size and sha256 go in data/MANIFEST.json. Files already on disk
are not downloaded again unless --refresh is given. Standard library only.

UK legislation is Crown copyright, reused under the Open Government Licence v3.0.
"""
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
BASE = "https://www.legislation.gov.uk"
UA = "leancharta/0.1 (open-source research; legislation replay)"
PAUSE = 0.6  # seconds between requests, to be polite


def slug(act_id: str) -> str:
    return act_id.replace("/", "-")


def get(url: str, tries: int = 4) -> bytes:
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
            time.sleep(PAUSE)
            return body
        except urllib.error.HTTPError as e:
            if e.code in (300, 400, 403, 404, 410):  # 300: the address names more than one document
                raise
            wait = 3 * (k + 1)
            print(f"  {e.code} on {url}, retrying in {wait}s", file=sys.stderr)
            time.sleep(wait)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            wait = 3 * (k + 1)
            print(f"  {getattr(e, 'reason', e)} on {url}, retrying in {wait}s", file=sys.stderr)
            time.sleep(wait)
    raise RuntimeError(f"gave up on {url}")


def save(manifest: dict, path: Path, url: str, refresh: bool) -> bytes:
    rel = str(path.relative_to(ROOT))
    if path.exists() and not refresh and rel in manifest:
        return path.read_bytes()
    body = get(url)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    manifest[rel] = {
        "url": url,
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "retrieved": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    return body


def versions(current_xml: bytes) -> list[str]:
    """The dates the Act's text changed, from the hasVersion links of the current document."""
    x = current_xml.decode("utf-8")
    titles = re.findall(r'rel="http://purl.org/dc/terms/hasVersion"[^>]*title="([^"]+)"', x)
    return [t for t in titles if re.fullmatch(r"\d{4}-\d{2}-\d{2}", t)]


def main() -> None:
    refresh = "--refresh" in sys.argv
    canon = json.loads((ROOT / "data" / "canon.json").read_text())
    mpath = ROOT / "data" / "MANIFEST.json"
    manifest = json.loads(mpath.read_text()) if mpath.exists() else {}
    try:
        for act in canon["acts"]:
            aid, d = act["id"], RAW / slug(act["id"])
            print(f"{act['title']} ({aid})")
            cur = save(manifest, d / "current.xml", f"{BASE}/{aid}/data.xml", refresh)
            save(manifest, d / "enacted.xml", f"{BASE}/{aid}/enacted/data.xml", refresh)
            vs = versions(cur)
            for v in vs:
                save(manifest, d / f"{v}.xml", f"{BASE}/{aid}/{v}/data.xml", refresh)
            # The feed is addressed by calendar year and number, even for Acts cited by regnal year.
            # It lists changes recorded from about 2002 on; older ones live only in the versions.
            x = cur.decode("utf-8")
            year = re.search(r'<ukm:Year Value="(\d+)"', x).group(1)
            num = re.search(r'<ukm:Number Value="(\d+)"', x).group(1)
            kind = aid.split("/")[0]
            n = 1
            while True:
                body = save(manifest, d / f"feed-{n}.xml", f"{BASE}/changes/affected/{kind}/{year}/{num}/data.feed?page={n}", refresh)
                m = re.search(rb"<leg:morePages>(\d+)</leg:morePages>", body)
                if not m or int(m.group(1)) == 0:
                    break
                n += 1
            print(f"  enacted + {len(vs)} dated versions, {n} feed page(s)")
    finally:
        mpath.write_text(json.dumps(dict(sorted(manifest.items())), indent=1) + "\n")


if __name__ == "__main__":
    main()
