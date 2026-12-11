# 2D FOIL — Dimensional Reduction Simulation

**A phenomenological effective-dimension model, visualised and numerically verified.**

[English](README.md) · [简体中文](README.zh-CN.md)

---

<table>
<tr><td><b>Author</b></td><td>Lei Meng</td></tr>
<tr><td><b>Copyright</b></td><td>Copyright © 2026 Lei Meng</td></tr>
<tr><td><b>Contact</b></td><td><a href="mailto:evangel2022@163.com">evangel2022@163.com</a></td></tr>
<tr><td><b>License</b></td><td><a href="LICENSE">Apache License 2.0</a></td></tr>
<tr><td><b>Status</b></td><td>Early development — not yet a stable release</td></tr>
</table>

![2D FOIL workbench](docs/screenshots/b3-workbench.png)

---

## 1. Project introduction

2D FOIL studies how an **effective-dimension field** evolves inside three-dimensional
space: how a region of space can be compressed toward two dimensions, how the metric
deforms, and what a computable spectral dimension says about that transition.

The system is a **phenomenological numerical model**. It does **not** simulate, verify,
or claim any real spacetime dimensional collapse. Every quantitative output describes the
internal behaviour of the defined model and nothing more.

**What this project is:**

- A numerically verified implementation of an effective-dimension model
- A method for computing spectral dimension from a discrete heat trace
- An interactive 3D visualisation and investor-facing demo
- An honest demonstration of where a model is exact, where it is approximate, and where
  it is purely visual

**What this project is not:**

- Not a physical theory of spacetime
- Not an original scientific discovery — the underlying mathematics (Allen–Cahn
  reaction-diffusion, spectral dimension, Laplace–Beltrami operators) is established,
  published work
- Not suitable as evidence for any engineering feasibility claim

## 2. Key features

| Feature | Description |
|---|---|
| **Spectral dimension** | Computed from a discrete heat trace, not drawn by hand |
| **Three presets** | Isotropic reduction · anisotropic front · near-singular limit |
| **Real-time coupling** | Parameter sliders drive backend computation and 3D rendering |
| **Investor mode** | 8-step presentation deck with auto/manual advance and fullscreen |
| **Zero dependencies** | Single HTML front end, Python standard-library server |
| **Offline** | No CDN, no web fonts, no telemetry, no network access at runtime |
| **Bilingual UI** | Chinese-first interface with English labels for technical terms |

## 3. Scientific model and methodology

### 3.1 Effective-dimension field

```
D_eff(x,t) = 3 − f(x,t),       0 ≤ f(x,t) ≤ 1
```

`f = 0` is the three-dimensional baseline; `f = 1` is the two-dimensional limit
under this model's definition. `D_eff` is a phenomenological indicator, not a
topological dimension.

### 3.2 Reaction–diffusion (Allen–Cahn)

```
∂f/∂t = κ∇²f + α f(1−f)(f−f_c)
```

The reaction term `R(f) = f(1−f)(f−f_c)` has three equilibria:

| Equilibrium | `R'(f)` | Stability |
|---|---|---|
| `f = 0` | `−f_c` | stable |
| `f = f_c` | `f_c(1−f_c)` | **unstable** |
| `f = 1` | `−(1−f_c)` | stable |

The potential `W(f)` with `W' = −R` and `W(0) = 0` gives the energy bias

```
W(0) − W(1) = (1 − 2 f_c)/12
```

so `f_c < 0.5` makes the two-dimensional phase expand, `f_c > 0.5` reverses it,
and `f_c = 0.5` is the Maxwell point where the plane front is stationary.

### 3.3 Exact travelling wave

For every `f_c ∈ (0, 1)` the equation admits the exact solution

```
Φ(ξ) = ½(1 − tanh(ξ/δ)),      ξ = x − c t

δ = 2√(2κ/α)                  interface width
c = √(2ακ) · (½ − f_c)        wave speed
```

This is verified three independent ways in the test suite:

| Route | Agreement with analytic value |
|---|---|
| ODE (Green identity, numerical quadrature) | `1×10⁻¹⁵` |
| PDE (spectral Strang splitting) | `1×10⁻⁷` |

### 3.4 Geometry

```
g_ij = diag(1, 1, a²),    a > 0
```

| Quantity | Expression |
|---|---|
| Determinant | `g = a²` |
| Volume element | `√g = a` |
| Inverse | `g^ij = diag(1, 1, a⁻²)` |
| Condition number | `a⁻²` |

For a spatially varying `a(x,y,z)` the Laplace–Beltrami operator is

```
Δ_g u = (1/a)[∂ₓ(a ∂ₓu) + ∂_y(a ∂_yu) + ∂_z(a⁻¹ ∂_zu)]
```

implemented with a **finite-volume** discretisation whose weighted symmetry is
verified to machine precision (`3×10⁻¹⁷`). A plain node-centred stencil is kept in the
test suite as a negative control — it fails the same test.

### 3.5 Spectral dimension

```
d_s(σ) = −2 · d ln P(σ) / d ln σ

P_h(σ) = (1/M) Σ exp(−σ λ_k)                        normalised heat trace
λ_n    = 4π²(n_x²/L_x² + n_y²/L_y² + n_z²/(a²L_z²)) torus spectrum
```

For a finite periodic box the `d_s` curve has three regimes:

| Regime | Condition | `d_s` |
|---|---|---|
| Short scale (3-D) | `σ ≪ σ_z` | ≈ 3 |
| Platform (2-D) | `σ_z ≪ σ ≪ σ_vol` | ≈ 2 |
| Saturation | `σ ≫ σ_vol` | → 0 |

with

```
σ_z   = (a·L_z)²/(4π²)                    third direction saturated
σ_vol = min(L_x², L_y²)/(4π²)             transverse direction saturated
```

The two-dimensional platform exists **if and only if** `a·L_z < min(L_x, L_y)`, and its
logarithmic width is `W₂ = 2 ln[ min(L_x,L_y) / (a·L_z) ]`.

**The saturation tail (`d_s → 0`) is a finite-volume artefact, not a physical result.**
Only the platform inside the calibrated fitting window is meaningful.

### 3.6 Fitting window

Calibrated in the B1 validation stage:

```
σ_lower = 64 · Δx²      (eight cells resolved)
σ_upper = L² / 40       (before zero-mode saturation)
usable when N > √(64 × 40) ≈ 50.6
```

Within this window, the measured spectral dimension reproduces the analytic value
to better than `6×10⁻³` on both the 3-D and 2-D benchmarks.

## 4. REAL / APPROXIMATE / CONCEPTUAL

Every number shown in the interface carries an explicit authenticity label.

| Label | Content | Implementation | Accuracy |
|---|---|---|---|
| **REAL** | Spectral-dimension curve | Discrete + continuous heat trace, computed live | 3-D benchmark `< 5.9×10⁻³`, 2-D `< 3.9×10⁻³` |
| **REAL** | Plane-wave front mode | Exact Allen–Cahn travelling wave | Three-way cross-check `1×10⁻¹⁵` / `1×10⁻⁷` |
| **REAL** | `W₂`, `σ` bounds, condition number | Closed-form expressions | Exact |
| **APPROXIMATE** | Radial-seed field mode | Linear diffusion + analytic reaction skew | **Not a full 3-D nonlinear PDE solve** |
| **APPROXIMATE** | Critical radius `R_c` | Dimensional estimate; coefficient not yet calibrated | Order of magnitude only |
| **CONCEPTUAL** | Cube z-axis compression | Coordinate mapping `z' = z · a` | Visual only — **not used in any computation** |

### 4.1 Why the radial seed is approximate

```
r² = x² + y² + (z/a)²

R(t) = R₀ + (1−2f_c)·√(ακ)·t·0.55       radius growth (from the potential bias)
w(t) = √(w₀² + 4κt)                     interface width (linear diffusion)

f = ½(1 − tanh((r − R(t))/w(t)))
```

A full three-dimensional nonlinear Allen–Cahn solve is too slow for interactive frame
rates (roughly seconds per frame at 128³). The result has the correct morphology but
**must not be used for quantitative conclusions**.

### 4.2 Rendering limitation

The volume is reconstructed from **7 + 7 + 7 = 21 orthogonal slices**, not full voxel
ray-casting. At certain viewing angles the slice gaps become visible. This is a
deliberate trade-off for a zero-dependency renderer.

## 5. Screenshots and demo

| File | Content |
|---|---|
| `docs/screenshots/b3-workbench.png` | Main workbench, isotropic scenario |
| `docs/screenshots/b3-scene-isotropic.png` | Isotropic reduction |
| `docs/screenshots/b3-scene-anisotropic.png` | Anisotropic front (exact solution) |
| `docs/screenshots/b3-scene-near-singular.png` | Near-singular limit |
| `docs/screenshots/inv-01…08-*.png` | The 8 investor presentation steps |

All screenshots were captured from a running instance by `tools/shoot_*.py` via
headless Chrome. None are hand-composited.

## 6. Requirements

| Item | Requirement |
|---|---|
| OS | Windows 11 (developed and tested on Windows 11 26H2, build 26300) |
| Python | 3.14 (`py -3.14`) |
| NumPy | 2.4.2 |
| SciPy | 1.17.1 |
| Browser | Chrome or Edge with WebGL2 |

No packages are vendored in this repository. NumPy and SciPy must be present in the
active Python environment.

## 7. Installation and quick start

There is no installation step. Clone and run:

```powershell
cd 2D-Foil-Simulator
py -3.14 demo\server.py
# then open http://127.0.0.1:8777/
```

Or on Windows, double-click **`START-DEMO.bat`**, which starts the server and opens
the browser automatically.

The server binds to `127.0.0.1:8777` by default; override with the `FOIL_HOST` and
`FOIL_PORT` environment variables.

### Keyboard shortcuts

| Key | Action |
|---|---|
| <kbd>Space</kbd> | Play / pause |
| <kbd>F</kbd> | Toggle fullscreen |
| <kbd>R</kbd> | Reset timeline |
| <kbd>←</kbd> <kbd>→</kbd> | Previous / next investor step |
| <kbd>Esc</kbd> | Exit investor mode |

## 8. API overview

| Endpoint | Method | Description | Typical latency |
|---|---|---|---|
| `/api/health` | GET | Version information | < 10 ms |
| `/api/scenarios` | GET | Three preset scenario configs | < 10 ms |
| `/api/investor` | GET | 8-step presentation script | < 10 ms |
| `/api/field` | POST | 3-D field snapshot `{a, f_c, mode, t, N}` | ~0.3 s |
| `/api/spectral` | POST | Spectral-dimension curve `{N, a, L}` | ~3 s |
| `/api/compare` | POST | Side-by-side scenario metrics | ~1.1–1.9 s |

Latencies are measured on the development machine and will vary with hardware.

## 9. Testing

```powershell
# B1 math kernel — 47 tests
$env:PYTHONPATH = "$PWD\src"
py -3.14 -m pytest tests\ -q

# B2 / B3 end-to-end API — 28 + 28 tests (server must be running)
py -3.14 tools\e2e_test.py
py -3.14 tools\b3_test.py
```

Total: **103 automated tests**, all passing as of the last recorded run.

The B1 suite covers:

- Spectral dimension on 2-D and 3-D Euclidean benchmarks (error `< 6×10⁻³`)
- Exponent/sign corrections and the discrete-vs-continuous heat-trace normalisation
- Allen–Cahn exact travelling wave, three-way cross-validated
- Weighted symmetry of the finite-volume Laplace–Beltrami operator (`3×10⁻¹⁷`)
- Mode-truncation convergence and numerical-differentiation convergence
- The two-dimensional platform existence criterion `a·L_z < min(L_x, L_y)`

## 10. Known limitations

| ID | Limitation | Impact |
|---|---|---|
| K-1 | Radial-seed field is approximate, not a full 3-D nonlinear PDE | Morphology only; no quantitative use |
| K-2 | The `d_s` column in the comparison table is a **platform indicator** (2.0 whenever the platform exists), not an independent spectral computation | Other columns carry the discrimination |
| K-3 | `/api/compare` takes ~1.9 s on first request | The comparison slide may briefly show a loading state |
| K-4 | Volume rendering uses 21 orthogonal slices, not voxel ray-casting | Slice gaps visible at some angles |
| K-5 | `/api/spectral` takes ~3 s | Dragging the resolution slider has visible latency |
| K-6 | No concurrency or load testing performed | Single-user demo only |

## 11. Roadmap

**Completed**

- Mathematics kernel with 47 verified tests
- Three-scenario interactive visualisation
- Investor presentation mode
- Apache-2.0 licensing and release preparation
- First public commit

**Open verification questions** (defined but not yet numerically validated)

| ID | Question |
|---|---|
| U-1 | Exact coefficient ε in the critical radius `R_c`, to be calibrated from a spherically symmetric PDE |
| U-2 | Observability boundary of the 2-D platform across the full parameter space (currently limited to N ≥ 64) |
| U-3 | Spectral dimension for a spatially varying `a(x)` — global vs local heat kernel |
| U-4 | Temporal stability of `d_s` for a time-varying `a(x,t)` |
| U-5 | Magnitude of the commutator for spatially varying `a` |

**Planned work**

- Full 3-D nonlinear PDE solver to replace the approximate radial seed (P-1)
- Voxel ray-casting volume renderer (P-2)
- Desktop packaging (P-3)
- Performance work on `/api/spectral` (P-4)
- Mobile/tablet adaptation (P-5)

See [`docs/investor/ROADMAP.md`](docs/investor/ROADMAP.md) for priorities and effort.

## 12. License and attribution

**Apache License 2.0** — full text in [`LICENSE`](LICENSE).

```
Copyright 2026 Lei Meng
```

You may use, modify, and distribute this work under the Apache License, Version 2.0.
The license grants an express patent licence (Section 3) and requires the license text
to be retained when redistributing (Section 4). It does **not** grant trademark rights
(Section 6). The software is provided **"AS IS"**, without warranty (Sections 7–8).

**No third-party code or assets are bundled in this repository.** Consequently no
`NOTICE` file is required — Apache-2.0 Section 4(d) applies only when the work
originally includes a NOTICE file.

Runtime dependencies are installed separately under their own terms:

| Component | License | Distributed here? |
|---|---|---|
| Python standard library | PSF License | No (system component) |
| NumPy | BSD-3-Clause | No (system install) |
| SciPy | BSD-3-Clause | No (system install) |
| WebGL2 | W3C standard | No (browser built-in) |
| Fonts | Referenced by system font name only | No (no font files bundled) |

## 13. Author and contact

**Lei Meng**

Questions, issues, and permission requests:

📧 [evangel2022@163.com](mailto:evangel2022@163.com)

Copyright © 2026 Lei Meng.
