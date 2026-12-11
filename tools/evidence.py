"""Generate reproducible numerical evidence for the B1 stage report.

Run:  .venv\\Scripts\\python.exe tools\\evidence.py
      (or: py -3.14 tools\\evidence.py with PYTHONPATH=src)

Prints every number quoted in the B1 report.  Nothing is written to disk.
"""

from __future__ import annotations

import sys
import time

import numpy as np
from scipy.integrate import quad

from foil_core import spectral as S
from foil_core import allen_cahn as AC
from foil_core.laplace_beltrami import (
    FiniteVolumeOperator,
    NodeCenteredOperator,
    uniform_degenerate_check,
)

L = 1.0
C_LOWER, C_UPPER = 64.0, 40.0


def hr(title):
    print()
    print("=" * 78)
    print(title)
    print("=" * 78)


def main():
    print(f"python {sys.version.split()[0]}, numpy {np.__version__}")
    import scipy
    print(f"scipy {scipy.__version__}")

    # ------------------------------------------------------------------
    hr("B1-01 #1  spectral dimension: sign and two independent implementations")
    lam3 = S.torus_spectrum_discrete(64, L, 1.0)
    sig = np.logspace(-2.5, -0.5, 201)
    dsa = S.spectral_dim_analytic(lam3, sig)
    dsn = S.spectral_dim_numeric(lam3, sig)
    print(f"analytic d_s at sigma=1e-2 : {dsa[0]:.8f}")
    print(f"numeric  d_s at sigma=1e-2 : {dsn[0]:.8f}")
    print(f"max |analytic - numeric| (interior): "
          f"{np.max(np.abs(dsa[1:-1] - dsn[1:-1])):.3e}")
    print("all d_s >= 0 ?", bool(np.all(dsa >= 0.0)))

    # ------------------------------------------------------------------
    hr("B1-01 #2  Allen-Cahn speed sign and exact solutions")
    print(f"{'f_c':>6} {'c_exact':>14} {'sign':>6}")
    for fc in (0.2, 0.35, 0.5, 0.65, 0.8):
        print(f"{fc:6.2f} {AC.wave_speed_exact(1, 1, fc):+14.8f} "
              f"{AC.wave_speed_sign(fc):+6d}")
    print()
    print("equilibria (f_c = 0.3): f, R'(f), stable")
    for f, rp, st in AC.equilibria(0.3):
        print(f"  f={f:.2f}  R'={rp:+.4f}  stable={st}")
    print()
    print(f"potential bias W(0)-W(1) at f_c=0.3 : {AC.potential_bias(0.3):+.8f}")
    print()
    # logistic = tanh identity
    kk, aa = 0.7, 1.9
    xi = np.linspace(-10, 10, 2001)
    diff = np.max(np.abs(AC.tanh_profile(xi, kk, aa) - AC.logistic_profile(xi, kk, aa)))
    print(f"max |tanh_profile - logistic_profile| : {diff:.3e}"
          "   (same wave, two writings)")
    # residual of both forms for several f_c
    s = np.sqrt(aa / (2 * kk))
    xz = np.linspace(-60 / s, 60 / s, 20001)
    z = np.exp(s * xz)
    phi = AC.logistic_profile(xz, kk, aa)
    dphi = -s * z / (1 + z) ** 2
    d2phi = s**2 * z * (z - 1) / (1 + z) ** 3
    for fc in (0.2, 0.5, 0.8):
        c = AC.wave_speed_exact(kk, aa, fc)
        res = kk * d2phi + c * dphi + aa * AC.R(phi, fc)
        print(f"  logistic residual at f_c={fc}: max|res| = {np.max(np.abs(res)):.3e}")

    # ------------------------------------------------------------------
    hr("B1-01 #3  heat-trace normalisation")
    lam8 = S.torus_spectrum_discrete(8, L, 1.0)
    M = lam8.size
    print(f"M (modes) = {M}")
    print(f"P_h(0+) ~ {S.heat_trace_discrete(lam8, 1e-6):.10f}   (N2 -> 1)")
    print(f"P_h(1e6)  = {S.heat_trace_discrete(lam8, 1e6):.10e}")
    print(f"1/M       = {1.0 / M:.10e}")
    print(f"saturation N2 = {S.saturation_value(M, S.HeatTraceNorm.N2):.10e}")
    print(f"saturation N3 = {S.saturation_value(M, S.HeatTraceNorm.N3):.10f}")

    # ------------------------------------------------------------------
    hr("B1-01 #4  anisotropic spectrum / platform bounds")
    Ls = (1.0, 1.0, 1.0)
    a = 0.2
    print(f"a = {a}")
    print(f"sigma_lower (z flat)  = {S.scale_lower(Ls, a):.6e}")
    print(f"sigma_upper (min xy)  = {S.scale_upper(Ls):.6e}")
    print(f"W_2 = {S.platform_log_width(Ls, a):.6f}")
    print()
    print("counter-example: L=(1,4,1), a=0.5 (min vs max upper bound)")
    Lm = (1.0, 4.0, 1.0)
    print(f"  min-based upper = {S.scale_upper(Lm):.6e}")
    print(f"  max-based upper = {max(Lm[0]**2, Lm[1]**2)/(4*np.pi**2):.6e}"
          "   <- WRONG, rejected by test")

    # ------------------------------------------------------------------
    hr("B1-01 #5  discrete Laplace-Beltrami weighted symmetry")
    rng = np.random.default_rng(7)
    N = (6, 6, 6)
    av = 0.5 + rng.random(N)
    op = FiniteVolumeOperator(N, (1.0, 1.0, 1.0), av)
    print(f"finite-volume, non-uniform a:")
    print(f"  weighted symmetry error : {op.matrix_symmetry_error():.3e}")
    print(f"  worst Rayleigh quotient : {op.negative_semi_definite_check(n_probe=8, rng=rng):+.6e}")
    nop = NodeCenteredOperator(N, (1.0, 1.0, 1.0), av)
    u = rng.standard_normal(N)
    v = rng.standard_normal(N)
    print(f"node-centred (no 1/a) residual : {nop.weighted_symmetry_residual(u, v):.6e}"
          "   <- negative control")
    for a0 in (1.0, 0.5, 2.0):
        print(f"  uniform a={a0}: max|lambda_fv - lambda_ref| = "
              f"{uniform_degenerate_check((4, 4, 4), a0=a0):.3e}")

    # ------------------------------------------------------------------
    hr("S-1 / S-2  Euclidean benchmarks (2-D and 3-D)")
    for dim in (2, 3):
        print(f"--- {dim}-D ---")
        for Nn in (64, 96):
            if dim == 2:
                lam = S.torus_spectrum_discrete((Nn, Nn, 1), (L, L, 1.0), 1.0)
            else:
                lam = S.torus_spectrum_discrete(Nn, L, 1.0)
            dx = L / Nn
            lo = C_LOWER * dx**2
            hi = L**2 / C_UPPER
            sg = np.logspace(np.log10(lo), np.log10(hi), 120)
            ds = S.spectral_dim_analytic(lam, sg)
            print(f"  N={Nn:3d} window=[{lo:.3e},{hi:.3e}] "
                  f"max|d_s-{dim}| = {np.max(np.abs(ds - dim)):.3e}")

    # ------------------------------------------------------------------
    hr("S-3  anisotropic platform")
    Nn = 64
    dx = L / Nn
    for a_ in (0.10, 0.20):
        lam = S.torus_spectrum_discrete(Nn, L, a_)
        lo = max(S.scale_lower(L, a_), C_LOWER * dx**2)
        hi = min(S.scale_upper(L), L**2 / C_UPPER)
        sg = np.logspace(np.log10(lo), np.log10(hi), 120)
        ds = S.spectral_dim_analytic(lam, sg)
        print(f"  a={a_:.2f}: window=[{lo:.3e},{hi:.3e}] "
              f"max|d_s-2| = {np.max(np.abs(ds - 2)):.3e}")

    # ------------------------------------------------------------------
    hr("S-4  finite-volume saturation")
    lam16 = S.torus_spectrum_discrete(16, L, 1.0)
    for mult in (10, 100, 1000):
        print(f"  sigma={mult:5d} L^2 : d_s = {S.spectral_dim_analytic(lam16, mult*L**2):+.3e}")

    # ------------------------------------------------------------------
    hr("S-5  window sensitivity (3-D, N=64)")
    lam64 = S.torus_spectrum_discrete(64, L, 1.0)
    dx = L / 64
    for c in (4, 8, 16, 32, 64, 128):
        lo = c * dx**2
        hi = L**2 / C_UPPER
        sg = np.logspace(np.log10(lo), np.log10(hi), 120)
        ds = S.spectral_dim_analytic(lam64, sg)
        print(f"  lower={c:4d} dx^2 : max|d_s-3| = {np.max(np.abs(ds - 3)):.4e}")

    # ------------------------------------------------------------------
    hr("S-6  mode truncation at FIXED physical sigma = 0.01")
    errs, Ns = [], []
    for Nn in (32, 64, 128):
        lam = S.torus_spectrum_discrete(Nn, L, 1.0)
        e = abs(S.spectral_dim_analytic(lam, 0.01) - 3.0)
        errs.append(e)
        Ns.append(Nn)
        print(f"  N={Nn:3d} : |d_s - 3| = {e:.6e}")
    for i in range(len(Ns) - 1):
        sl = (np.log(errs[i + 1]) - np.log(errs[i])) / (np.log(Ns[i + 1]) - np.log(Ns[i]))
        print(f"  log-log slope {Ns[i]}->{Ns[i+1]} : {sl:+.3f}  (expect ~ -2)")
    print()
    print("  grid-unit window sigma = 64*dx^2 (should NOT converge):")
    for Nn in (64, 128):
        lam = S.torus_spectrum_discrete(Nn, L, 1.0)
        d = L / Nn
        print(f"    N={Nn:3d} : |d_s - 3| = {abs(S.spectral_dim_analytic(lam, 64*d**2) - 3):.6e}")

    # ------------------------------------------------------------------
    hr("S-7  numeric derivative vs analytic derivative")
    lam32 = S.torus_spectrum_discrete(32, L, 1.0)
    lo, hi = C_LOWER * (L / 32) ** 2, L**2 / C_UPPER
    prev = None
    for n in (41, 81, 161, 321):
        sg = np.logspace(np.log10(lo), np.log10(hi), n)
        ana = S.spectral_dim_analytic(lam32, sg)
        num = S.spectral_dim_numeric(lam32, sg)
        e = float(np.max(np.abs(ana[1:-1] - num[1:-1])))
        ratio = (prev / e) if prev else float("nan")
        print(f"  n={n:4d} : max|ana-num| = {e:.4e}   ratio vs previous = {ratio:.3f}")
        prev = e

    # ------------------------------------------------------------------
    hr("B1-03  analytic / ODE(Green) / PDE three-way check")
    kappa, alpha = 1.0, 1.0
    Ld, Nd = 120.0, 1200
    dxd = Ld / Nd
    xd = np.arange(Nd) * dxd
    print(f"{'f_c':>6} {'c_analytic':>14} {'c_ODE':>14} {'c_PDE':>14} "
          f"{'|ODE-ana|':>11} {'|PDE-ana|':>11}")
    for fc in (0.2, 0.3, 0.5, 0.65):
        c_ana = AC.wave_speed_exact(kappa, alpha, fc)
        r = AC.solve_traveling_wave_bvp(kappa, alpha, fc)
        c_ode = r["c"]
        f0 = AC.tanh_profile(xd - Ld / 2, kappa, alpha)
        snaps = AC.evolve_pde_1d(f0, dxd, 0.1, 100, kappa, alpha, fc, n_sub=8)
        ts, xs = [], []
        for t, f in snaps[20:]:
            xf, _ = AC.measure_front_position(xd, f)
            if np.isfinite(xf):
                ts.append(t); xs.append(xf)
        c_pde = float(np.polyfit(ts, xs, 1)[0]) if len(ts) >= 3 else float("nan")
        eo = abs(c_ode - c_ana)
        ep = abs(c_pde - c_ana)
        print(f"{fc:6.2f} {c_ana:+14.8f} {c_ode:+14.8f} {c_pde:+14.8f} "
              f"{eo:11.2e} {ep:11.2e}")

    print()
    print("Green identity pieces:")
    for fc in (0.2, 0.5, 0.8):
        r = AC.solve_traveling_wave_bvp(kappa, alpha, fc)
        I_Rq = quad(lambda p: AC.R(p, fc), 0.0, 1.0, epsabs=1e-15, epsrel=1e-14)[0]
        print(f"  f_c={fc}: I_R(quad)={r['I_R']:+.10f}  "
              f"closed form={(1-2*fc)/12:+.10f}  "
              f"I_P={r['I_P']:.10f}  c={r['c']:+.10f}")

    # ------------------------------------------------------------------
    hr("B1-03  critical radius")
    for fc in (0.3, 0.4, 0.49):
        print(f"  f_c={fc}: R_c(unit kappa=alpha) = "
              f"{AC.critical_radius_estimate(1.0, 1.0, fc):.6f}")

    hr("SUMMARY")


if __name__ == "__main__":
    t0 = time.perf_counter()
    main()
    print(f"\nwall clock: {time.perf_counter() - t0:.2f} s")
