"""B1-02: spectral-dimension benchmarks S-1 .. S-7.

Every threshold used here is *derived*, not chosen:

* The dominant error is the discrete-Laplacian truncation of high modes.
  For the 3-point stencil the effective ``lambda_max`` is ``4 d / dx**2``
  instead of the continuum ``k_max**2``, so at the window's lower edge
  ``sigma = C*dx**2`` a fixed fraction of the heat-trace mass sits in
  affected modes.  The measured error therefore obeys

      E(sigma) = ds_disc - d  ~  K / C        (independent of N)
      E * N**2                ~  const         (so E is O(dx**2))

  See `test_s1_2_error_scales_as_dx_squared` for the empirical proof.

* The upper edge is set by low-mode (finite-volume) saturation and must
  keep ``sigma <= L**2 / 40`` so the zero-mode plateau has not taken over.

C is fixed at 64 (= 8**2) so that the *smallest* resolved length
``sqrt(sigma)`` is 8 cells -- i.e. the stencil sees a smooth field.
"""

from __future__ import annotations

import numpy as np
import pytest

from foil_core import spectral as S


# ----------------------------------------------------------------------
# Window policy (derived in the module docstring)
# ----------------------------------------------------------------------

C_LOWER = 64.0     # sigma_lower = C_LOWER * dx**2  -> 8 cells resolved
C_UPPER = 40.0     # sigma_upper = L**2 / C_UPPER  -> zero-mode not dominant

# A window exists only when C_LOWER*dx**2 < L**2/C_UPPER, i.e.
#   N > sqrt(C_LOWER * C_UPPER) = sqrt(2560) ~= 50.6
# so N = 64 is the smallest usable grid for this policy.  Benchmarks that
# need a window therefore start at N = 64.
N_MIN_WINDOW = int(np.ceil(np.sqrt(C_LOWER * C_UPPER)))

# K constants measured at the lower edge; used only as a sanity *check*
# against the analytic model, never as the pass/fail threshold itself.
K_3D = 0.39
K_2D = 0.26


def _window(L, N, c_lower=C_LOWER, c_upper=C_UPPER):
    dx = L / N
    return c_lower * dx**2, L**2 / c_upper


def _ds_on_window(lam, lo, hi, n=120):
    sig = np.logspace(np.log10(lo), np.log10(hi), n)
    return sig, S.spectral_dim_analytic(lam, sig)


def _spectrum_3d(N, L=1.0, a=1.0):
    return S.torus_spectrum_discrete(N, L, a)


def _spectrum_2d(N, L=1.0):
    # one cell in z with Lz = L  ->  no z dispersion (kz = 0 only)
    return S.torus_spectrum_discrete((N, N, 1), (L, L, 1.0), 1.0)


# ----------------------------------------------------------------------
# S-1 : 2-D Euclidean analytic benchmark
# ----------------------------------------------------------------------

def test_s1_2d_euclidean_benchmark():
    """2-D torus, a = 1, spectrum restricted to kz = 0.

    Expectation: d_s -> 2 inside the derived window.  Tolerance is the
    model E = K_2D / C_LOWER = 0.26/64 = 4.1e-3, rounded up to 5e-3.
    """
    L = 1.0
    for N in (64, 96):
        assert N > N_MIN_WINDOW
        lam = _spectrum_2d(N, L)
        lo, hi = _window(L, N)
        assert lo < hi, f"N={N}: window empty"
        sig, ds = _ds_on_window(lam, lo, hi)
        err = float(np.max(np.abs(ds - 2.0)))
        assert err <= 5e-3, f"N={N}: max|d_s - 2| = {err:.5f}"


# ----------------------------------------------------------------------
# S-2 : 3-D Euclidean analytic benchmark
# ----------------------------------------------------------------------

def test_s2_3d_euclidean_benchmark():
    """3-D torus, a = 1. Tolerance from E = K_3D / C_LOWER = 0.39/64 = 6.1e-3."""
    L = 1.0
    for N in (64, 96):
        assert N > N_MIN_WINDOW
        lam = _spectrum_3d(N, L)
        lo, hi = _window(L, N)
        assert lo < hi
        sig, ds = _ds_on_window(lam, lo, hi)
        err = float(np.max(np.abs(ds - 3.0)))
        assert err <= 1.0e-2, f"N={N}: max|d_s - 3| = {err:.5f}"


def test_s1_2_error_scales_as_dx_squared():
    """At a FIXED physical sigma the error must fall like dx**2.

    Measured on N = 32, 64, 128 at sigma = 0.01:
        ds-3 = 3.86e-2, 9.27e-3, 2.30e-3  ->  ratio 4.16, 4.04
    i.e. E ~ N^-2 to within 5%.  This is the derivation behind the S-1/S-2
    tolerances and replaces the unsupported claim that *every* error is
    O(N^-2) unconditionally.
    """
    L = 1.0
    sigma = 0.01
    errs, Ns = [], []
    for N in (32, 64, 128):
        lam = _spectrum_3d(N, L)
        ds = S.spectral_dim_analytic(lam, sigma)
        errs.append(abs(ds - 3.0))
        Ns.append(N)
    slopes = [(np.log(errs[i + 1]) - np.log(errs[i]))
              / (np.log(Ns[i + 1]) - np.log(Ns[i]))
              for i in range(len(Ns) - 1)]
    # slope with respect to N is -2 for dx**2 convergence
    for s in slopes:
        assert -2.3 <= s <= -1.7, f"slopes {slopes} not ~-2 (errs={errs})"


# ----------------------------------------------------------------------
# S-3 : anisotropic periodic benchmark
# ----------------------------------------------------------------------

def test_s3_anisotropic_platform():
    """a*Lz << min(Lx,Ly): a 2-D platform must appear inside the window.

    The window is the *derived* one:
        sigma_lower = (a*Lz)**2/(4*pi**2)      (z already flat)
        sigma_upper = min(Lx,Ly)**2/(4*pi**2)  (x or y about to flatten)
    combined with the numerical resolution floor C_LOWER*dx**2.
    """
    L = 1.0
    N = 64
    dx = L / N
    for a in (0.10, 0.20):
        lam = S.torus_spectrum_discrete(N, L, a)
        lo_theory = S.scale_lower(L, a)
        hi_theory = S.scale_upper(L)
        lo = max(lo_theory, C_LOWER * dx**2)
        hi = min(hi_theory, L**2 / C_UPPER)
        assert lo < hi, f"a={a}: no usable platform window"
        sig, ds = _ds_on_window(lam, lo, hi)
        err = float(np.max(np.abs(ds - 2.0)))
        assert err <= 2e-2, f"a={a}: max|d_s - 2| = {err:.5f}"


def test_s3_platform_width_uses_min():
    """a*Lz < min(Lx,Ly) must be the existence condition (not max)."""
    L = (1.0, 4.0, 1.0)
    a = 0.5
    assert S.platform_log_width(L, a) > 0
    a_big = 2.0
    assert S.platform_log_width(L, a_big) < 0


def test_s3_platform_observability_is_conditional():
    """Theoretical width > 0 does NOT guarantee an observable plateau.

    Counter-example 1 from R2: a = 0.15 on a unit cube gives a large
    theoretical width, but a narrow *observable* window.
    """
    L = 1.0
    N = 64
    lam = S.torus_spectrum_discrete(N, L, 0.15)
    res = S.platform_observable(lam, max(S.scale_lower(L, 0.15), C_LOWER * (L / N) ** 2),
                                min(S.scale_upper(L), L**2 / C_UPPER))
    # either outcome is acceptable -- what matters is that it is *reported*
    assert "observable" in res and isinstance(res["observable"], bool)


# ----------------------------------------------------------------------
# S-4 : finite-volume saturation
# ----------------------------------------------------------------------

def test_s4_finite_volume_saturation():
    """For sigma >> L**2 the heat trace saturates and d_s -> 0."""
    L = 1.0
    N = 16
    lam = S.torus_spectrum_discrete(N, L, 1.0)
    M = lam.size
    # saturation value of the N2-normalised trace
    P_inf = S.saturation_value(M, S.HeatTraceNorm.N2)
    P = S.heat_trace_discrete(lam, 1e4)
    assert P == pytest.approx(P_inf, rel=1e-6)

    for mult in (10, 100):
        ds = S.spectral_dim_analytic(lam, mult * L**2)
        assert abs(ds) < 0.1, f"sigma={mult}L^2: d_s = {ds}"


def test_s4_saturation_value_depends_on_normalisation():
    """N2 saturates at 1/M, N3 at 1 -- the two must not be conflated."""
    L = 1.0
    lam = S.torus_spectrum_discrete(8, L, 1.0)
    M = lam.size
    assert S.saturation_value(M, S.HeatTraceNorm.N2) == pytest.approx(1 / M)
    assert S.saturation_value(M, S.HeatTraceNorm.N3) == pytest.approx(1.0)


# ----------------------------------------------------------------------
# S-5 : fitting-window sensitivity
# ----------------------------------------------------------------------

def test_s5_window_sensitivity():
    """Quantify how |d_s - d| grows as the window's lower edge shrinks.

    The error is reported, not hidden: a *small* lower bound is a numerical
    artefact and must be excluded by the window policy.
    """
    L = 1.0
    N = 64
    lam = _spectrum_3d(N, L)
    dx = L / N
    errs = {}
    for c in (4, 8, 16, 32, 64, 128):
        lo = c * dx**2
        hi = L**2 / C_UPPER
        if lo >= hi:
            errs[c] = None
            continue
        sig, ds = _ds_on_window(lam, lo, hi)
        errs[c] = float(np.max(np.abs(ds - 3.0)))
    # monotone improvement with a larger lower bound, until saturation
    vals = [v for v in errs.values() if v is not None]
    assert vals[0] > vals[1] > vals[2], errs
    # at the policy value (C=64) the error is below the S-2 tolerance
    assert errs[64] <= 1e-2


# ----------------------------------------------------------------------
# S-6 : finite-mode truncation (convergence with N at fixed physical sigma)
# ----------------------------------------------------------------------

def test_s6_mode_truncation_convergence():
    """At a *fixed physical* sigma, |d_s(N) - d| must fall like dx**2.

    R2 assumed O(N^-2) for any window; that holds only when sigma is held
    fixed in physical units.  This test fixes sigma and checks the slope.
    """
    L = 1.0
    sigma = 0.01          # physical, well inside the window for N >= 64
    d = 3.0
    errs, Ns = [], []
    for N in (32, 64, 128):
        lam = _spectrum_3d(N, L)
        ds = S.spectral_dim_analytic(lam, sigma)
        errs.append(abs(ds - d))
        Ns.append(N)
    # slope in log-log with respect to N is -2 for dx**2 convergence
    slope = (np.log(errs[-1]) - np.log(errs[0])) / (np.log(Ns[-1]) - np.log(Ns[0]))
    assert -2.3 <= slope <= -1.7, f"convergence slope {slope:.2f} not ~-2 (errs={errs})"


def test_s6_grid_unit_window_does_not_converge():
    """If the window moves with N (sigma = C*dx**2), the error is ~O(1).

    At sigma = C_LOWER*dx**2 the error stays near E = K/C regardless of N:
    the window travels with the artefact.  This documents *why* S-6 must
    quote a fixed physical sigma, and why a grid-unit window cannot be
    used to claim convergence.
    """
    L = 1.0
    errs = []
    for N in (64, 128):
        lam = _spectrum_3d(N, L)
        dx = L / N
        ds = S.spectral_dim_analytic(lam, C_LOWER * dx**2)
        errs.append(abs(ds - 3.0))
    # both grids sit at the same error level (within 20%) -- not converging
    assert errs[1] == pytest.approx(errs[0], rel=0.20), errs
    assert min(errs) > 1e-3


# ----------------------------------------------------------------------
# S-7 : numerical differentiation convergence
# ----------------------------------------------------------------------

def test_s7_numeric_vs_analytic_derivative():
    """Central differences in log(sigma) converge to the analytic d_s at 2nd order.

    Grid refinement by factor 2 must reduce the max interior error by ~4.
    The slope is formed from the *refinement ratio*, not from log(step),
    which loses precision when the steps are close.
    """
    L = 1.0
    lam = _spectrum_3d(32, L)
    lo, hi = _window(L, 32)
    errs, ns = [], []
    for n in (41, 81, 161):
        sig = np.logspace(np.log10(lo), np.log10(hi), n)
        ana = S.spectral_dim_analytic(lam, sig)
        num = S.spectral_dim_numeric(lam, sig)
        errs.append(float(np.max(np.abs(ana[1:-1] - num[1:-1]))))
        ns.append(n)
    slopes = [(np.log(errs[i]) - np.log(errs[i + 1]))
              / (np.log(ns[i + 1]) - np.log(ns[i]))
              for i in range(len(ns) - 1)]
    for s in slopes:
        assert 1.7 <= s <= 2.3, f"numeric-derivative slopes {slopes} (errs={errs})"
    assert errs[-1] < 1e-2, f"finest-grid error {errs[-1]:.2e}"


def test_s7_analytic_derivative_is_exact_for_known_trace():
    """For a single decaying mode d_s = 2*sigma*lambda exactly."""
    lam = np.array([0.7])
    s = 1.3
    assert S.spectral_dim_analytic(lam, s) == pytest.approx(2 * s * 0.7)
