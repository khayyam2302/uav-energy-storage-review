"""TOPSIS (Hwang and Yoon, 1981) with vector normalisation."""
import numpy as np
import params as P


def band(x, edges):
    """Score 1-5 from four ascending band edges."""
    return 1 + int(np.searchsorted(edges, x, side="right"))


def scores(arch):
    """Full score dict for one option. Battery power and cycle scores are
    computed from the data with the rubric thresholds; the rest are judged."""
    s = dict(P.TOPSIS_SCORES[arch])
    tech = arch if arch in P.BATTERIES else None
    if tech:
        b = P.BATTERIES[tech]
        s["power"] = band(b["p_inst"], P.POWER_BANDS)
        s["cycle"] = band(sum(b["cycles"]) / 2, P.CYCLE_BANDS)
    return s


def topsis(matrix, weights, benefit):
    """matrix: (n_alt, n_crit); weights sum to 1; benefit: bool per criterion.
    Returns the closeness coefficient C_i in [0, 1]."""
    x = np.asarray(matrix, float)
    w = np.asarray(weights, float)
    norm = x / np.sqrt((x ** 2).sum(axis=0))
    v = norm * w
    ideal = np.where(benefit, v.max(axis=0), v.min(axis=0))
    anti = np.where(benefit, v.min(axis=0), v.max(axis=0))
    d_pos = np.sqrt(((v - ideal) ** 2).sum(axis=1))
    d_neg = np.sqrt(((v - anti) ** 2).sum(axis=1))
    return d_neg / (d_pos + d_neg)


def rank_case(endurance_by_arch, weights=None, archs=None):
    """Rank options for one case. Options with NaN or zero endurance (not
    applicable, e.g. solar on a multirotor) are excluded."""
    crit = P.TOPSIS_CRITERIA
    w = np.array([c[2] for c in crit]) if weights is None else np.asarray(weights)
    benefit = np.array([c[3] for c in crit])
    pool = archs or list(endurance_by_arch)
    archs = [a for a in pool if a in P.TOPSIS_SCORES and np.isfinite(endurance_by_arch[a])
             and endurance_by_arch[a] > 0]
    rows = []
    for a in archs:
        s = scores(a)
        rows.append([endurance_by_arch[a]] + [s[k] for k, *_ in crit[1:]])
    c = topsis(np.array(rows), w, benefit)
    order = np.argsort(-c)
    ranks = {archs[i]: r + 1 for r, i in enumerate(order)}
    return {a: (float(c[i]), ranks[a]) for i, a in enumerate(archs)}


def first(res):
    return min(res, key=lambda a: res[a][1])


def weight_sensitivity(endurance_by_arch, n=P.TOPSIS_DRAWS, seed=P.TOPSIS_SEED, spread=0.3, archs=None):
    """Perturb each weight by +/- spread (uniform, renormalised) and record
    how often each option ranks first."""
    rng = np.random.default_rng(seed)
    base = np.array([c[2] for c in P.TOPSIS_CRITERIA])
    wins = {}
    for _ in range(n):
        w = base * rng.uniform(1 - spread, 1 + spread, base.size)
        w /= w.sum()
        b = first(rank_case(endurance_by_arch, w, archs))
        wins[b] = wins.get(b, 0) + 1
    return {a: k / n for a, k in wins.items()}
