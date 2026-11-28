"""Small-n statistics, all exact (no normal approximations): Clopper-Pearson intervals, exact one-sided sign test
on discordant pairs (McNemar), Good-Turing unseen mass, Brier score."""
from __future__ import annotations

from collections import Counter

from scipy.stats import beta, binom


def clopper_pearson(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    lo = 0.0 if k == 0 else float(beta.ppf(alpha / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1 - alpha / 2, k + 1, n - k))
    return (round(lo, 4), round(hi, 4))


def upper_bound(k: int, n: int, alpha: float = 0.05) -> float:
    """One-sided upper bound on an error rate after k errors in n trials."""
    if n == 0:
        return 1.0
    return 1.0 if k == n else round(float(beta.ppf(1 - alpha, k + 1, n - k)), 4)


def sign_test_one_sided(wins: int, losses: int) -> float:
    """P(X >= wins) for X~Bin(wins+losses, 0.5): exact McNemar on discordant pairs, one-sided (improvement)."""
    n = wins + losses
    if n == 0:
        return 1.0
    return round(float(binom.sf(wins - 1, n, 0.5)), 4)


def min_wins_for(n_discordant: int, alpha: float) -> int | None:
    for w in range(n_discordant + 1):
        if sign_test_one_sided(w, n_discordant - w) <= alpha:
            return w
    return None


def good_turing_unseen(signatures: list[str]) -> dict:
    """Probability mass of unseen failure types ~ (#types seen exactly once) / (#observations)."""
    c = Counter(signatures)
    n = sum(c.values())
    f1 = sum(1 for v in c.values() if v == 1)
    return {"observations": n, "types": len(c), "singletons": f1,
            "p_unseen": round(f1 / n, 3) if n else None,
            "meaningful": n >= 10 and f1 < n}


def brier(probs: list[float], outcomes: list[int]) -> float | None:
    if not probs:
        return None
    return round(sum((p - o) ** 2 for p, o in zip(probs, outcomes)) / len(probs), 4)
