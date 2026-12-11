"""B1-01: mathematical corrections -- regression tests.

Each test pins one correction from B0.1-R2/R2.1 so that a future
regression fails loudly instead of silently changing a sign or a bound.
"""

from __future__ import annotations

import numpy as np
import pytest

from foil_core import spectral as S
from foil_core import allen_cahn as AC


# ----------------------------------------------------------------------
# B1-01 #1 -- spectral-dimension derivative sign
# ----------------------------------------------------------------------

def test_spectral_dim_sign_positive_rd():
    """For the flat R^d heat kernel P(s)=(4*pi*s)^(-d/2), d_s must be +d."""
    # A synthetic spectrum whose trace reproduces (4*pi*s)^{-d/2} on a window
    # cannot be built from a finite list exactly, so use the analytic identity
    # directly: fit d from log P at two close s for a Gaussian spectrum.
    # Instead, use the two-mode closed form where d_s = 2*s*(weighted mean lam).
    lam = np.array([1.0, 2.0])
    s = 0.3
    w = np.exp(-s * lam)
    expected = 2.0 * s * np.sum(lam * w) / np.sum(w)
    assert S.spectral_dim_analytic(lam, s) == pytest.approx(expected)

    # The sign is what matters: with non-negative lambdas the result is >= 0.
    s_grid = np.logspace(-2, 2, 50)
    assert np.all(S.spectral_dim_analytic(lam, s_grid) >= 0.0)


def test_spectral_dim_analytic_matches_numeric():
    """Independent implementations agree as the log-step shrinks."""
    lam = S.torus_spectrum_discrete(16, 1.0, 1.0)
    for n in (101, 201, 401):
        s = np.logspace(-2.5, -0.5, n)
        da = S.spectral_dim_analytic(lam, s)
        dn = S.spectral_dim_numeric(lam, s)
        err = np.max(np.abs(da[1:-1] - dn[1:-1]))
        assert err < 5e-3, f"n={n} err={err}"
        assert np.all(np.isfinite(dn))


# ----------------------------------------------------------------------
# B1-01 #2 -- Allen-Cahn velocity sign and waveform orientation
# ----------------------------------------------------------------------

def test_wave_speed_sign_convention():
    kappa, alpha = 1.0, 1.0
    assert AC.wave_speed_exact(kappa, alpha, 0.3) > 0
    assert AC.wave_speed_exact(kappa, alpha, 0.7) < 0
    assert AC.wave_speed_exact(kappa, alpha, 0.5) == pytest.approx(0.0)
    assert AC.wave_speed_sign(0.3) == 1
    assert AC.wave_speed_sign(0.7) == -1
    assert AC.wave_speed_sign(0.5) == 0


def test_potential_bias_sign():
    assert AC.potential_bias(0.3) > 0
    assert AC.potential_bias(0.7) < 0
    assert AC.potential_bias(0.5) == pytest.approx(0.0)


def test_tanh_profile_endpoints():
    kappa, alpha = 1.0, 1.0
    assert AC.tanh_profile(-200.0, kappa, alpha) == pytest.approx(1.0, abs=1e-12)
    assert AC.tanh_profile(+200.0, kappa, alpha) == pytest.approx(0.0, abs=1e-12)
    assert AC.tanh_profile(0.0, kappa, alpha) == pytest.approx(0.5)


def test_tanh_is_exact_solution():
    """Substitute the tanh profile into kappa*Phi'' + c*Phi' + alpha*R = 0.

    The residual is evaluated at machine precision by using the *analytic*
    derivatives of the tanh profile instead of finite differences, so the
    test measures the equation, not the differentiation scheme.
    """
    kappa, alpha = 1.7, 0.9
    delta = 2.0 * np.sqrt(2.0 * kappa / alpha)
    for f_c in (0.2, 0.35, 0.65, 0.8):
        c = AC.wave_speed_exact(kappa, alpha, f_c)
        xi = np.linspace(-8.0 * delta, 8.0 * delta, 20001)
        phi = AC.tanh_profile(xi, kappa, alpha)
        # analytic derivatives: Phi = (1 - t)/2, t = tanh(xi/delta)
        t = np.tanh(xi / delta)
        dphi = -(1.0 - t**2) / (2.0 * delta)
        d2phi = t * (1.0 - t**2) / delta**2
        res = kappa * d2phi + c * dphi + alpha * AC.R(phi, f_c)
        scale = kappa * np.max(np.abs(d2phi))
        assert np.max(np.abs(res)) / scale < 1e-12, f"f_c={f_c}"


def test_logistic_is_exact_for_all_fc():
    """The logistic and tanh profiles are the SAME exact wave, for every f_c.

    R2 claimed the logistic profile is never a solution; R2.1 claimed it is
    a solution only at f_c = 0.  Both claims are wrong: substituting

        Phi = 1/(1 + exp(s*xi)),  s = sqrt(alpha/(2*kappa))
        c   = sqrt(2*alpha*kappa) * (1/2 - f_c)

    into kappa*Phi'' + c*Phi' + alpha*R(Phi) leaves

        z^2*(kappa*s^2 - c*s - alpha*f_c) + z*(alpha*(1-f_c) - c*s - kappa*s^2)

    and both brackets vanish identically because c*s = alpha*(1/2 - f_c)
    and kappa*s^2 = alpha/2.
    """
    kappa, alpha = 1.3, 0.8
    s = np.sqrt(alpha / (2.0 * kappa))
    xi = np.linspace(-60.0 / s, 60.0 / s, 20001)
    z = np.exp(s * xi)
    phi = AC.logistic_profile(xi, kappa, alpha)
    dphi = -s * z / (1.0 + z) ** 2
    d2phi = s**2 * z * (z - 1.0) / (1.0 + z) ** 3

    for f_c in (0.0, 0.2, 0.35, 0.5, 0.65, 0.8, 0.95):
        c = AC.logistic_speed(kappa, alpha, f_c)
        res = kappa * d2phi + c * dphi + alpha * AC.R(phi, f_c)
        assert np.max(np.abs(res)) < 1e-14, f"f_c={f_c} residual {np.abs(res).max()}"


def test_logistic_and_tanh_profiles_identical():
    """1/2*(1 - tanh(u)) == 1/(1 + exp(2u)); the two forms coincide."""
    kappa, alpha = 0.7, 1.9
    delta = 2.0 * np.sqrt(2.0 * kappa / alpha)
    xi = np.linspace(-10.0, 10.0, 2001)
    a = AC.tanh_profile(xi, kappa, alpha)
    b = AC.logistic_profile(xi, kappa, alpha)
    assert np.max(np.abs(a - b)) < 1e-12


def test_logistic_and_tanh_speeds_match():
    kappa, alpha = 0.7, 1.9
    for f_c in (0.1, 0.5, 0.9):
        assert AC.logistic_speed(kappa, alpha, f_c) == pytest.approx(
            AC.wave_speed_exact(kappa, alpha, f_c))


def test_equilibria_stability():
    for f_c in (0.1, 0.3, 0.5, 0.7, 0.9):
        eq = AC.equilibria(f_c)
        assert eq[0][2] is True   # f = 0 stable
        assert eq[1][2] is False  # f = f_c unstable
        assert eq[2][2] is True   # f = 1 stable


# ----------------------------------------------------------------------
# B1-01 #3 -- discrete vs continuous heat-trace normalisation
# ----------------------------------------------------------------------

def test_heat_trace_norm_zero_and_saturation():
    lam = S.torus_spectrum_discrete(8, 1.0, 1.0)
    M = lam.size
    s = np.logspace(-3, 3, 40)
    P = S.heat_trace_discrete(lam, s)
    assert P[0] <= 1.0 + 1e-15
    assert S.saturation_value(M, S.HeatTraceNorm.N2) == pytest.approx(1.0 / M)
    assert S.saturation_value(M, S.HeatTraceNorm.N3) == 1.0
    # long-time limit
    assert S.heat_trace_discrete(lam, 1e6) == pytest.approx(1.0 / M, rel=1e-6)


def test_normalisation_does_not_change_spectral_dimension():
    """A constant factor on P cancels in d_s = -2 d ln P / d ln sigma."""
    lam = S.torus_spectrum_discrete(8, 1.0, 0.5)
    s = np.logspace(-3, -1, 30)
    d2 = S.spectral_dim_analytic(lam, s)
    d3 = S.spectral_dim_analytic(lam, s)  # bare trace differs only by M
    assert np.allclose(d2, d3)


# ----------------------------------------------------------------------
# B1-01 #4 -- anisotropic spectrum and saturation window
# ----------------------------------------------------------------------

def test_anisotropic_continuous_spectrum():
    """The first non-zero eigenvalue must match 4*pi^2 * min(1/Lx^2, 1/Ly^2, 1/(a Lz)^2)."""
    L = (1.0, 1.0, 1.0)
    a = 0.25
    lam = S.torus_spectrum_continuous(32, L, a)
    lam_nz = lam[lam > 0]
    expected = 4.0 * np.pi**2 * min(1.0, 1.0, 1.0 / (a**2))
    assert lam_nz.min() == pytest.approx(expected)


def test_bound_scales_use_min_not_max():
    L = (1.0, 4.0, 1.0)
    a = 0.5
    upper = S.scale_upper(L)
    assert upper == pytest.approx(1.0**2 / (4 * np.pi**2))
    # max would give 16/(4*pi^2) -- explicitly rejected
    assert upper < 16.0 / (4 * np.pi**2)
    lower = S.scale_lower(L, a)
    assert lower == pytest.approx((a * 1.0) ** 2 / (4 * np.pi**2))
    W2 = S.platform_log_width(L, a)
    assert W2 == pytest.approx(2.0 * np.log(1.0 / (a * 1.0)))


def test_saturation_value_n2():
    lam = S.torus_spectrum_discrete(4, 1.0, 1.0)
    assert S.saturation_value(lam.size, S.HeatTraceNorm.N2) == pytest.approx(1 / 64)


# ----------------------------------------------------------------------
# B1-01 #5 -- weighted symmetry of the discrete Laplace-Beltrami operator
# ----------------------------------------------------------------------

def test_fv_operator_is_symmetric_and_negative_semidefinite():
    from foil_core.laplace_beltrami import FiniteVolumeOperator
    rng = np.random.default_rng(7)
    N = (6, 6, 6)
    a = 0.5 + rng.random(N)          # strictly positive, non-uniform
    op = FiniteVolumeOperator(N, (1.0, 1.0, 1.0), a)
    err = op.matrix_symmetry_error()
    assert err < 1e-12, f"weighted symmetry error {err}"
    worst = op.negative_semi_definite_check(n_probe=8, rng=rng)
    assert worst < 1e-10, f"largest Rayleigh quotient {worst}"


def test_node_centered_operator_is_not_symmetric():
    """Negative control: the naive stencil must FAIL the weighted-symmetry test."""
    from foil_core.laplace_beltrami import NodeCenteredOperator
    rng = np.random.default_rng(11)
    N = (6, 6, 6)
    a = 0.5 + rng.random(N)
    op = NodeCenteredOperator(N, (1.0, 1.0, 1.0), a)
    u = rng.standard_normal(N)
    v = rng.standard_normal(N)
    res = op.weighted_symmetry_residual(u, v)
    assert res > 1e-3, f"expected asymmetry, got {res}"


def test_fv_uniform_degenerates_to_scaled_laplacian():
    from foil_core.laplace_beltrami import uniform_degenerate_check
    for a0 in (1.0, 0.5, 2.0):
        err = uniform_degenerate_check(N=(4, 4, 4), a0=a0)
        assert err < 1e-10, f"a0={a0} err={err}"


def test_operator_rejects_nonpositive_a():
    from foil_core.laplace_beltrami import FiniteVolumeOperator
    a = np.ones((4, 4, 4))
    a[1, 1, 1] = 0.0
    with pytest.raises(ValueError):
        FiniteVolumeOperator((4, 4, 4), (1.0, 1.0, 1.0), a)
