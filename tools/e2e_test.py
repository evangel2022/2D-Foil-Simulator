"""End-to-end interaction test against the running demo server.

Checks the API contracts the UI depends on, plus that the three scenarios
actually produce *different* results (so switching a scenario is not a no-op).
"""

from __future__ import annotations

import json
import sys
import urllib.request

BASE = "http://127.0.0.1:8777"
PASS, FAIL = [], []


def ok(name, cond, detail=""):
    (PASS if cond else FAIL).append((name, detail))
    print(("  PASS  " if cond else "  FAIL  ") + name + (f"  [{detail}]" if detail else ""))


def get(path):
    with urllib.request.urlopen(BASE + path, timeout=20) as r:
        return json.loads(r.read())


def post(path, body):
    req = urllib.request.Request(
        BASE + path, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def main():
    print("=== 1. health ===")
    h = get("/api/health")
    ok("health ok", h.get("ok") is True)
    ok("python 3.14", h["python"].startswith("3.14"), h["python"])
    ok("numpy present", h["numpy"].startswith("2."), h["numpy"])
    ok("scipy present", h["scipy"].startswith("1."), h["scipy"])

    print("\n=== 2. page served ===")
    with urllib.request.urlopen(BASE + "/", timeout=20) as r:
        html = r.read().decode("utf-8", "replace")
    ok("index has canvas#gl", 'id="gl"' in html)
    ok("index has chart", 'id="chart"' in html)

    # Offline requirement: no *fetchable* external asset (script/link/src).
    # XML namespace URIs (http://www.w3.org/...) are identifiers, not requests.
    import re
    ext = re.findall(r'(?:src|href)\s*=\s*["\'](https?://[^"\']+)', html)
    ext = [u for u in ext if not u.startswith("http://127.0.0.1")]
    ok("no external assets (offline-safe)", len(ext) == 0, str(ext[:3]))

    print("\n=== 3. scenarios ===")
    sc = get("/api/scenarios")["scenarios"]
    ok("three scenarios", len(sc) == 3, str([s["id"] for s in sc]))
    ok("all have params", all("params" in s and "a" in s["params"] for s in sc))

    print("\n=== 4. spectral API is real and scenario-sensitive ===")
    results = {}
    for s in sc:
        p = s["params"]
        d = post("/api/spectral", {"N": p["N"], "a": p["a"], "L": p["L"]})
        results[s["id"]] = d
        ok(f"{s['id']}: has curves",
           len(d["ds_discrete"]) > 10 and len(d["sweep_ds"]) > 10)
        ok(f"{s['id']}: d_s near 2 in window",
           abs(sum(d["ds_discrete"]) / len(d["ds_discrete"]) - 2.0) < 0.15,
           f"mean={sum(d['ds_discrete'])/len(d['ds_discrete']):.4f}")
        ok(f"{s['id']}: window marks present",
           d["window"][0] < d["window"][1])

    # Different `a` must give a different platform width -> not a no-op.
    # W2 = 2*ln(min(Lx,Ly)/(a*Lz)) depends only on `a`, so the ordering must
    # follow 1/a:  a=0.05 (near_singular) > a=0.10 (isotropic) > a=0.30 (anisotropic).
    w = {k: v["platform_log_width"] for k, v in results.items()}
    ok("W2 is monotone in 1/a",
       w["near_singular"] > w["isotropic"] > w["anisotropic"],
       f"a=0.05:{w['near_singular']:.3f} > a=0.10:{w['isotropic']:.3f} "
       f"> a=0.30:{w['anisotropic']:.3f}")

    # the sweep must actually drop to ~0 at long sigma (finite volume)
    sw = results["isotropic"]["sweep_ds"]
    ok("sweep falls to ~0 at large sigma", min(sw) < 0.1, f"min={min(sw):.4f}")

    print("\n=== 5. field API ===")
    d = post("/api/field", {"a": 0.1, "f_c": 0.3, "mode": "blob", "t": 3.0, "N": 38, "L": 1.0})
    ok("blob labelled approximate", d["kind"] == "approximate", d["kind"])
    ok("three slice families", all(k in d for k in ("slices_z", "slices_x", "slices_y")))
    N = d["N"]
    ok("plane size N^2", len(d["slices_z"][0]) == N * N, f"{len(d['slices_z'][0])} vs {N*N}")
    ok("f within [0,1]", 0 <= d["stats"]["f_min"] and d["stats"]["f_max"] <= 1.000001)
    ok("field has structure", d["stats"]["f_max"] - d["stats"]["f_min"] > 0.5,
       f"range {d['stats']['f_min']:.3f}..{d['stats']['f_max']:.3f}")

    d2 = post("/api/field", {"a": 0.1, "f_c": 0.7, "mode": "blob", "t": 6.0, "N": 38, "L": 1.0})
    ok("f_c>0.5 shrinks the seed", d2["stats"]["f_mean"] < post(
        "/api/field", {"a": 0.1, "f_c": 0.2, "mode": "blob", "t": 6.0, "N": 38, "L": 1.0}
    )["stats"]["f_mean"], f"{d2['stats']['f_mean']:.4f} < upper")

    print("\n=== 6. plane-wave mode is the exact solution ===")
    dp = post("/api/field", {"a": 0.3, "f_c": 0.35, "mode": "plane", "t": 2.0, "N": 38, "L": 1.0})
    ok("plane labelled real", dp["kind"] == "real", dp["kind"])

    print("\n=== 7. a drives geometry ===")
    da = post("/api/field", {"a": 0.05, "f_c": 0.3, "mode": "blob", "t": 4.0, "N": 38, "L": 1.0})
    db = post("/api/field", {"a": 1.00, "f_c": 0.3, "mode": "blob", "t": 4.0, "N": 38, "L": 1.0})
    ok("a changes the field", abs(da["stats"]["f_mean"] - db["stats"]["f_mean"]) > 1e-3,
       f"{da['stats']['f_mean']:.4f} vs {db['stats']['f_mean']:.4f}")

    print(f"\n{'='*56}")
    print(f"PASS {len(PASS)}   FAIL {len(FAIL)}")
    if FAIL:
        print("failures:")
        for n, dd in FAIL:
            print("  -", n, dd)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
