"""B1-03: Allen-Cahn analytic / ODE / PDE three-way cross-validation.

Three *independent* routes to the plane-wave speed are compared:

1. ANALYTIC  -- the closed form ``sqrt(2*alpha*kappa)*(1/2 - f_c)`` together
   with the exact tanh profile (substituted into the ODE).
2. ODE       -- the Green/energy identity ``c = alpha*I_R/I_P``, where
   ``I_R = integral_0^1 R dPhi`` and ``I_P = integral Phi'^2 dxi`` are
   evaluated by numerical quadrature.  It does not use the closed form.
3. PDE       -- a spectral Strang-split evolution of the full 1-D
   equation; the front position is measured and linearly fitted.

The PDE measurement never defines the reference: the reference is the
analytic value, and the ODE route must independently reproduce it.

Tolerances
----------
* ODE vs analytic: 1e-6.  ``I_R`` is a smooth polynomial integral and
  ``I_P`` is a smooth integrand, so quadrature reaches ~1e-10; 1e-6 is a
  10^4 safety margin over the observed 5e-10.
* PDE vs analytic: 1e-3.  The front position is measured by linear
  interpolation to level 0.5, which is O(dx**2) accurate; at dx = 0.1 and
  a 120-unit run this gives ~1e-6, so 1e-3 is conservative and still
  meaningful.
"""

from __future__ import annotations

import numpy as np
import pytest
from scipy.integrate import quad

from foil_core import allen_cahn as AC

TOL_ODE = 1e-6
TOL_PDE = 1e-3


# ----------------------------------------------------------------------
# Route 1: analytic
# ----------------------------------------------------------------------

def test_b3_analytic_speed_formula():
    kappa, alpha = 1.0, 1.0
    assert AC.wave_speed_exact(kappa, alpha, 0.5) == pytest.approx(0.0)
    # sqrt(2*alpha*kappa) * (1/2 - f_c)
    assert AC.wave_speed_exact(kappa, alpha, 0.2) == pytest.approx(
        np.sqrt(2.0) * 0.3)
    assert AC.wave_speed_exact(kappa, alpha, 0.0) == pytest.approx(
        np.sqrt(2.0) * 0.5)


def test_b3_tanh_satisfies_ode_at_machine_precision():
    """Direct substitution into kappa*Phi'' + c*Phi' + alpha*R(Phi) = 0."""
    kappa, alpha = 1.7, 0.9
    delta = 2.0 * np.sqrt(2.0 * kappa / alpha)
    xi = np.linspace(-8 * delta, 8 * delta, 20001)
    for f_c in (0.2, 0.35, 0.65, 0.8):
        c = AC.wave_speed_exact(kappa, alpha, f_c)
        phi = AC.tanh_profile(xi, kappa, alpha)
        t = np.tanh(xi / delta)
        dphi = -(1.0 - t**2) / (2.0 * delta)
        d2phi = t * (1.0 - t**2) / delta**2
        res = kappa * d2phi + c * dphi + alpha * AC.R(phi, f_c)
        assert np.max(np.abs(res)) < 1e-12


# ----------------------------------------------------------------------
# Route 2: ODE Green identity
# ----------------------------------------------------------------------

def test_b3_I_R_matches_closed_form():
    """The quadrature of integral_0^1 R must reproduce (1-2 f_c)/12."""
    for f_c in (0.0, 0.2, 0.35, 0.5, 0.65, 0.9):
        I_R = quad(lambda p: AC.R(p, f_c), 0.0, 1.0,
                   epsabs=1e-15, epsrel=1e-14)[0]
        assert I_R == pytest.approx((1.0 - 2.0 * f_c) / 12.0, abs=1e-14)


def test_b3_ode_green_identity_matches_analytic():
    """The Green identity c = alpha*I_R/I_P reproduces the closed form."""
    for kappa, alpha, f_c in ((1.0, 1.0, 0.2), (1.0, 1.0, 0.35),
                              (0.5, 2.0, 0.3), (2.0, 0.5, 0.7),
                              (1.5, 1.5, 0.45), (1.0, 1.0, 0.5)):
        r = AC.solve_traveling_wave_bvp(kappa, alpha, f_c)
        c_exact = AC.wave_speed_exact(kappa, alpha, f_c)
        assert r["converged"]
        if abs(c_exact) < 1e-12:
            assert abs(r["c"]) < 1e-9
        else:
            assert abs(r["c"] - c_exact) / abs(c_exact) < TOL_ODE, (
                f"{kappa},{alpha},{f_c}: c_ode={r['c']} c_exact={c_exact}")


def test_b3_ode_speed_is_zero_at_maxwell_point():
    r = AC.solve_traveling_wave_bvp(1.0, 1.0, 0.5)
    assert abs(r["c"]) < 1e-9


# ----------------------------------------------------------------------
# Route 3: PDE
# ----------------------------------------------------------------------

def _measure_speed(f_c, kappa=1.0, alpha=1.0, L=120.0, N=1200,
                   dt=0.1, n_steps=100, n_sub=8, skip=20):
    dx = L / N
    x = np.arange(N) * dx
    f0 = AC.tanh_profile(x - L / 2.0, kappa, alpha)
    snaps = AC.evolve_pde_1d(f0, dx, dt, n_steps, kappa, alpha, f_c,
                             n_sub=n_sub)
    ts, xs = [], []
    for t, f in snaps[skip:]:
        xf, _ = AC.measure_front_position(x, f)
        if np.isfinite(xf):
            ts.append(t)
            xs.append(xf)
    assert len(ts) >= 3, f"f_c={f_c}: front not tracked"
    return float(np.polyfit(ts, xs, 1)[0]), snaps


@pytest.mark.parametrize("f_c", [0.2, 0.3, 0.65])
def test_b3_pde_speed_matches_exact(f_c):
    """PDE-measured front speed vs the analytic value (independent)."""
    c_meas, _ = _measure_speed(f_c)
    c_exact = AC.wave_speed_exact(1.0, 1.0, f_c)
    assert abs(c_meas - c_exact) / abs(c_exact) < TOL_PDE, (
        f"f_c={f_c}: c_pde={c_meas:.8f} c_exact={c_exact:.8f}")


def test_b3_pde_front_is_stationary_at_maxwell_point():
    """At f_c = 1/2 the front does not translate (c = 0)."""
    c_meas, _ = _measure_speed(0.5)
    assert abs(c_meas) < 1e-6, f"c_pde={c_meas}"


def test_b3_pde_travels_in_the_correct_direction():
    """f_c < 1/2 -> f=1 grows to +x (c>0); f_c > 1/2 -> it recedes (c<0)."""
    c_lo, _ = _measure_speed(0.2)
    c_hi, _ = _measure_speed(0.8)
    assert c_lo > 0, c_lo
    assert c_hi < 0, c_hi


def test_b3_pde_field_stays_in_bounds():
    """Without any clamping the field must remain inside [0, 1]."""
    _, snaps = _measure_speed(0.3)
    fs = np.array([f for _, f in snaps])
    assert fs.min() >= -1e-10, f"min = {fs.min()}"
    assert fs.max() <= 1.0 + 1e-10, f"max = {fs.max()}"


def test_b3_pde_grid_convergence():
    """Refining the mesh must not change the measured speed beyond tolerance."""
    c1, _ = _measure_speed(0.3, L=120.0, N=600)
    c2, _ = _measure_speed(0.3, L=120.0, N=1200)
    c_exact = AC.wave_speed_exact(1.0, 1.0, 0.3)
    assert abs(c1 - c2) / abs(c_exact) < 1e-4, (c1, c2)


# ----------------------------------------------------------------------
# Three-way summary
# ----------------------------------------------------------------------

def test_b3_three_way_agreement():
    """Analytic, ODE (Green identity) and PDE agree on the same speed.

    This is the headline B1-03 acceptance test: three routes that share
    no code path must land on the same number.
    """
    kappa, alpha = 1.0, 1.0
    for f_c in (0.2, 0.3):
        c_exact = AC.wave_speed_exact(kappa, alpha, f_c)
        c_ode = AC.solve_traveling_wave_bvp(kappa, alpha, f_c)["c"]
        c_pde, _ = _measure_speed(f_c, kappa=kappa, alpha=alpha)

        assert abs(c_ode - c_exact) / abs(c_exact) < TOL_ODE
        assert abs(c_pde - c_exact) / abs(c_exact) < TOL_PDE
        assert abs(c_pde - c_ode) / abs(c_exact) < TOL_PDE


# ----------------------------------------------------------------------
# Critical radius
# ----------------------------------------------------------------------

def test_b3_critical_radius_scales_and_diverges():
    """R_c ~ sqrt(kappa/alpha)/(1-2 f_c) and diverges at the Maxwell point."""
    kappa, alpha = 1.0, 1.0
    R_close = AC.critical_radius_estimate(kappa, alpha, 0.4)   # 1-2f_c = 0.2
    R_far = AC.critical_radius_estimate(kappa, alpha, 0.3)     # 1-2f_c = 0.4
    # closer to the Maxwell point -> larger critical radius
    assert R_close > R_far
    # exact ratio from the (1-2f_c) factor
    assert R_close / R_far == pytest.approx(0.4 / 0.2)
    assert AC.critical_radius_estimate(kappa, alpha, 0.5) == np.inf

    # kappa scaling: R_c ~ sqrt(kappa)
    Ra = AC.critical_radius_estimate(1.0, 1.0, 0.3)
    Rb = AC.critical_radius_estimate(4.0, 1.0, 0.3)
    assert Rb / Ra == pytest.approx(2.0)


def test_b3_critical_radius_near_maxwell_is_large():
    """Close to f_c = 1/2 the critical radius grows without bound."""
    R_near = AC.critical_radius_estimate(1.0, 1.0, 0.49)   # 1-2f_c = 0.02
    R_far = AC.critical_radius_estimate(1.0, 1.0, 0.30)    # 1-2f_c = 0.40
    # ratio is exactly 20 by the formula; require at least that
    assert R_near >= 20.0 * R_far * (1 - 1e-12)
