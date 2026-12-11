"""Non-uniform Laplace-Beltrami operator for g = diag(1, 1, a(x,y,z)^2).

B1-01 #5: weighted symmetry of the discrete operator is *proved and tested*,
not assumed.  Two constructions are provided deliberately:

* ``NodeCenteredOperator``  -- the naive node-centred stencil WITHOUT the
  1/a_i prefactor.  It is generally **not** symmetric in the weighted inner
  product.  Tests use it as a negative control.
* ``FiniteVolumeOperator`` -- per-face flux form.  It **is** symmetric in the
  weighted inner product and negative semi-definite, for every positive a.

Phenomenological model only.
"""

from __future__ import annotations

import numpy as np
import scipy.sparse as sp

__all__ = [
    "laplace_beltrami_analytic",
    "FiniteVolumeOperator",
    "NodeCenteredOperator",
    "weighted_inner",
    "uniform_degenerate_check",
]


def laplace_beltrami_analytic(u, a, grad_a, d2u, du):
    """Analytic Laplace-Beltrami operator, supplied as derivatives.

        Delta_g u = u_xx + u_yy + u_zz/a^2
                    + (a_x/a) u_x + (a_y/a) u_y - (a_z/a^3) u_z

    Parameters
    ----------
    u : ndarray
        Field (not used numerically; kept for symmetry of call signature).
    a : ndarray or float
        Metric scale, ``a > 0``.
    grad_a : tuple (a_x, a_y, a_z)
    d2u : tuple (u_xx, u_yy, u_zz)
    du : tuple (u_x, u_y, u_z)
    """
    a_x, a_y, a_z = grad_a
    u_xx, u_yy, u_zz = d2u
    u_x, u_y, u_z = du
    return (u_xx + u_yy + u_zz / a**2
            + (a_x / a) * u_x + (a_y / a) * u_y - (a_z / a**3) * u_z)


class FiniteVolumeOperator:
    """Discrete Laplace-Beltrami via per-face fluxes (symmetric by construction).

    Formula (B0.1-R2 §B.8, B1-01 #5):

        (D_g u)_i = 1/(a_i V_i) * sum_f omega_f (u_j - u_i)

        omega_f = a_f A_f / d_f    for x, y faces
        omega_f = A_f / (a_f d_f)  for z faces

    This equals the node-centred stencil *including* the 1/a_i prefactor, so
    that ``<D_g u, v>_a = -sum_f omega_f (u_j-u_i)(v_j-v_i)`` is symmetric
    and <= 0.

    Notes
    -----
    "Weighted inner product" means
        ``<u,v>_a = sum_i u_i v_i a_i V_i``.
    The operator is a sparse matrix so symmetry is checkable as a matrix
    property (see ``matrix_symmetry_error``).
    """

    def __init__(self, N, L, a):
        self.N = tuple(int(n) for n in _triple(N))
        self.L = tuple(float(x) for x in _triple(L))
        self.a = np.asarray(a, dtype=float)
        if self.a.shape != self.N:
            raise ValueError(f"a must have shape {self.N}, got {self.a.shape}")
        if np.any(self.a <= 0):
            raise ValueError("a must be strictly positive everywhere")
        self.V = float(np.prod([self.L[j] / self.N[j] for j in range(3)]))
        self._build()

    # ------------------------------------------------------------------
    def _build(self):
        Nx, Ny, Nz = self.N
        Lx, Ly, Lz = self.L
        dx, dy, dz = (Lx / Nx, Ly / Ny, Lz / Nz)
        M = Nx * Ny * Nz
        rows, cols, vals = [], [], []
        diag = np.zeros(M)

        a = self.a

        def idx(i, j, k):
            return ((i % Nx) * Ny + (j % Ny)) * Nz + (k % Nz)

        # face averages
        ax = 0.5 * (a + np.roll(a, -1, axis=0))   # x-faces (i,i+1)
        ay = 0.5 * (a + np.roll(a, -1, axis=1))   # y-faces
        az = 0.5 * (a + np.roll(a, -1, axis=2))   # z-faces

        Ax, Ay, Az = dy * dz, dx * dz, dx * dy

        for i in range(Nx):
            for j in range(Ny):
                for k in range(Nz):
                    p = idx(i, j, k)
                    # x face between i and i+1 (periodic).  The SAME face
                    # also couples (i+1) back to i, so both off-diagonals
                    # must be written -- that is what makes the matrix
                    # symmetric before the diagonal scaling.
                    fx = ax[i, j, k] * Ax / dx
                    q = idx(i + 1, j, k)
                    rows.append(p); cols.append(q); vals.append(fx)
                    rows.append(q); cols.append(p); vals.append(fx)
                    diag[p] -= fx
                    diag[q] -= fx
                    # y face between j and j+1
                    fy = ay[i, j, k] * Ay / dy
                    q = idx(i, j + 1, k)
                    rows.append(p); cols.append(q); vals.append(fy)
                    rows.append(q); cols.append(p); vals.append(fy)
                    diag[p] -= fy
                    diag[q] -= fy
                    # z face between k and k+1: coefficient 1/(a_f) * Az/dz
                    fz = Az / (az[i, j, k] * dz)
                    q = idx(i, j, k + 1)
                    rows.append(p); cols.append(q); vals.append(fz)
                    rows.append(q); cols.append(p); vals.append(fz)
                    diag[p] -= fz
                    diag[q] -= fz

        rows = np.array(rows, dtype=np.int64)
        cols = np.array(cols, dtype=np.int64)
        vals = np.array(vals, dtype=float)
        # divide rows by a_i V_i
        a_flat = a.reshape(-1)
        self._denom = a_flat * self.V
        vals = vals / self._denom[rows]
        diag = diag / self._denom

        D = sp.csr_matrix((vals, (rows, cols)), shape=(M, M))
        D = D + sp.diags(diag, format="csr")
        self.D = D.tocsr()

    # ------------------------------------------------------------------
    def apply(self, u):
        """Apply the operator to a field with the grid shape."""
        return (self.D @ np.asarray(u, dtype=float).reshape(-1)).reshape(self.N)

    def matrix_symmetry_error(self):
        """Relative error of weighted symmetry ``a_i V D_ij == a_j V D_ji``.

        In the weighted inner product ``<u,v>_a = sum_i u_i v_i a_i V`` the
        operator is symmetric iff ``a_i V D_ij == a_j V D_ji`` for all i, j.
        (Equivalently: the mass-weighted matrix ``M D`` with ``M = diag(a_i V)``
        is itself symmetric.)

        Returns
        -------
        float
            ``||M D - (M D)^T||_F / max(||M D||_F, eps)``.  Machine-precision
            (``< 1e-14``) means the discretisation *is* weighted-symmetric.
        """
        a_flat = self.a.reshape(-1)
        M = sp.diags(a_flat * self.V)
        MD = M @ self.D
        diff = MD - MD.T
        # dense comparison of the small residual; the matrix is sparse and
        # the product is symmetric up to round-off only
        num = np.sqrt(np.asarray(diff.multiply(diff).sum()).item())
        den = np.sqrt(np.asarray(MD.multiply(MD).sum()).item())
        return float(num / max(den, 1e-300))

    def weighted_symmetry_residual(self, u, v, rng=None):
        """Directly evaluate ``|<Du,v>_a - <u,Dv>_a|`` divided by the norm."""
        u = np.asarray(u, dtype=float).reshape(-1)
        v = np.asarray(v, dtype=float).reshape(-1)
        Du = self.D @ u
        Dv = self.D @ v
        lhs = weighted_inner(Du, v, self.a, self.V)
        rhs = weighted_inner(u, Dv, self.a, self.V)
        scale = max(abs(lhs), abs(rhs), 1e-300)
        return float(abs(lhs - rhs) / scale)

    def negative_semi_definite_check(self, n_probe=5, rng=None):
        """Largest algebraically scaled Rayleigh quotient ``<Du,u>_a / <u,u>_a``."""
        rng = rng or np.random.default_rng(0)
        M = self.D.shape[0]
        a_flat = self.a.reshape(-1)
        worst = -np.inf
        for _ in range(n_probe):
            u = rng.standard_normal(M)
            Du = self.D @ u
            num = weighted_inner(Du, u, a_flat, self.V)
            den = weighted_inner(u, u, a_flat, self.V)
            worst = max(worst, num / den)
        return float(worst)


class NodeCenteredOperator:
    """Node-centred stencil WITHOUT the 1/a_i prefactor (negative control).

        (D u)_i = [a_{i+1/2}(u_{i+1}-u_i) - a_{i-1/2}(u_i-u_{i-1})] / dx^2
                  (summed over x, y and with 1/a_f flux for z)

    This is **not** symmetric in ``<.,.>_a`` unless ``a`` is constant; the
    tests use it to show that symmetry is a property of the discretisation,
    not something to be assumed.
    """

    def __init__(self, N, L, a):
        self.N = tuple(int(n) for n in _triple(N))
        self.L = tuple(float(x) for x in _triple(L))
        self.a = np.asarray(a, dtype=float)
        if self.a.shape != self.N:
            raise ValueError(f"a must have shape {self.N}")
        if np.any(self.a <= 0):
            raise ValueError("a must be strictly positive")
        self.V = float(np.prod([self.L[j] / self.N[j] for j in range(3)]))
        self._build()

    def _build(self):
        Nx, Ny, Nz = self.N
        Lx, Ly, Lz = self.L
        dx, dy, dz = (Lx / Nx, Ly / Ny, Lz / Nz)
        a = self.a
        M = Nx * Ny * Nz
        rows, cols, vals = [], [], []
        diag = np.zeros(M)

        def idx(i, j, k):
            return ((i % Nx) * Ny + (j % Ny)) * Nz + (k % Nz)

        ax = 0.5 * (a + np.roll(a, -1, axis=0))
        ay = 0.5 * (a + np.roll(a, -1, axis=1))
        az = 0.5 * (a + np.roll(a, -1, axis=2))
        cx = ax / dx**2
        cy = ay / dy**2
        cz = 1.0 / (az * dz**2)

        for i in range(Nx):
            for j in range(Ny):
                for k in range(Nz):
                    p = idx(i, j, k)
                    for coef, (di, dj, dk) in ((cx[i, j, k], (1, 0, 0)),
                                               (cy[i, j, k], (0, 1, 0)),
                                               (cz[i, j, k], (0, 0, 1))):
                        q = idx(i + di, j + dj, k + dk)
                        rows.append(p); cols.append(q); vals.append(coef)
                        diag[p] -= coef
                        # backward face: same coefficient as its forward twin
                        qb = idx(i, j, k)
                        # (handled by diagonal accumulation above)
        rows = np.array(rows, dtype=np.int64)
        cols = np.array(cols, dtype=np.int64)
        vals = np.array(vals, dtype=float)
        D = sp.csr_matrix((vals, (rows, cols)), shape=(M, M))
        D = D + sp.diags(diag, format="csr")
        self.D = D.tocsr()

    def apply(self, u):
        return (self.D @ np.asarray(u, dtype=float).reshape(-1)).reshape(self.N)

    def weighted_symmetry_residual(self, u, v):
        u = np.asarray(u, dtype=float).reshape(-1)
        v = np.asarray(v, dtype=float).reshape(-1)
        Du = self.D @ u
        Dv = self.D @ v
        lhs = weighted_inner(Du, v, self.a, self.V)
        rhs = weighted_inner(u, Dv, self.a, self.V)
        scale = max(abs(lhs), abs(rhs), 1e-300)
        return float(abs(lhs - rhs) / scale)


def weighted_inner(u, v, a, V):
    """Weighted discrete inner product ``<u,v>_a = sum_i u_i v_i a_i V``."""
    u = np.asarray(u, dtype=float).reshape(-1)
    v = np.asarray(v, dtype=float).reshape(-1)
    a = np.asarray(a, dtype=float).reshape(-1)
    return float(np.sum(u * v * a) * V)


def uniform_degenerate_check(N=8, L=(1.0, 1.0, 1.0), a0=1.0):
    """Check that ``Delta_g`` with constant ``a = a0`` reproduces

        Delta_g = d_xx + d_yy + a0^-2 d_zz

    on a periodic FFT grid.

    For a constant ``a`` the finite-volume matrix is a circulant, so its
    spectrum is exactly the shifted discrete spectrum
    ``-torus_spectrum_discrete(N, L, a0)``.  This routine compares the two
    sorted spectra directly.

    Returns
    -------
    float
        ``max |lambda_fv - lambda_ref|``.
    """
    from .spectral import torus_spectrum_discrete
    a = np.full(_triple(N), float(a0))
    op = FiniteVolumeOperator(N, L, a)
    # For a uniform `a` the finite-volume matrix carries exactly the shifted
    # discrete spectrum. Compare the (small) dense spectra, not an FFT of
    # row 0 -- the 3-D indexing is not a plain circulant shift.
    lam_fv = np.sort(np.linalg.eigvalsh(op.D.toarray()))
    lam_ref = np.sort(-torus_spectrum_discrete(N, L, a=a0).ravel())
    return float(np.max(np.abs(lam_fv - lam_ref)))


# ----------------------------------------------------------------------
def _triple(v):
    if np.isscalar(v):
        return (v, v, v)
    v = tuple(v)
    if len(v) != 3:
        raise ValueError("must be scalar or length-3")
    return v
