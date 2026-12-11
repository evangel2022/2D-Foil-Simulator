"""B3 end-to-end tests: investor mode, compare API, scenario distinctness.

Run:  py -3.14 tools\\b3_test.py   (server must be running on :8777)
"""
import json
import re
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = "http://127.0.0.1:8777"
PASS, FAIL = [], []


def ok(name, cond, detail=""):
    (PASS if cond else FAIL).append((name, detail))
    print(("  PASS  " if cond else "  FAIL  ") + name + (f"  [{detail}]" if detail else ""))


def get(path):
    with urllib.request.urlopen(BASE + path, timeout=30) as r:
        return json.loads(r.read())


def post(path, body):
    req = urllib.request.Request(
        BASE + path, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def timed(fn):
    t0 = time.perf_counter()
    out = fn()
    return out, (time.perf_counter() - t0) * 1000


def main():
    print("=== B3-01: versioned API ===")
    h = get("/api/health")
    ok("health reports v3", h.get("version") == "3.0", str(h.get("version")))

    print("\n=== B3-02: scenario metadata ===")
    scs = get("/api/scenarios")["scenarios"]
    ok("3 scenarios", len(scs) == 3)
    ok("each has accent colour", all(re.match(r"^#[0-9a-f]{6}$", s.get("accent", "")) for s in scs))
    ok("each has en name", all(s.get("name_en") for s in scs))
    ok("each has highlights", all(s.get("highlights") for s in scs))

    print("\n=== B3-03: investor deck ===")
    inv = get("/api/investor")["steps"]
    ok("8 steps", len(inv) == 8, str(len(inv)))
    ok("step numbers 1..8", [s["step"] for s in inv] == list(range(1, 9)))
    expected = ["项目介绍", "技术问题", "三维可视化", "参数交互",
                "谱维度变化", "三场景对比", "技术架构", "项目价值与发展路线"]
    ok("titles match brief", [s["title"] for s in inv] == expected,
       str([s["title"] for s in inv]))
    ok("every step has a view target", all(s.get("view") for s in inv))

    print("\n=== B3: compare API (live slide) ===")
    cmp, ms = timed(lambda: post("/api/compare", {"t": 6.0}))
    ok("compare returns 3 rows", len(cmp["rows"]) == 3)
    ok("compare is fast (<1.5s)", ms < 1500, f"{ms:.0f} ms")
    ids = [r["id"] for r in cmp["rows"]]
    ok("rows are the 3 scenarios", ids == ["isotropic", "anisotropic", "near_singular"], str(ids))
    fr = [r["frac_2d"] for r in cmp["rows"]]
    ok("2-D fractions differ across scenarios", len(set(fr)) == 3,
       ", ".join(f"{f:.3f}" for f in fr))
    ok("D_eff in [2,3]", all(2.0 <= r["D_eff_mean"] <= 3.0 for r in cmp["rows"]))
    ok("compare carries a caveat note", bool(cmp.get("note")))
    w2s = [r["W2"] for r in cmp["rows"]]
    ok("W2 ordering follows 1/a", w2s[2] > w2s[0] > w2s[1],
       f"{w2s[2]:.2f} > {w2s[0]:.2f} > {w2s[1]:.2f}")

    print("\n=== B3: spectral API extras ===")
    sp = post("/api/spectral", {"N": 64, "a": 0.2})
    ok("ds_window_mean present", "ds_window_mean" in sp, f"{sp.get('ds_window_mean'):.4f}")
    ok("ds_window_mean ~ 2", abs(sp["ds_window_mean"] - 2.0) < 0.1)
    ok("condition_number = 1/a^2", abs(sp["condition_number"] - 25.0) < 1e-6,
       f"{sp['condition_number']:.2f}")
    ok("crossing markers present", "cross_2_5" in sp and "cross_2_0" in sp)

    print("\n=== B3: field API extras ===")
    f = post("/api/field", {"a": 0.1, "f_c": 0.3, "mode": "blob", "t": 6, "N": 40})
    ok("D_eff_max present", "D_eff_max" in f["stats"])
    ok("frac_2d in [0,1]", 0.0 <= f["stats"]["frac_2d"] <= 1.0,
       f"{f['stats']['frac_2d']:.3f}")
    ok("three slice families", all(k in f for k in ("slices_z", "slices_x", "slices_y")))

    print("\n=== B3-04: page assets ===")
    with urllib.request.urlopen(BASE + "/", timeout=20) as r:
        html = r.read().decode("utf-8", "replace")
    ok("investor overlay present", 'id="inv"' in html)
    ok("fullscreen button present", 'id="btn-fs"' in html)
    ok("compare tab present", 'data-view="compare"' in html)
    ok("investor tab present", 'data-view="investor"' in html)
    ok("no external assets (offline)", len([
        u for u in re.findall(r'(?:src|href)\s*=\s*["\'](https?://[^"\']+)', html)
        if not u.startswith("http://127.0.0.1")]) == 0)

    print(f"\n{'='*56}")
    print(f"PASS {len(PASS)}   FAIL {len(FAIL)}")
    if FAIL:
        for n, d in FAIL:
            print("  -", n, d)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
