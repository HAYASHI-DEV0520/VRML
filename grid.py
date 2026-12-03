# ==============================
# 座標のグループ化・グリッド生成
# ==============================

import numpy as np


def align_axis(values, eps):
    """近い値を同じ座標としてグループ化する."""
    if not np.isfinite(values).all():
        raise ValueError("座標に有限でない値が含まれています")

    order = np.argsort(values)
    sorted_values = values[order]
    starts = np.r_[0, np.flatnonzero(np.diff(sorted_values) > eps) + 1]
    ends = np.r_[starts[1:], values.size]
    centers = np.add.reduceat(sorted_values, starts) / (ends - starts)

    indices = np.empty(values.size, dtype=np.int32)
    for index, (start, end) in enumerate(zip(starts, ends)):
        indices[order[start:end]] = index

    return indices, centers


def create_grid(points, eps_x, eps_y):
    """グリッドを作成し、各点のグリッド座標を返す."""
    cols, x_grid = align_axis(points[:, 0], eps_x)
    rows, y_grid = align_axis(points[:, 1], eps_y)

    grid = np.full((len(y_grid), len(x_grid)), -1, dtype=int)
    grid[rows, cols] = np.arange(len(rows))

    return grid, x_grid, y_grid
