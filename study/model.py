"""Two ways to answer the same question: inside one test, how does the click rate change with the wording?"""
import numpy as np


def _codes(x):
    return np.unique(np.asarray(x), return_inverse=True)[1]


def _sandwich(inverse, scores, cluster):
    """Standard errors that allow the headlines of one test to move together."""
    c = _codes(cluster)
    n = c.max() + 1
    s = np.stack([np.bincount(c, scores[:, j], n) for j in range(scores.shape[1])], 1)
    return np.sqrt(np.diag(inverse @ (s.T @ s) @ inverse) * n / (n - 1))


def regression(X, clicks, views, block, test):
    """Weighted regression through the origin, the one in spss/headers.sps.

    Each headline is measured against the clicks it would have had if every headline of its block worked the same,
    and every feature against its average in that block. Effects read as a share of the click rate: 0.05 is 5 % more clicks.
    """
    X, y, n, b = np.asarray(X, float), np.asarray(clicks, float), np.asarray(views, float), _codes(block)
    total = np.bincount(b, y)
    expected = n * (total / np.bincount(b, n))[b]
    root = np.sqrt(expected)
    lift = (y - expected) / root
    centre = np.stack([np.bincount(b, expected * X[:, j]) / total for j in range(X.shape[1])], 1)
    Z = root[:, None] * (X - centre[b])
    inverse = np.linalg.inv(Z.T @ Z)
    effect = inverse @ Z.T @ lift
    return effect, _sandwich(inverse, Z * (lift - Z @ effect)[:, None], test)


def poisson(X, clicks, views, block, test, tolerance=1e-10):
    """Poisson model with one level per block. Effects are logarithms: exp(b) - 1 is the change in the click rate."""
    X, y, n, b = np.asarray(X, float), np.asarray(clicks, float), np.asarray(views, float), _codes(block)
    total, beta = np.bincount(b, y), np.zeros(X.shape[1])
    for _ in range(100):
        w = n * np.exp(X @ beta)
        W = np.bincount(b, w)
        mean = total[b] * w / W[b]
        Z = X - np.stack([np.bincount(b, w * X[:, j]) / W for j in range(X.shape[1])], 1)[b]
        inverse = np.linalg.inv((Z * mean[:, None]).T @ Z)
        step = inverse @ Z.T @ (y - mean)
        beta += step
        if np.abs(step).max() < tolerance:
            break
    return beta, _sandwich(inverse, Z * (y - mean)[:, None], test)
