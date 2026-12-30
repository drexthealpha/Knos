"""How often GitHub shows a failed check on AI pull requests that say the tests pass, in research software.

python3 scripts/research_pr_count.py FOLDER    needs gh, signed in, and curl. FOLDER keeps every answer; run it again to go on.
The rules are in docs/reference/RESEARCH_COUNT_RULES.md.
"""

import datetime as dt
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_pr_ci as A

D = sys.argv[1].rstrip("/") + "/"
bad = []
os.makedirs(D, exist_ok=True)
TOPICS = """bioinformatics computational-biology genomics astronomy astrophysics computational-chemistry molecular-dynamics
materials-science neuroscience climate hydrology geoscience ecology epidemiology computational-physics scientific-computing""".split()


def gh(kind="issues", **p):
    for t in range(8):
        r = subprocess.run(
            ["gh", "api", "-X", "GET", f"search/{kind}?" + urlencode(p)],
            capture_output=True,
            text=True,
        )
        if r.returncode == 0:
            j = json.loads(r.stdout)
            if not j.get("incomplete_results"):
                return j
        elif "422" in r.stderr:
            raise ValueError(r.stderr[:300])
        time.sleep(15 * (t + 1))
    raise SystemExit("GitHub: " + r.stderr[:300])


f = D + "repos0.json"
if not os.path.exists(f):
    C = {}
    for t in TOPICS:
        for pg in (1, 2, 3):
            for r in gh(
                "repositories",
                q=f"topic:{t} stars:>=5 pushed:>=2026-07-01 fork:false archived:false",
                sort="stars",
                order="desc",
                per_page=100,
                page=pg,
            )["items"]:
                C[r["full_name"]] = 1
            time.sleep(2.1)
    json.dump({"candidates": sorted(C)}, open(f, "w"))
R = json.load(open(f))["candidates"]
f = D + "keep.json"
if not os.path.exists(f):

    def c(n):
        for t in range(4):
            o = subprocess.run(
                [
                    "curl",
                    "-sIL",
                    "-m",
                    "20",
                    "-o",
                    "/dev/null",
                    "-w",
                    "%{http_code}",
                    f"https://raw.githubusercontent.com/{n}/HEAD/CITATION.cff",
                ],
                capture_output=True,
                text=True,
            ).stdout
            if o in ("200", "404"):
                return n, o
            time.sleep(3 * (t + 1))
        return n, o

    with ThreadPoolExecutor(12) as e:
        S = list(e.map(c, R))
    json.dump(S, open(f, "w"))
S = json.load(open(f))
keep = [n for n, o in S if o == "200"]
print(
    "candidates",
    len(R),
    "CITATION.cff",
    len(keep),
    "not answered",
    sum(o not in ("200", "404") for n, o in S),
    flush=True,
)


def grab(rs, q, extra="", lo="2026-07-01", hi="2026-12-29"):
    out = []
    pg = 1
    while True:
        j = gh(
            q=f"is:pr {q} created:{lo}..{hi} {A.CLAIM_SEARCH} {extra} "
            + " ".join("repo:" + n for n in rs),
            per_page=100,
            page=pg,
        )
        time.sleep(2.1)
        if j["total_count"] > 1000:
            x, y = dt.date.fromisoformat(lo), dt.date.fromisoformat(hi)
            m = x + (y - x) // 2
            return grab(rs, q, extra, lo, m.isoformat()) + grab(
                rs, q, extra, (m + dt.timedelta(1)).isoformat(), hi
            )
        out += j["items"]
        if len(j["items"]) < 100 or pg * 100 >= j["total_count"]:
            return out
        pg += 1


f = D + "hits2.json"
if not os.path.exists(f):
    H = {}
    for i in range(0, len(keep), 25):
        for ag, q in A.AGENTS:
            for x in grab(keep[i : i + 25], q):
                rp = x["repository_url"].split("/repos/")[1]
                H.setdefault(
                    f"{rp}#{x['number']}",
                    dict(
                        agent=ag,
                        repo=rp,
                        number=x["number"],
                        created_at=x["created_at"],
                        merged=bool((x.get("pull_request") or {}).get("merged_at")),
                        claim=A.find_claim(x.get("body")),
                        status=None,
                    ),
                )
        print(i, len(H), flush=True)
    json.dump([H, bad], open(f, "w"))
H, bad = json.load(open(f))
rs = sorted({h["repo"] for h in H.values()})
print("hits", len(H), "repos", len(rs), "unreadable", bad, flush=True)
if not os.path.exists(D + "result.json"):
    for st in ("success", "pending", "failure"):
        for i in range(0, len(rs), 25):
            for ag, q in A.AGENTS:
                for x in grab(rs[i : i + 25], q, "status:" + st):
                    k = x["repository_url"].split("/repos/")[1] + f"#{x['number']}"
                    if k in H:
                        H[k]["status"] = st
    json.dump(H, open(D + "result.json", "w"), indent=1)
H = json.load(open(D + "result.json"))


def w(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    m = (p + z * z / 2 / n) / d
    h = z * ((p * (1 - p) / n + z * z / 4 / n / n) ** 0.5) / d
    return round(100 * k / n, 1), round(100 * (m - h), 1), round(100 * (m + h), 1)


C = [h for h in H.values() if h["claim"][0]]
for nm, rr in (("all", C), ("merged", [r for r in C if r["merged"]])):
    d = [r for r in rr if r["status"] in ("success", "failure")]
    k = [r for r in d if r["status"] == "failure"]
    if d:
        one = {}
        for r in sorted(d, key=lambda r: r["created_at"]):
            one.setdefault(r["repo"], r)
        f1 = sum(r["status"] == "failure" for r in one.values())
        print(nm, "ONE PER REPOSITORY", len(one), "failed", f1, w(f1, len(one)))
    print(
        nm,
        "claims",
        len(rr),
        "finished",
        len(d),
        "failed",
        len(k),
        w(len(k), len(d)) if d else "",
        "repos",
        len({r["repo"] for r in d}),
        "repos with a failure",
        len({r["repo"] for r in k}),
    )
