from __future__ import annotations

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist, directed_hausdorff

SUPPORTED_METRICS = ("hungarian", "hausdorff", "emd")


def cost_matrix(target_lab: np.ndarray, candidate_lab: np.ndarray) -> np.ndarray:
    """Pairwise Euclidean distances between target and candidate colors in L*a*b*."""
    return cdist(target_lab, candidate_lab, metric="euclidean")


def hungarian_distance(cost: np.ndarray) -> float:
    """Minimum total cost of the optimal 1:1 color pairing."""
    row_idx, col_idx = linear_sum_assignment(cost)
    return float(cost[row_idx, col_idx].sum())


def hausdorff_distance(target_lab: np.ndarray, candidate_lab: np.ndarray) -> float:
    """Directed Hausdorff distance from the target set to the candidate set."""
    (dist, _, _) = directed_hausdorff(target_lab, candidate_lab)
    return float(dist)


def _emd_from_cost(cost: np.ndarray) -> float:
    try:
        import ot
    except ImportError as exc:  # pragma: no cover - depends on optional dep
        raise ImportError("emd metric requires the 'pot' library") from exc

    n, m = cost.shape
    marginals = np.full(n, 1.0 / n)
    candidate_marginals = np.full(m, 1.0 / m)
    plan = ot.emd(marginals, candidate_marginals, cost)
    return float(np.sum(plan * cost))


def emd_distance(target_lab: np.ndarray, candidate_lab: np.ndarray) -> float:
    """Earth mover's distance treating each palette as a uniform color distribution."""
    return _emd_from_cost(cost_matrix(target_lab, candidate_lab))


def palette_distance(
    target_lab: np.ndarray,
    candidate_lab: np.ndarray,
    metric: str = "hungarian",
) -> float:
    """Set-to-set distance between two L*a*b* point clouds."""
    if metric == "hungarian":
        if target_lab.shape[0] != candidate_lab.shape[0]:
            raise ValueError(
                "hungarian metric requires equal-size palettes "
                f"({target_lab.shape[0]} vs {candidate_lab.shape[0]})"
            )
        return hungarian_distance(cost_matrix(target_lab, candidate_lab))
    if metric == "hausdorff":
        return hausdorff_distance(target_lab, candidate_lab)
    if metric == "emd":
        return emd_distance(target_lab, candidate_lab)
    raise ValueError(f"unknown metric {metric!r}; expected one of {SUPPORTED_METRICS}")
