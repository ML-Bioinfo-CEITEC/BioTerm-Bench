"""Paper IRT fit. Integrate on a fine uniform grid, with analytic gradients."""

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit, logsumexp


def fit(cells, items, step=0.025):
    n = cells.attempts.unstack().reindex(columns=items.index).fillna(0)
    k = cells.passes.unstack().reindex_like(n).fillna(0).to_numpy()
    theta = np.linspace(-9, 9, round(18 / step) + 1)
    counts = n.to_numpy()

    def evaluate(par, posterior=False):
        log_a, b = np.split(par, 2)
        a = np.exp(log_a)
        z = (theta[:, None] - b) * a
        ll = k @ z.T - counts @ np.logaddexp(0, z).T - theta**2 / 2
        norm = logsumexp(ll, axis=1)
        weights = np.exp(ll - norm[:, None])
        if posterior:
            return weights
        loss = -norm.sum() + 0.5 * ((log_a / 0.5) ** 2 + (b / 2.5) ** 2).sum()
        residual = (weights.T @ counts) * expit(z) - weights.T @ k
        grad_a = (residual * z).sum(0) + log_a / 0.5**2
        grad_b = -a * residual.sum(0) + b / 2.5**2
        return loss, np.r_[grad_a, grad_b]

    start = np.r_[np.log(items.discrimination_a), items.difficulty_b]
    result = minimize(
        evaluate, start, jac=True, method="L-BFGS-B", options={"ftol": 1e-13, "gtol": 1e-7}
    )
    if not result.success:
        raise RuntimeError(result.message)
    w = evaluate(result.x, posterior=True)
    assert w[:, [0, -1]].max() < 1e-12
    log_a, b = np.split(result.x, 2)
    estimates = items[["new_task", "attempts", "pass_rate"]].copy()
    estimates["difficulty_b"] = b
    estimates["discrimination_a"] = np.exp(log_a)
    ability = pd.DataFrame({"mean": w @ theta}, index=n.index)
    ability[["low", "high"]] = [
        np.interp([0.025, 0.975], row.cumsum() - row / 2, theta) for row in w
    ]
    return estimates, ability.sort_values("mean", ascending=False)
