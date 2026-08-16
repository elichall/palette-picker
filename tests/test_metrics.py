import itertools

import numpy as np
import pytest

from palette_picker.metrics import (
    cost_matrix,
    emd_distance,
    hausdorff_distance,
    hungarian_distance,
    palette_distance,
)


def _brute_force_assignment(cost):
    n = cost.shape[0]
    best = float("inf")
    for perm in itertools.permutations(range(cost.shape[1]), n):
        best = min(best, sum(cost[i, perm[i]] for i in range(n)))
    return best


@pytest.mark.parametrize("size", [3, 4])
def test_hungarian_matches_brute_force(size, seed=0):
    rng = np.random.default_rng(seed)
    cost = rng.random((size, size + 2))
    expected = _brute_force_assignment(cost)
    assert hungarian_distance(cost) == pytest.approx(expected)


def test_hungarian_square_identity_zero():
    cost = np.array([[0.0, 100.0], [100.0, 0.0]])
    assert hungarian_distance(cost) == 0.0


def test_palette_distance_hungarian_requires_equal_sizes():
    a = np.zeros((3, 3))
    b = np.zeros((2, 3))
    with pytest.raises(ValueError):
        palette_distance(a, b, metric="hungarian")


def test_cost_matrix_shape():
    target = np.random.default_rng(0).random((3, 3))
    cand = np.random.default_rng(1).random((5, 3))
    c = cost_matrix(target, cand)
    assert c.shape == (3, 5)
    assert np.all(c >= 0.0)


def test_hausdorff_known_value_and_asymmetry():
    a = np.array([[0.0, 0.0, 0.0]])
    b = np.array([[10.0, 0.0, 0.0], [0.0, 0.0, 0.0]])
    assert hausdorff_distance(a, b) == pytest.approx(0.0)
    assert hausdorff_distance(b, a) == pytest.approx(10.0)


def test_hausdorff_zero_for_identical_sets():
    pts = np.array([[0.0, 0.0, 0.0], [10.0, 5.0, 3.0]])
    assert hausdorff_distance(pts, pts) == 0.0


def test_emd_identical_distributions_zero():
    pts = np.array([[0.0, 0.0, 0.0], [10.0, 5.0, 3.0]])
    assert emd_distance(pts, pts) == pytest.approx(0.0)


def test_emd_equals_hungarian_scaled_for_equal_sets():
    rng = np.random.default_rng(7)
    a = rng.random((4, 3)) * 100
    b = rng.random((4, 3)) * 100
    hungarian = hungarian_distance(cost_matrix(a, b))
    assert emd_distance(a, b) == pytest.approx(hungarian / 4)


def test_palette_distance_dispatch_and_unknown_metric():
    a = np.zeros((3, 3))
    b = np.eye(3)
    assert palette_distance(a, b, metric="hausdorff") >= 0.0
    assert palette_distance(a, b, metric="emd") >= 0.0
    with pytest.raises(ValueError):
        palette_distance(a, b, metric="bogus")
