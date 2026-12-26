"""Fail CI on incomplete checks or advisories for our locked build inputs."""
import json
from pathlib import Path
import urllib.request

root = Path(__file__).resolve().parents[1]
queries = []
for name in ("requirements.txt", "requirements-build.txt"):
    for line in (root / name).read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith(("#", "-r ")):
            continue
        package, version = line.split("==")
        queries.append({"package": {"name": package, "ecosystem": "PyPI"}, "version": version})
req = urllib.request.Request("https://api.osv.dev/v1/querybatch",
                             json.dumps({"queries": queries}).encode(), {"Content-Type": "application/json"})
with urllib.request.urlopen(req, timeout=30) as response:
    results = json.load(response)["results"]
if len(results) != len(queries) or not results:
    raise SystemExit("Incomplete OSV result")
blocked = False
for item, reply in zip(queries, results):
    ids = [v["id"] for v in reply.get("vulns", [])]
    print(item["package"]["name"], item["version"], ids)
    blocked |= bool(ids or reply.get("next_page_token"))
if blocked:
    raise SystemExit("Review package advisories before building")

