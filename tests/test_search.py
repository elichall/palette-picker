import numpy as np
import pytest

from palette_picker.color import colors_to_lab
from palette_picker.search import find_best, rank_repository

RED = "#ff0000"
GREEN = "#00ff00"
BLUE = "#0000ff"


def test_find_best_exact_match():
    target = colors_to_lab([RED, GREEN, BLUE])
    repo = [
        colors_to_lab([GREEN, GREEN, GREEN]),
        colors_to_lab([RED, GREEN, BLUE]),
        colors_to_lab([BLUE, RED, GREEN]),
    ]
    index, score = find_best(target, repo)
    assert index in (1, 2)
    assert score == pytest.approx(0.0)


def test_rank_order_ascending():
    target = colors_to_lab([RED, GREEN, BLUE])
    repo = [
        colors_to_lab([GREEN, GREEN, GREEN]),
        colors_to_lab([BLUE, BLUE, BLUE]),
        colors_to_lab([RED, GREEN, BLUE]),
    ]
    ranked = rank_repository(target, repo, metric="hausdorff")
    assert ranked[0][1] == pytest.approx(0.0)
    scores = [score for _, score in ranked]
    assert scores == sorted(scores)


def test_empty_repository_raises():
    with pytest.raises(ValueError):
        rank_repository(colors_to_lab([RED]), [])


def test_vectorized_and_loop_paths_agree():
    target = colors_to_lab([RED, GREEN, BLUE])
    rng = np.random.default_rng(3)
    repo = [rng.random((3, 3)) * 100 for _ in range(8)]

    vectorized = rank_repository(target, repo, metric="hungarian")
    loop = rank_repository(target, repo, metric="hungarian", memory_threshold_elements=1)
    assert [s for _, s in vectorized] == pytest.approx([s for _, s in loop])
    assert [i for i, _ in vectorized] == [i for i, _ in loop]


def test_hungarian_falls_back_to_hausdorff_on_size_mismatch():
    target = colors_to_lab([RED, GREEN, BLUE])
    repo = [colors_to_lab([RED, GREEN])]
    with pytest.warns(UserWarning, match="falling back to hausdorff"):
        ranked = rank_repository(target, repo, metric="hungarian")
    assert len(ranked) == 1
    assert ranked[0][1] >= 0.0


def test_hungarian_no_warning_when_sizes_match():
    import warnings

    target = colors_to_lab([RED, GREEN, BLUE])
    repo = [colors_to_lab([RED, GREEN, BLUE])]
    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always")
        rank_repository(target, repo, metric="hungarian")
    assert not recorded
