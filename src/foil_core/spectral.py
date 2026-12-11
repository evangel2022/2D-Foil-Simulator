"""Spectral dimension of a torus under a diag(1,1,a^2) metric.

Phenomenological model only.  Nothing here claims a real spacetime
dimensional collapse.  See module-level docstrings for the exact
conventions that B1 requires.

B1-01 #1 : spectral-dimension derivative sign is fixed to + (see
           `spectral_dim_analytic`).
B1-01 #3 : discrete heat trace is normalised independently from the
           continuous one (see `HeatTraceNorm`).
B1-01 #4 : anisotropic spectrum and finite-volume saturation are defined
           and audited here.
"""

from __future__ import annotations

import numpy as np

__all__ = [
    "torus_spectrum_continuous",
    "torus_spectrum_discrete",
    "heat_trace_discrete",
    "spectral_dim_analytic",
    "spectral_dim_numeric",
    "scale_lower",
    "scale_upper",
    "platform_log_width",
    "HeatTraceNorm",
    "saturation_value",
]


class HeatTraceNorm:
    """Heat-trace normalisation conventions (B1-01 #3).

    Two normalisations are kept strictly separate:

    N2 "per-lattice-point" (default)
        ``P_h(sigma; N) = (1/M) * sum_k exp(-sigma*lambda_k)`` with ``M = N_1*N_2*N_3``.
        This is the normalisation used for **all** numerical spectra in this package.
        It has ``P_h(0) = 1`` exactly and saturates at ``1/M``.

    N3 "bare trace"
        ``Tr exp(sigma*Delta) = sum_k exp(-sigma*lambda_k)``.
        Saturates at ``1``.

    The continuous heat trace
        ``P(sigma) = 1/(4*pi*sigma)**(d/2)``  (R^d)
    does **not** have the same absolute value as either discrete
    normalisation at any sigma; only its *log-derivative* (i.e. the spectral
    dimension) is comparable.  Reports must never compare absolute values.
    """

    N2 = "per-lattice-point"
    N3 = "bare-trace"
    CONTINUOUS = "continuous"


def torus_spectrum_continuous(N, L, a=1.0):
    """Continuous (analytic) eigenvalue spectrum of a rectangular 3-torus.

    Parameters
    ----------
    N : int or sequence of 3 ints
        Mode counts ``(n_x, n_y, n_z)``.  Wave numbers run over
        ``n_j in [-N_j/2, N_j/2]`` when N_j is even (inclusive endpoints
        handled to avoid double counting; see ``_mode_axis``).
    L : float or sequence of 3 floats
        Side lengths ``(Lx, Ly, Lz)``.
    a : float
        Third-direction scale factor (metric ``g = diag(1, 1, a**2)``).  ``a > 0``.

    Returns
    -------
    lam : ndarray, shape (Nx, Ny, Nz)
        Eigenvalues ``4*pi**2 * (nx**2/Lx**2 + ny**2/Ly**2 + nz**2/(a**2*Lz**2))``.

    Notes
    -----
    This is the *continuous* spectrum
    ``lambda_n = 4*pi**2*(nx^2/Lx^2 + ny^2/Ly^2 + nz^2/(a^2 Lz^2))``
    (see B0.1-R2.1 §8.2).  It is analytically exact for the constant
    metric ``diag(1,1,a**2)`` on the torus.
    """
    if a <= 0:
        raise ValueError(f"a must be > 0, got {a}")
    N = _triple(N, "N")
    L = _triple(L, "L")
    n = [_mode_axis(Ni) for Ni in N]
    nx, ny, nz = np.meshgrid(*n, indexing="ij")
    four_pi2 = 4.0 * np.pi**2
    lam = four_pi2 * (
        nx**2 / L[0] ** 2
        + ny**2 / L[1] ** 2
        + nz**2 / (a**2 * L[2] ** 2)
    )
    return lam


def _mode_axis(N):
    """Return the wave-number axis ``n_j`` of length N (even N symmetric).

    For even N we use ``[-N//2, ..., N//2 - 1]`` which is the usual FFT
    ordering.  For odd N we use ``[-(N-1)//2, ..., (N-1)//2]``.
    """
    N = int(N)
    if N <= 0:
        raise ValueError("mode counts must be positive")
    if N % 2 == 0:
        return np.arange(-N // 2, N // 2)
    return np.arange(-(N - 1) // 2, (N - 1) // 2 + 1)


def torus_spectrum_discrete(N, L, a=1.0):
    """Discrete (FFT-grid) eigenvalue spectrum of a rectangular 3-torus.

    ``lambda_disc_k = sum_j (4/dx_j**2) * sin**2(k_j*dx_j/2)``, with the
    third direction weighted by ``1/a**2``.

    Parameters
    ----------
    N : int or sequence of 3 ints
        Grid points per direction; must equal the mode count so that the
        FFT wave numbers are the discrete Laplacian eigenvalues (spectral
        method on a periodic mesh).
    L : float or sequence of 3 floats
        Side lengths.
    a : float
        Third-direction scale factor ``a > 0``.

    Returns
    -------
    lam : ndarray, shape (Nx, Ny, Nz)
        Discrete spectrum, second-order accurate to the continuous one.

    Notes
    -----
    The discrete operator is ``-L_h`` with ``L_h`` the standard 3-point
    stencil per direction. On the periodic FFT grid the eigenvalues are
    exactly the expressions above (no approximation).
    """
    if a <= 0:
        raise ValueError(f"a must be > 0, got {a}")
    N = _triple(N, "N")
    L = _triple(L, "L")
    lam = []
    for j in range(3):
        Nj, Lj = int(N[j]), float(L[j])
        dx = Lj / Nj
        k = 2.0 * np.pi * np.fft.fftfreq(Nj, d=dx)
        s = (4.0 / dx**2) * np.sin(k * dx / 2.0) ** 2
        if j == 2:
            s = s / a**2
        lam.append(s)
    lam = np.meshgrid(*lam, indexing="ij")
    return lam[0] + lam[1] + lam[2]


def heat_trace_discrete(lam, sigma):
    """Normalised (N2) heat trace ``P_h(sigma) = mean(exp(-sigma*lam))``.

    ``mean`` is over all lattice modes, so ``P_h(0) = 1`` exactly and the
    long-time limit is ``1/M``.  ``M`` is the number of modes.

    ``sigma`` may be a scalar or a 1-D array of positive values.

    Returns
    -------
    P : float or ndarray
        Normalised heat trace evaluated at each ``sigma``.
    """
    lam = _as_float_array(lam)
    if np.any(lam < -1e-12):
        raise ValueError("spectrum must be non-negative")
    sigma = np.asarray(sigma, dtype=float)
    scalar = sigma.ndim == 0
    s = np.atleast_1d(sigma)
    if np.any(s <= 0):
        raise ValueError("sigma must be > 0")
    lam_flat = lam.ravel()
    P = np.empty_like(s)
    # Chunk over sigma to bound memory for large grids.
    for i, si in enumerate(s):
        P[i] = np.mean(np.exp(-si * lam_flat))
    return float(P[0]) if scalar else P


def spectral_dim_analytic(lam, sigma):
    """Analytic spectral dimension ``d_s(sigma) = 2*sigma*<lambda>_pi``.

    The B1-01 #1 fix: the sign is **positive**.

        d_s(sigma) = 2*sigma * sum_k omega_k lambda_k exp(-sigma lambda_k)
                     / sum_k omega_k exp(-sigma lambda_k)

    With any positive weights (uniform omega here) this never uses
    finite differences, so it is the reference against which
    `spectral_dim_numeric` is validated.
    """
    lam = _as_float_array(lam).ravel()
    sigma = np.asarray(sigma, dtype=float)
    scalar = sigma.ndim == 0
    s = np.atleast_1d(sigma)
    if np.any(s <= 0):
        raise ValueError("sigma must be > 0")
    out = np.empty_like(s)
    for i, si in enumerate(s):
        w = np.exp(-si * lam)
        P = np.mean(w)
        out[i] = 2.0 * si * np.mean(lam * w) / P
    return float(out[0]) if scalar else out


def spectral_dim_numeric(lam, sigma_grid):
    """Spectral dimension from central finite differences in log(sigma).

    Independent implementation of B1-01 #1: it evaluates only the heat
    trace and differentiates it numerically, so any analytic-derivative
    bug in `spectral_dim_analytic` cannot be masked.

    Uses ``d_s = -2 * d(ln P)/d(ln sigma)`` on an interior window.
    The two end points are computed with one-sided second-order formulas.

    Parameters
    ----------
    lam : ndarray
        Spectrum.
    sigma_grid : 1-D ndarray, strictly increasing and positive
        ``log(sigma)`` should be (approximately) uniform.

    Returns
    -------
    ds : ndarray
        Spectral dimension at each sigma in ``sigma_grid``.
    """
    sigma_grid = np.asarray(sigma_grid, dtype=float)
    if sigma_grid.ndim != 1 or sigma_grid.size < 3:
        raise ValueError("sigma_grid must be 1-D with >= 3 points")
    lnP = np.log(heat_trace_discrete(lam, sigma_grid))
    lns = np.log(sigma_grid)
    dlnP = np.gradient(lnP, lns, edge_order=2)
    return -2.0 * dlnP


def scale_lower(L, a):
    """Lower end of the theoretical 2-D platform window.

    ``sigma_z = (a*L_z)**2 / (4*pi**2)`` — the scale below which the third
    direction has already saturated.  Only ``L_z`` matters here.
    """
    Lz = _triple(L, "L")[2]
    return (a * Lz) ** 2 / (4.0 * np.pi**2)


def scale_upper(L):
    """Upper end of the theoretical 2-D platform window.

    ``sigma_vol = min(Lx**2, Ly**2) / (4*pi**2)``.  The **min** (not max)
    is the B0.1-R2 fix: the larger transverse direction saturates *after*
    the window in which both transverse directions are still active.
    """
    Lx, Ly, _ = _triple(L, "L")
    return min(Lx**2, Ly**2) / (4.0 * np.pi**2)


def platform_log_width(L, a):
    """Log-width of the theoretical 2-D platform.

    ``W_2 = 2 * ln( min(Lx, Ly) / (a*Lz) )``.
    ``W_2 > 0`` iff ``a*Lz < min(Lx, Ly)`` — a *theoretical* window.
    Observability is a separate question (see `platform_observable`).
    """
    Lx, Ly, Lz = _triple(L, "L")
    return 2.0 * np.log(min(Lx, Ly) / (a * Lz))


def saturation_value(n_modes, norm=HeatTraceNorm.N2):
    """Long-time (sigma -> inf) limit of the heat trace.

    N2 : ``1/M`` where ``M`` = number of modes.
    N3 : ``1``.
    """
    if norm == HeatTraceNorm.N2:
        return 1.0 / int(n_modes)
    if norm == HeatTraceNorm.N3:
        return 1.0
    raise ValueError(f"unknown norm {norm!r}")


def platform_observable(lam, sigma_lower, sigma_upper, target=2.0,
                        tol=0.05, min_width_e=1.0):
    """Whether an *observable* 2-D platform exists inside [lower, upper].

    Theoretical width > 0 does **not** imply observability (B0.1-R2.1 §2.5
    and the counter-examples in R2).  This routine samples the analytic
    spectral dimension on a log grid inside the window and checks:

    1. at least a sub-interval of the window has ``|d_s - target| <= tol``;
    2. that sub-interval spans at least a factor ``exp(min_width_e)`` in sigma.

    Returns
    -------
    dict with keys
        ``theoretical_width_positive``, ``best_offset``, ``observable``,
        ``sub_window`` (sigma1, sigma2) or None.
    """
    if sigma_upper <= sigma_lower:
        return dict(theoretical_width_positive=False, best_offset=None,
                    observable=False, sub_window=None)
    ln_lo, ln_hi = np.log(sigma_lower), np.log(sigma_upper)
    ln_span = ln_hi - ln_lo
    s = np.exp(np.linspace(ln_lo, ln_hi, 201))
    ds = spectral_dim_analytic(lam, s)
    ok = np.abs(ds - target) <= tol
    best_offset = float(np.max(np.abs(ds - target)))
    if not np.any(ok):
        return dict(theoretical_width_positive=True, best_offset=best_offset,
                    observable=False, sub_window=None)
    # longest contiguous run of ok
    best_len, cur_len, cur_start, best_start = 0, 0, 0, 0
    for i, v in enumerate(ok):
        if v:
            if cur_len == 0:
                cur_start = i
            cur_len += 1
            if cur_len > best_len:
                best_len, best_start = cur_len, cur_start
        else:
            cur_len = 0
    if best_len < 2:
        return dict(theoretical_width_positive=True, best_offset=best_offset,
                    observable=False, sub_window=None)
    s1 = float(s[best_start])
    s2 = float(s[best_start + best_len - 1])
    observable = bool(np.log(s2 / s1) >= min_width_e)
    return dict(theoretical_width_positive=True, best_offset=best_offset,
                observable=observable, sub_window=(s1, s2))


# ----------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------

def _triple(v, name):
    if np.isscalar(v):
        return (v, v, v)
    v = tuple(v)
    if len(v) != 3:
        raise ValueError(f"{name} must be scalar or length-3, got {v!r}")
    return v


def _as_float_array(x):
    a = np.asarray(x, dtype=float)
    return a
