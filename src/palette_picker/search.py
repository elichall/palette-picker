from __future__ import annotations

import warnings

import numpy as np

from palette_picker.metrics import (
    SUPPORTED_METRICS,
    _emd_from_cost,
    cost_matrix,
    hausdorff_distance,
    hungarian_distance,
)

_DEFAULT_MEMORY_THRESHOLD = 2**26


def _resolve_metric(metric: str, target_size: int, candidate_size: int) -> str:
    if metric not in SUPPORTED_METRICS:
        raise ValueError(f"unknown metric {metric!r}; expected one of {SUPPORTED_METRICS}")
    if metric == "hungarian" and target_size != candidate_size:
        warnings.warn(
            f"hungarian metric requires equal-size palettes "
            f"({target_size} vs {candidate_size}); falling back to hausdorff",
            stacklevel=3,
        )
        return "hausdorff"
    return metric


def _precompute_costs_vectorized(
    target_lab: np.ndarray,
    repository: list[np.ndarray],
    threshold: int,
) -> list[np.ndarray] | None:
    total_colors = sum(cand.shape[0] for cand in repository)
    if target_lab.shape[0] * total_colors > threshold:
        return None
    stacked = np.stack(repository)
    diff = target_lab[:, None, None, :] - stacked[None, :, :, :]
    return [np.linalg.norm(diff[:, i], axis=-1) for i in range(len(repository))]


def rank_repository(
    target_lab: np.ndarray,
    repository: list[np.ndarray],
    metric: str = "hungarian",
    memory_threshold_elements: int = _DEFAULT_MEMORY_THRESHOLD,
) -> list[tuple[int, float]]:
    """Rank candidates by distance to the target; returns [(index, score)] ascending."""
    if not repository:
        raise ValueError("repository is empty")
    target_lab = np.asarray(target_lab, dtype=np.float64)
    if target_lab.ndim != 2 or target_lab.shape[1] != 3:
        raise ValueError(f"target must have shape (N, 3), got {target_lab.shape}")

    resolved_metrics = [
        _resolve_metric(metric, target_lab.shape[0], cand.shape[0]) for cand in repository
    ]
    use_vectorized = all(m in ("hungarian", "emd") for m in resolved_metrics)
    costs = (
        _precompute_costs_vectorized(target_lab, repository, memory_threshold_elements)
        if use_vectorized
        else None
    )

    scores: list[tuple[int, float]] = []
    for i, cand_lab in enumerate(repository):
        m = resolved_metrics[i]
        if m == "hungarian":
            c = costs[i] if costs is not None else cost_matrix(target_lab, cand_lab)
            score = hungarian_distance(c)
        elif m == "emd":
            c = costs[i] if costs is not None else cost_matrix(target_lab, cand_lab)
            score = _emd_from_cost(c)
        else:
            score = hausdorff_distance(target_lab, cand_lab)
        scores.append((i, score))
    scores.sort(key=lambda item: item[1])
    return scores


def find_best(
    target_lab: np.ndarray,
    repository: list[np.ndarray],
    metric: str = "hungarian",
    memory_threshold_elements: int = _DEFAULT_MEMORY_THRESHOLD,
) -> tuple[int, float]:
    """Return the (index, score) of the closest palette in the repository."""
    return rank_repository(
        target_lab,
        repository,
        metric=metric,
        memory_threshold_elements=memory_threshold_elements,
    )[0]
