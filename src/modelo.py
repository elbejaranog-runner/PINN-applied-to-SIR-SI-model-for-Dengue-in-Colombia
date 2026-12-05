"""Ecuaciones, integración numérica y observación de incidencia semanal."""
import numpy as np
from scipy.integrate import solve_ivp

RHO = 0.20
N_REF = 4658811.0
MU = 0.10
LOW = np.array([0.02, 0.02, 0.025])
HIGH = np.array([1.0, 1.0, 0.5])


def initial_state(first_week, population=N_REF, rho=RHO):
    """Aproximación inicial de la monografía; no mide prevalencia."""
    ih = max(float(first_week), 1.0) / (rho * population)
    iv = 0.2 * ih / (MU + 0.2 * ih)
    return np.array([0.5, ih, 0.5 - ih, 1.0 - iv, iv])


def rhs(t, x, rates, mu=MU):
    sh, ih, rh, sv, iv = x[:5]
    bh, bv, gamma = rates
    human = bh * sh * iv
    vector = bv * sv * ih
    return np.array([-human, human-gamma*ih, gamma*ih,
                     mu*iv-vector, vector-mu*iv])


def solve(rates, x0, weeks, population=N_REF, rho=RHO, rtol=1e-8, atol=1e-11):
    """Acumula nuevas infecciones como sexto estado auxiliar."""
    def augmented(t, x):
        f = rhs(t, x, rates)
        return np.r_[f, -f[0]]
    result = solve_ivp(augmented, (0, 7*weeks), np.r_[x0, 0.0],
                       method='DOP853', t_eval=7*np.arange(weeks+1),
                       rtol=rtol, atol=atol, max_step=7.0)
    if not result.success or result.y.shape[1] != weeks+1:
        raise RuntimeError(result.message)
    cases = rho * np.asarray(population) * np.diff(result.y[5])
    return cases, result.y[:5].T


def metrics(observed, predicted):
    observed, predicted = np.asarray(observed), np.asarray(predicted)
    error = predicted-observed
    ss = np.sum((observed-observed.mean())**2)
    return {'rmse': float(np.sqrt(np.mean(error**2))),
            'mae': float(np.mean(np.abs(error))),
            'r2': float(1-np.sum(error**2)/ss) if ss > 0 else None}
