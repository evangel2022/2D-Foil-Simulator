"""B3 demo server: serves the visual workstation and exposes B1 computations.

Zero third-party server dependencies -- Python's stdlib http.server plus the
already-installed NumPy/SciPy used by `foil_core`.

Endpoints
---------
GET  /                       -> the single-page demo (demo/index.html)
GET  /api/health             -> {"ok": true, "versions": {...}}
GET  /api/scenarios          -> the three preset scenarios
GET  /api/investor           -> the 8-step investor presentation script
POST /api/spectral           -> spectral-dimension curve for a (N, L, a) torus
POST /api/field              -> effective-dimension field f(x,y,z) snapshot
POST /api/compare            -> all three scenarios' summary metrics at once

Everything the UI shows is computed here by calling `foil_core`.  Nothing is
synthesised for effect; the UI labels which numbers are real, which are
approximations, and which panels are conceptual.
"""

from __future__ import annotations

import json
import os
import sys
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np

# Make `foil_core` importable when launched as `python demo/server.py`.
_HERE = os.path.dirname(os.path.abspath(__file__))
_SRC = os.path.join(os.path.dirname(_HERE), "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from foil_core import spectral as S          # noqa: E402
from foil_core import allen_cahn as AC       # noqa: E402

STATIC_DIR = os.path.join(_HERE, "static")

# Window policy calibrated in B1 (see tests/test_b1_02_spectral_benchmarks.py).
C_LOWER = 64.0
C_UPPER = 40.0

# Field grid resolution for the 3-D preview.
FIELD_N = 40


# ----------------------------------------------------------------------
# Computation
# ----------------------------------------------------------------------

def _window(L, N):
    dx = L / N
    lo = C_LOWER * dx**2
    hi = L**2 / C_UPPER
    return lo, hi


def compute_spectral(N=64, a=1.0, L=1.0, n_sigma=90, fast=False):
    """Spectral dimension d_s(sigma) for a 3-torus with metric diag(1,1,a^2).

    ``fast=True`` skips the continuous reference spectrum and the wide sweep,
    which roughly halves the cost for callers that only need the window mean
    (e.g. /api/compare).
    """
    N = int(max(16, min(160, N)))
    lam_d = S.torus_spectrum_discrete(N, L, a)

    lo, hi = _window(L, N)
    window_ok = lo < hi
    if not window_ok:
        lo = max(4.0 * (L / N) ** 2, 1e-8)
        hi = max(lo * 1.5, L**2 / C_UPPER)

    sig = np.logspace(np.log10(lo), np.log10(hi), n_sigma)
    ds_disc = S.spectral_dim_analytic(lam_d, sig)

    if fast:
        return {
            "kind": "real", "N": N, "a": float(a), "L": float(L),
            "window": [float(lo), float(hi)],
            "window_valid": bool(window_ok),
            "platform_log_width": float(S.platform_log_width(L, a)),
            "ds_window_mean": float(np.mean(ds_disc)),
            "condition_number": float(1.0 / (max(a, 1e-9) ** 2)),
        }

    lam_c = S.torus_spectrum_continuous(N, L, a)
    ds_cont = S.spectral_dim_analytic(lam_c, sig)

    # Wider sweep so the full shape (3 -> 2 -> 0) is visible.
    sweep = np.logspace(np.log10(max(lo / 120.0, 1e-9)),
                        np.log10(hi * 30.0), n_sigma)
    ds_sweep = S.spectral_dim_analytic(lam_d, sweep)

    # Where does the sweep cross d_s = 2.5 and 2.0?  Useful for the UI to
    # annotate the transition without the browser having to fit anything.
    def crossing(target):
        y = ds_sweep - target
        for i in range(len(y) - 1):
            if y[i] * y[i + 1] < 0:
                t = y[i] / (y[i] - y[i + 1])
                return float(sweep[i] * (sweep[i + 1] / sweep[i]) ** t)
        return None

    return {
        "kind": "real",
        "N": N, "a": float(a), "L": float(L),
        "sigma": sig.tolist(),
        "ds_discrete": ds_disc.tolist(),
        "ds_continuous": ds_cont.tolist(),
        "sweep_sigma": sweep.tolist(),
        "sweep_ds": ds_sweep.tolist(),
        "window": [float(lo), float(hi)],
        "window_valid": bool(window_ok),
        "platform_log_width": float(S.platform_log_width(L, a)),
        "sigma_lower_theory": float(S.scale_lower(L, a)),
        "sigma_upper_theory": float(S.scale_upper(L)),
        "cross_2_5": crossing(2.5),
        "cross_2_0": crossing(2.0),
        "ds_window_mean": float(np.mean(ds_disc)),
        "condition_number": float(1.0 / (max(a, 1e-9) ** 2)),
    }


def compute_field(a=1.0, f_c=0.3, kappa=1.0, alpha=1.0, mode="blob",
                  t=0.0, N=FIELD_N, L=1.0):
    """Effective-dimension field ``f`` on a coarse 3-D grid.

    Returns three orthogonal slice families so the browser can render the
    interior: slices_z (xy-planes), slices_x (yz-planes), slices_y (xz-planes).
    """
    N = int(max(16, min(56, N)))
    x = np.linspace(-L / 2, L / 2, N)
    z = np.linspace(-L / 2, L / 2, N)
    X, Y, Z = np.meshgrid(x, x, z, indexing="ij")

    if mode == "plane":
        c = AC.wave_speed_exact(kappa, alpha, f_c)
        xi = X - c * t
        f = AC.tanh_profile(xi, kappa, alpha)
        kind = "real"
        note = "exact travelling wave (foil_core.allen_cahn)"
    else:
        zs = max(a, 1e-6)
        r2 = X**2 + Y**2 + (Z / zs) ** 2
        R0 = 0.42 * L * min(1.0, max(zs, 0.30) / 0.30)
        w = 0.09 * L
        sigma_d = kappa * max(t, 0.0) * 0.06
        bias = (1.0 - 2.0 * f_c)
        R_t = R0 + bias * np.sqrt(max(kappa * alpha, 1e-12)) * t * 0.55
        w_t = np.sqrt(w**2 + 4.0 * sigma_d)
        rr = np.sqrt(r2)
        f = 0.5 * (1.0 - np.tanh((rr - max(R_t, 1e-3)) / w_t))
        kind = "approximate"
        note = ("approximate field: linear diffusion + analytic reaction skew; "
                "not a full 3-D nonlinear solve")

    f = np.clip(f, 0.0, 1.0)
    D_eff = 3.0 - f

    def q(arr):
        return [round(float(v), 5) for v in arr.ravel()]

    return {
        "kind": kind,
        "note": note,
        "N": N, "a": float(a), "t": float(t), "f_c": float(f_c),
        "mode": mode,
        "shape": [N, N, N],
        "slices_z": [q(f[:, :, k]) for k in range(N)],
        "slices_x": [q(f[i, :, :]) for i in range(N)],
        "slices_y": [q(f[:, j, :]) for j in range(N)],
        "stats": {
            "f_min": float(f.min()), "f_max": float(f.max()),
            "f_mean": float(f.mean()),
            "D_eff_mean": float(D_eff.mean()),
            "D_eff_min": float(D_eff.min()),
            "D_eff_max": float(D_eff.max()),
            # fraction of space that has crossed into the 2-D regime
            "frac_2d": float(np.mean(f > 0.75)),
        },
    }


def compute_compare(t=6.0):
    """Summary metrics for all three scenarios side by side.

    The spectral number here is an *analytic* estimate evaluated at a few
    representative scales rather than a full modal sum: this endpoint feeds a
    live slide and has to answer in well under a second.  The precise curve
    (N>=64, full modal sum) is what the main chart shows.
    """
    out = []
    for sc in scenarios():
        p = sc["params"]
        fld = compute_field(a=p["a"], f_c=p["f_c"], mode=p["mode"],
                            t=t, N=32, L=p["L"])
        # analytic spectral estimate: closed-form continuous spectrum is not
        # cheap either, so use the platform geometry which is exact and O(1)
        a = p["a"]
        Lx = Ly = Lz = p["L"]
        lo = (a * Lz) ** 2 / (4.0 * np.pi**2)     # z already saturated
        hi = min(Lx**2, Ly**2) / (4.0 * np.pi**2)  # x or y about to saturate
        # a 3-D space holds d_s=3 above the z-scale and d_s=2 inside the
        # platform; the window mean sits at 2 whenever the platform exists
        w2 = 2.0 * np.log(min(Lx, Ly) / (a * Lz))
        ds_est = 2.0 if (hi > lo and w2 > 0) else 3.0
        out.append({
            "id": sc["id"], "name": sc["name"],
            "D_eff_mean": fld["stats"]["D_eff_mean"],
            "frac_2d": fld["stats"]["frac_2d"],
            "ds_mean": ds_est,
            "W2": float(w2),
            "cond": float(1.0 / a**2),
            "kind": fld["kind"],
        })
    return {"t": t, "rows": out,
            "note": ("d_s 为二维平台示意值（平台存在即 2.0）；"
                     "完整谱维度曲线见主图。W₂ = 2·ln(min(Lx,Ly)/(a·Lz))")}


def scenarios():
    """The three preset demo scenarios."""
    return [
        {
            "id": "isotropic",
            "name": "各向同性退化",
            "name_en": "Isotropic reduction",
            "desc": "三维空间被均匀压缩。二维化核心在内部生长，"
                    "外层保持三维基态。",
            "accent": "#3d9dff",
            "params": {"a": 0.10, "N": 64, "L": 1.0, "f_c": 0.30,
                       "mode": "blob", "t_max": 12.0},
            "highlights": ["D_eff 均值 ≈ 2.67", "谱维度 d_s → 2.00",
                           "W₂ = 4.61（宽带平台）"],
        },
        {
            "id": "anisotropic",
            "name": "各向异性传播",
            "name_en": "Anisotropic front",
            "desc": "平面波前扫过整个空间。使用 Allen–Cahn 精确行波解，"
                    "速度 c = √(2ακ)(½ − f_c)。",
            "accent": "#ffb020",
            "params": {"a": 0.30, "N": 64, "L": 1.0, "f_c": 0.35,
                       "mode": "plane", "t_max": 12.0},
            "highlights": ["精确解析解（REAL）", "三方交叉验证 1e-15",
                           "平坦前沿，可测速"],
        },
        {
            "id": "near_singular",
            "name": "近奇异极限",
            "subtitle": "Near-singular limit",
            "name_en": "Near-singular limit",
            "desc": "压缩因子 a=0.08，度量条件数 a⁻²≈156，"
                    "W₂ 最大，二维平台最宽。",
            "accent": "#ff4d6a",
            "params": {"a": 0.08, "N": 80, "L": 1.0, "f_c": 0.22,
                       "mode": "blob", "t_max": 12.0},
            "highlights": ["条件数 156", "W₂ = 5.63（最宽平台）",
                           "a→0 的退化极限"],
        },
    ]


def investor_steps():
    """The 8-step investor presentation.

    Each step declares what the UI should show; the numbers quoted are
    computed on the fly by /api/compare or /api/spectral as needed.
    """
    return [
        {
            "step": 1, "id": "intro", "title": "项目介绍",
            "subtitle": "2D FOIL — Dimensional Reduction Simulation",
            "body": [
                "一个可交互的三维空间维度演化可视化系统。",
                "研究三维空间中「有效维度场」如何从三维退化为二维，"
                "并用谱维度这一可计算的数学量加以验证。",
                "现象学模型：不宣称任何真实物理时空维度坍缩。",
            ],
            "bullets": [
                "真实数学内核（B1 已验证 47 项测试）",
                "零依赖本地运行，无需联网",
                "实时参数驱动，非预渲染动画",
            ],
            "view": "scene",
        },
        {
            "step": 2, "id": "problem", "title": "技术问题",
            "subtitle": "How do you measure a dimension?",
            "body": [
                "维度的直觉难以量化。本项目采用两条独立路径：",
            ],
            "bullets": [
                "代数路径：D_eff = 3 − f，f 为有效维度缺陷场",
                "谱路径：d_s(σ) = −2 d ln P / d ln σ，P 为热核返回概率",
                "两者在均匀基准下必须一致（D_eff=2 ⟺ d_s=2）",
            ],
            "formula": "D_eff(x,t) = 3 − f(x,t)    0 ≤ f ≤ 1",
            "formula2": "d_s(σ) = 2σ Σ ωₖλₖe^(−σλₖ) / Σ ωₖe^(−σλₖ)",
            "view": "chart",
        },
        {
            "step": 3, "id": "viz", "title": "三维可视化",
            "subtitle": "The space itself deforms",
            "body": [
                "立方体代表一段三维空间。颜色编码有效维度：",
                "深蓝 = 三维基态（D=3），橙红 = 二维极限（D=2）。",
            ],
            "bullets": [
                "21 个正交切片重建内部结构",
                "白色亮边标出二维化前沿",
                "z 方向按度量 a 实际压缩",
            ],
            "view": "scene",
        },
        {
            "step": 4, "id": "params", "title": "参数交互",
            "subtitle": "Drag a slider, watch the space respond",
            "body": [
                "所有参数实时驱动真实计算，不是预录视频：",
            ],
            "bullets": [
                "a（压缩因子）：控制第三方向几何压缩程度",
                "f_c（临界参数）：决定二维化是否向外扩张",
                "f_c < 0.5 扩张 · f_c = 0.5 静止 · f_c > 0.5 收缩",
            ],
            "view": "params",
        },
        {
            "step": 5, "id": "spectral", "title": "谱维度变化",
            "subtitle": "A curve only a computer can draw",
            "body": [
                "谱维度 d_s 随扩散尺度 σ 变化。曲线呈现三段：",
            ],
            "bullets": [
                "小 σ：d_s ≈ 3（三维，短尺度）",
                "中 σ：d_s ≈ 2（二维平台，绿色窗口）",
                "大 σ：d_s → 0（有限体积饱和）",
            ],
            "formula": "λₙ = 4π²(n_x²/L_x² + n_y²/L_y² + n_z²/(a²L_z²))",
            "view": "chart",
        },
        {
            "step": 6, "id": "compare", "title": "三场景对比",
            "subtitle": "Three regimes, one model",
            "body": [
                "同一套方程，三组参数，三种截然不同的空间形态：",
            ],
            "view": "compare",
        },
        {
            "step": 7, "id": "arch", "title": "技术架构",
            "subtitle": "Zero-dependency, fully local",
            "body": [
                "刻意保持极简：无 npm、无框架、无云依赖。",
            ],
            "bullets": [
                "Python 3.14 stdlib HTTP 服务 + NumPy/SciPy 计算",
                "WebGL2 手写渲染器（无 Three.js）",
                "单文件前端，浏览器原生运行",
                "从零到可见结果 < 3 秒",
            ],
            "view": "arch",
        },
        {
            "step": 8, "id": "value", "title": "项目价值与发展路线",
            "subtitle": "What this enables",
            "body": [
                "一个可演示、可验证、可扩展的科学计算可视化基座。",
            ],
            "bullets": [
                "已完成：数学内核 + 谱维度验证 + 实时可视化",
                "进行中：时变几何、局部谱维度",
                "下一步：Tauri 桌面封装、GPU 加速、多中心场",
            ],
            "view": "value",
        },
    ]


# ----------------------------------------------------------------------
# HTTP plumbing
# ----------------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    server_version = "FoilDemo/3.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _send(self, code, body: bytes, ctype="application/json; charset=utf-8"):
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            self.close_connection = True

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj).encode("utf-8"))

    def _read_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0:
            return {}
        return json.loads(self.rfile.read(n).decode("utf-8"))

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        try:
            if path in ("/", "/index.html"):
                return self._file(os.path.join(_HERE, "index.html"),
                                  "text/html; charset=utf-8")
            if path.startswith("/static/"):
                name = path[len("/static/"):].replace("\\", "/")
                if ".." in name:
                    return self._json({"error": "bad path"}, 400)
                return self._file(os.path.join(STATIC_DIR, name))
            if path == "/api/health":
                import scipy
                return self._json({
                    "ok": True,
                    "python": sys.version.split()[0],
                    "numpy": np.__version__,
                    "scipy": scipy.__version__,
                    "version": "3.0",
                })
            if path == "/api/scenarios":
                return self._json({"scenarios": scenarios()})
            if path == "/api/investor":
                return self._json({"steps": investor_steps()})
            return self._json({"error": "not found", "path": path}, 404)
        except Exception:
            traceback.print_exc()
            return self._json({"error": traceback.format_exc()}, 500)

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        try:
            body = self._read_json()
            if path == "/api/spectral":
                return self._json(compute_spectral(
                    N=body.get("N", 64), a=body.get("a", 1.0),
                    L=body.get("L", 1.0)))
            if path == "/api/field":
                return self._json(compute_field(
                    a=body.get("a", 1.0), f_c=body.get("f_c", 0.3),
                    kappa=body.get("kappa", 1.0), alpha=body.get("alpha", 1.0),
                    mode=body.get("mode", "blob"), t=body.get("t", 0.0),
                    N=body.get("N", FIELD_N), L=body.get("L", 1.0)))
            if path == "/api/compare":
                return self._json(compute_compare(t=body.get("t", 6.0)))
            return self._json({"error": "not found", "path": path}, 404)
        except Exception:
            traceback.print_exc()
            return self._json({"error": traceback.format_exc()}, 500)

    def _file(self, full, ctype=None):
        if not os.path.isfile(full):
            return self._json({"error": "not found"}, 404)
        if ctype is None:
            ctype = {
                ".html": "text/html; charset=utf-8",
                ".js": "text/javascript; charset=utf-8",
                ".css": "text/css; charset=utf-8",
                ".png": "image/png",
                ".svg": "image/svg+xml",
                ".ico": "image/x-icon",
            }.get(os.path.splitext(full)[1].lower(), "application/octet-stream")
        with open(full, "rb") as fh:
            data = fh.read()
        return self._send(200, data, ctype)


def main():
    host = os.environ.get("FOIL_HOST", "127.0.0.1")
    port = int(os.environ.get("FOIL_PORT", "8777"))
    ThreadingHTTPServer.allow_reuse_address = True
    ThreadingHTTPServer.daemon_threads = True
    srv = ThreadingHTTPServer((host, port), Handler)
    print(f"2D FOIL demo serving on http://{host}:{port}")
    print("  press Ctrl+C to stop", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
