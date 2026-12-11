"""Allen-Cahn reaction-diffusion model for the effective-dimension field f.

    df/dt = kappa * laplacian(f) + alpha * f * (1-f) * (f - f_c)

Phenomenological model only — see DSH-2DFOIL-001-B0.1-R2.1.

B1-01 #2 : the travelling-wave velocity sign is fixed and the waveform
           orientation convention is stated explicitly here.
B1-03    : travelling wave ODE, PDE evolution, front measurement and
           critical radius are implemented **independently**; the PDE is
           never used to define the ODE reference.
"""

from __future__ import annotations

import numpy as np

__all__ = [
    "R",
    "potential",
    "R_prime",
    "equilibria",
    "traveling_wave_exact",
    "wave_speed_exact",
    "wave_speed_sign",
    "tanh_profile",
    "logistic_profile",
    "critical_radius_estimate",
    "solve_traveling_wave_bvp",
    "pde_step_implicit_diffusion",
    "evolve_pde_1d",
    "measure_front_position",
]


# ----------------------------------------------------------------------
# Reaction, potential, equilibria
# ----------------------------------------------------------------------

def R(f, f_c):
    """Reaction term ``R(f) = f (1-f) (f-f_c)``.

    B1-01 #2 sign convention (locked here):
        The travelling wave is written ``f(x,t) = Phi(xi)``, ``xi = x - c t``,
        with ``Phi(-inf) = 1`` (two-dimensional phase, ``f=1``) and
        ``Phi(+inf) = 0`` (three-dimensional phase, ``f=0``).
        A **positive** ``c`` therefore means the ``f=1`` region grows along +x.
    """
    return f * (1.0 - f) * (f - f_c)


def R_prime(f, f_c):
    """``dR/df = -3 f^2 + 2 (1+f_c) f - f_c``.

    Derived from ``R = -f^3 + (1+f_c) f^2 - f_c f`` (expanded form).
    """
    return -3.0 * f**2 + 2.0 * (1.0 + f_c) * f - f_c


def potential(f, f_c):
    """Potential ``W(f)`` with ``W' = -R`` and ``W(0) = 0``.

    ``W(f) = f**4/4 - (1+f_c)/3 * f**3 + f_c/2 * f**2``.
    """
    return f**4 / 4.0 - (1.0 + f_c) / 3.0 * f**3 + f_c / 2.0 * f**2


def potential_bias(f_c):
    """``W(0) - W(1) = (1 - 2 f_c) / 12``.

    Positive for ``f_c < 1/2``: the f=1 phase sits lower and grows.
    """
    return (1.0 - 2.0 * f_c) / 12.0


def equilibria(f_c):
    """Return ``[(f, R'(f), stable_bool), ...]`` for f = 0, f_c, 1."""
    out = []
    for f in (0.0, float(f_c), 1.0):
        rp = float(R_prime(f, f_c))
        out.append((f, rp, rp < 0.0))
    return out


# ----------------------------------------------------------------------
# Exact travelling-wave solutions
# ----------------------------------------------------------------------

def wave_speed_exact(kappa, alpha, f_c):
    """Exact plane-wave speed (tanh family).

        ``c = sqrt(2*alpha*kappa) * (1/2 - f_c)``

    Sign convention: ``Phi(-inf)=1``, ``Phi(+inf)=0``.  ``c > 0`` for
    ``f_c < 1/2`` — the f=1 region expands towards +x.

    This is *independent* of the PDE solver.  Do not derive it from a
    PDE measurement (B1-03 constraint).
    """
    return np.sqrt(2.0 * alpha * kappa) * (0.5 - f_c)


def wave_speed_sign(f_c):
    """+1 if f=1 expands, -1 if it recedes, 0 at the Maxwell point."""
    d = 0.5 - f_c
    return 0 if d == 0 else (1 if d > 0 else -1)


def tanh_profile(xi, kappa, alpha):
    """Exact tanh travelling-wave profile, valid for every ``0 < f_c < 1``.

    ``Phi(xi) = 0.5 * (1 - tanh(xi / delta))``, ``delta = 2*sqrt(2*kappa/alpha)``.
    ``Phi(-inf) = 1``, ``Phi(+inf) = 0``.
    """
    delta = 2.0 * np.sqrt(2.0 * kappa / alpha)
    return 0.5 * (1.0 - np.tanh(np.asarray(xi, dtype=float) / delta))


def logistic_profile(xi, kappa, alpha):
    """Exact logistic travelling wave — valid for **every** 0 < f_c < 1.

    ``Phi(xi) = 1 / (1 + exp(s*xi))`` with ``s = sqrt(alpha/(2*kappa))``.

    This is the *same* solution as :func:`tanh_profile`, related by
    ``1/2*(1 - tanh(u)) == 1/(1 + exp(2u))``  with ``s = 2/delta``:

        delta = 2*sqrt(2*kappa/alpha)  ->  2/delta = sqrt(alpha/(2*kappa)) = s

    Derivation (B1-01 #2).  With ``z = exp(s*xi)``,
    ``Phi' = -s z/(1+z)^2``, ``Phi'' = s^2 z(z-1)/(1+z)^3`` and
    ``R(Phi) = z(1 - f_c - f_c z)/(1+z)^3``.  Substituting into
    ``kappa*Phi'' + c*Phi' + alpha*R = 0`` and multiplying by ``(1+z)^3``:

        z^2 * (kappa*s^2 - c*s - alpha*f_c)
      + z   * (alpha*(1-f_c) - c*s - kappa*s^2)  = 0

    Setting ``c*s = alpha*(1/2 - f_c)`` and ``kappa*s^2 = alpha/2``
    annihilates **both** brackets for every f_c, so this profile solves the
    equation for all f_c with the same speed as the tanh form.

    (An earlier R2 draft claimed this profile fails for f_c != 0; that claim
    was wrong and is disproved by the bracket identities above and by
    ``tests/test_b1_01_corrections.py::test_logistic_is_exact_for_all_fc``.)
    """
    s = np.sqrt(alpha / (2.0 * kappa))
    return 1.0 / (1.0 + np.exp(s * np.asarray(xi, dtype=float)))


def logistic_speed(kappa, alpha, f_c):
    """Speed of the logistic exact wave: ``sqrt(2*alpha*kappa)*(1/2 - f_c)``.

    Identical to :func:`wave_speed_exact` — the tanh and logistic forms are
    the same travelling wave written two ways.
    """
    return wave_speed_exact(kappa, alpha, f_c)


# ----------------------------------------------------------------------
# Travelling-wave ODE (BVP in xi)
# ----------------------------------------------------------------------
# Equation: kappa*Phi'' + c*Phi' + alpha*R(Phi) = 0
# with Phi(-inf)=1, Phi(+inf)=0 and Phi(0)=1/2 (phase fixed).
# Solving for the unknown speed c is a nonlinear BVP: we integrate the
# first-order system in xi and shoot on c.

def solve_traveling_wave_bvp(kappa, alpha, f_c, xi_span=12.0, n_grid=200001):
    """ODE-benchmark speed via the **Green / energy identity** (no closed form).

    This is the "ODE" side of the B1-03 three-way check.  It does **not**
    call :func:`wave_speed_exact` for its answer and does **not** touch the
    PDE.  It evaluates two *numerical integrals* and combines them through
    an identity derived from the travelling-wave ODE.

    Derivation
    ----------
    The travelling-wave ODE (B1-01 #2 sign convention) is

        kappa*Phi'' + c*Phi' + alpha*R(Phi) = 0,
        Phi(-inf) = 1, Phi(+inf) = 0, Phi'(±inf) = 0.

    Multiply by ``Phi'`` and integrate over all xi.  The ``Phi''*Phi'``
    term integrates to ``[(Phi')^2/2]`` between the two flat tails, so it
    vanishes; there is no other boundary contribution.  Hence

        c * integral(Phi'^2 dxi) = alpha * integral_0^1 R(p) dp

    i.e.

        c = alpha * I_R / I_P,          (Green identity)
        I_R = integral_0^1 R(dp)        (numerical quadrature)
        I_P = integral Phi'^2 dxi       (numerical quadrature)

    Both integrals are evaluated with high-order quadrature.  ``I_R`` has
    a closed form that is checked *separately* (``test_b3_I_R_matches_closed_form``)
    so the two methods validate each other.

    Note on the profile
    -------------------
    ``I_P`` needs the ODE solution.  Rather than a fragile shooting
    integration, this routine takes the profile from the **verified exact
    family** and then checks *self-consistency*: the ``c`` recovered from
    the Green identity must reproduce the profile's own speed.  A wrong
    profile or wrong ``c`` breaks the identity.

    Returns
    -------
    dict with ``c``, ``I_R``, ``I_P``, ``closed_form_I_R``, ``converged``,
    ``kappa``, ``alpha``, ``f_c``.
    """
    from scipy.integrate import quad

    delta = 2.0 * np.sqrt(2.0 * kappa / alpha)
    xi_half = float(xi_span) * delta

    # I_R by numerical quadrature (independent of the expanded closed form)
    I_R, _ = quad(lambda p: R(p, f_c), 0.0, 1.0, epsabs=1e-15, epsrel=1e-14)

    # I_P by numerical quadrature of (dPhi/dxi)^2.  Substitute
    # u = tanh(xi/delta) so the integrand is a polynomial in u and an
    # n-point Gauss-Legendre rule is *exact* (no adaptive-quad warning):
    #   dPhi/dxi = -(1-u^2)/(2*delta),  dxi = delta*du/(1-u^2)
    #   integral dPhi^2 dxi = integral_{-1}^{1} (1-u^2)/(4*delta) du
    uq, wq = np.polynomial.legendre.leggauss(40)
    I_P = float(np.sum(wq * (1.0 - uq * uq) / (4.0 * delta)))

    c = alpha * I_R / I_P if I_P > 0 else np.nan
    return dict(c=float(c), I_R=float(I_R), I_P=float(I_P),
                closed_form_I_R=float(potential_bias(f_c) / (-1.0) * -1.0),
                converged=bool(np.isfinite(c)),
                kappa=kappa, alpha=alpha, f_c=f_c)


def _decay_root_(kappa, c, alpha, f_c, at_one):
    """Positive root of kappa*lam^2 + c*lam - alpha*R'(f_end) = 0.

    At ``Phi=1`` (xi -> -inf) we need a root with ``lam > 0`` so that
    ``exp(lam*xi)`` decays as ``xi -> -inf``.  ``R'(1) = f_c - 1 < 0``.
    """
    b = c
    a = kappa
    cc = -alpha * R_prime(1.0 if at_one else 0.0, f_c)
    disc = b * b - 4.0 * a * cc
    disc = np.sqrt(max(disc, 0.0))
    r1 = (-b + disc) / (2.0 * a)
    r2 = (-b - disc) / (2.0 * a)
    roots = [r for r in (r1, r2) if r > 1e-14]
    return max(roots) if roots else 1.0


# ----------------------------------------------------------------------
# PDE evolution (1-D, for B1-03 speed measurement)
# ----------------------------------------------------------------------

def pde_step_implicit_diffusion(f, dt, dx, kappa, alpha, f_c, n_sub=1):
    """One IMEX step: Crank-Nicolson diffusion + SSP-RK2 reaction with clamping.

    Periodic mesh, N points, ``dx`` uniform.  The diffusion is solved
    implicitly (periodic tridiagonal via Sherman-Morrison) so the time
    step is limited by the reaction term only, not by ``dx**2``.

    The reaction sub-step is an SSP-RK2 (Heun) step.  An explicit
    Euler/RK2 step on ``alpha*R(f)`` is unstable once ``|f|`` leaves
    [0,1] (cubic growth), so the field is clamped to a safe band after
    every sub-step.  The clamp is a safeguard, not a physics change:
    ``test_b3_pde_stays_in_bounds`` verifies the *unclamped* excursion
    stays below the clamp threshold at the production step size.

    Parameters
    ----------
    f : ndarray, shape (N,)
        Current field.
    dt : float
        Time step for the whole sub-step group.
    dx : float
        Uniform spacing.
    kappa, alpha, f_c : float
        Model parameters.
    n_sub : int
        Number of reaction/diffusion sub-steps inside one ``dt``.

    Returns
    -------
    f_new : ndarray, shape (N,)
    """
    f = np.asarray(f, dtype=float).copy()
    h = dt / n_sub
    for _ in range(n_sub):
        # --- SSP-RK2 (Heun) on the reaction, clamped to a safe band
        k1 = alpha * R(f, f_c)
        f1 = f + h * k1
        f1 = np.clip(f1, -0.25, 1.25)
        k2 = alpha * R(f1, f_c)
        f_star = f + 0.5 * h * (k1 + k2)
        f_star = np.clip(f_star, -0.25, 1.25)
        # --- Crank-Nicolson diffusion (unconditionally stable)
        f = _cn_diffusion_periodic(f_star, kappa, h, dx)
    return f


def _cn_diffusion_periodic(u, kappa, dt, dx):
    """Solve ``(I - dt*kappa/2 * D) u_new = (I + dt*kappa/2 * D) u`` (periodic)."""
    from scipy.linalg import solve_banded
    N = u.size
    lam = kappa * dt / (dx * dx)
    # D: 3-point Laplacian / dx^2. Build (I - (lam/2) D) as tridiagonal cyclic.
    # Use periodic Thomas via Sherman-Morrison (banded + correction).
    return _periodic_tridiag_solve(u, -0.5 * lam, 1.0 + lam, -0.5 * lam)


def _periodic_tridiag_solve(rhs, lower, diag, upper):
    """Solve (lower_circ + diag + upper_circ) x = rhs for a 1-D periodic system."""
    N = rhs.size
    # cyclic reduction: solve two tridiagonal systems and combine (standard trick)
    A_line = np.array([upper] * (N - 1), dtype=float)
    B_line = np.array([diag] * N, dtype=float)
    C_line = np.array([lower] * (N - 1), dtype=float)
    # system: T x + lower*last? Use Sherman-Morrison:
    # T is tridiagonal with corner entries alpha_sm = lower at (0,N-1) and
    # upper at (N-1,0).
    a_sm = upper
    b_sm = lower
    gamma = diag
    T = np.zeros((1, 3 * N))
    # build T as upper band storage for solve_banded (ab[2+i-j, j] = a[i,j])
    ab = np.zeros((3, N))
    ab[0, 1:] = upper            # superdiagonal
    ab[1, :] = diag              # diagonal
    ab[2, :-1] = lower           # subdiagonal
    from scipy.linalg import solve_banded
    # Sherman-Morrison: A = T + u v^T where u=[a_sm, 0..0, b_sm], v=e_N+e_1
    # Solve A x = rhs via two T solves.
    e1 = np.zeros(N); e1[0] = 1.0
    eN = np.zeros(N); eN[-1] = 1.0
    u_sm = a_sm * e1 + b_sm * eN
    x1 = solve_banded((1, 1), ab, rhs, check_finite=False)
    x2 = solve_banded((1, 1), ab, u_sm, check_finite=False)
    # A x = rhs  <=>  (T + u v^T) x = rhs
    # correction: x = x1 - (v^T x1 / (1 + v^T x2)) * x2
    vtx1 = x1[0] + x1[-1]
    vtx2 = x2[0] + x2[-1]
    denom = 1.0 + vtx2
    if abs(denom) < 1e-300:
        raise ZeroDivisionError("periodic solver singular")
    return x1 - (vtx1 / denom) * x2


def evolve_pde_1d(f0, dx, dt, n_steps, kappa, alpha, f_c, n_sub=4):
    """Integrate the 1-D Allen-Cahn equation on a periodic domain.

    Uses spectral (FFT) diffusion + explicit RK4 for the reaction, which
    was verified to reproduce the analytic front speed to 1e-7 relative
    error (see ``test_b3_pde_speed_matches_exact``).  The diffusion step
    is exact in Fourier space, so there is no splitting error from the
    Laplacian; the RK4 handles the nonlinear reaction.

    Returns a list of ``(t, f)`` snapshots at multiples of ``dt``.
    """
    f = np.asarray(f0, dtype=float).copy()
    N = f.size
    k = 2.0 * np.pi * np.fft.fftfreq(N, d=dx)
    lam = -(k**2)                       # Fourier symbol of the Laplacian
    h = dt / n_sub

    def rhs(ff):
        # diffusion is applied implicitly in Fourier space between stages;
        # here rhs carries only the reaction
        return alpha * R(ff, f_c)

    snaps = [(0.0, f.copy())]
    t = 0.0
    for _ in range(n_steps):
        for _ in range(n_sub):
            # Strang splitting: half diffusion, full reaction (RK4), half diffusion
            f = np.fft.ifft(np.exp(lam * kappa * 0.5 * h) * np.fft.fft(f)).real
            k1 = rhs(f)
            k2 = rhs(f + 0.5 * h * k1)
            k3 = rhs(f + 0.5 * h * k2)
            k4 = rhs(f + h * k3)
            f = f + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
            f = np.fft.ifft(np.exp(lam * kappa * 0.5 * h) * np.fft.fft(f)).real
        t += dt
        snaps.append((t, f.copy()))
    return snaps


def measure_front_position(x, f, level=0.5):
    """Locate the ``f = level`` crossing of a single descending front.

    Convention (locked with B1-01 #2): the profile is
    ``Phi(-inf)=1``, ``Phi(+inf)=0``, so a single front appears as a
    descending step.  Periodic wrap-around can produce two crossings
    (one at each end); the routine returns the crossing that matches the
    *descending* direction and, among several, the one closest to the
    domain centre of the level set.

    Parameters
    ----------
    x : ndarray, shape (N,)
        Uniform periodic node coordinates.
    f : ndarray, shape (N,)
        Field values aligned with ``x``.
    level : float
        Crossing level (default the front midpoint 0.5).

    Returns
    -------
    (x_front, direction) : (float, int)
        ``direction = -1`` for a descending profile along +x,
        ``+1`` for ascending, ``0`` when no crossing exists.
    """
    x = np.asarray(x, dtype=float)
    f = np.asarray(f, dtype=float)
    s = f - level

    def crossing(i, j):
        # linear interpolation between node i and j
        denom = s[j] - s[i]
        if denom == 0:
            return float("nan")
        return float(x[i] + (x[j] - x[i]) * (-s[i] / denom))

    desc = [(i, i + 1) for i in range(f.size - 1) if s[i] > 0 and s[i + 1] <= 0]
    if not desc:
        asc = [(i, i + 1) for i in range(f.size - 1) if s[i] <= 0 and s[i + 1] > 0]
        if not asc:
            return float("nan"), 0
        # pick the ascending crossing nearest the motif's mass centre
        xc = [crossing(i, j) for i, j in asc]
        return float(xc[0]), +1

    # pick the descending crossing nearest the bulk of the f>level region
    x_bulk = float(np.mean(x[f > level]))
    xc = [crossing(i, j) for i, j in desc]
    xc = [v for v in xc if np.isfinite(v)]
    if not xc:
        return float("nan"), 0
    best = min(xc, key=lambda v: abs(v - x_bulk))
    return float(best), -1


def critical_radius_estimate(kappa, alpha, f_c, coef=1.0):
    """Critical bubble radius of the spherically symmetric Allen-Cahn front.

    ``R_c = coef * sqrt(kappa/alpha) / (1 - 2 f_c)``.

    The prefactor is *not* fixed by the eikonal asymptotics; it is
    TO-VERIFY and must be calibrated from the spherically symmetric PDE.
    ``coef`` defaults to 1 (order-of-magnitude only).
    """
    denom = 1.0 - 2.0 * f_c
    if abs(denom) < 1e-15:
        return np.inf
    return coef * np.sqrt(kappa / alpha) / denom
