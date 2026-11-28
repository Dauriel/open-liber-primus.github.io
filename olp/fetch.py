"""Download a pinned file once into corpus/cache/<sha256>, refusing anything whose sha256 differs."""
import hashlib, os, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "corpus", "cache")

def pinned(entry):
    p = os.path.join(CACHE, entry["sha256"])
    if not os.path.exists(p):
        os.makedirs(CACHE, exist_ok=True)
        req = urllib.request.Request(entry["url"], headers={"User-Agent": "open-liber-primus-fetch"})
        data = urllib.request.urlopen(req, timeout=120).read()
        if hashlib.sha256(data).hexdigest() != entry["sha256"]:
            raise SystemExit(f"fetch: sha256 mismatch for {entry['url']}; refusing (re-pin deliberately if the source changed)")
        with open(p + ".part", "wb") as f: f.write(data)
        os.replace(p + ".part", p)
    data = open(p, "rb").read()
    if hashlib.sha256(data).hexdigest() != entry["sha256"]: raise SystemExit(f"fetch: cache file {p} is corrupted")
    return data
