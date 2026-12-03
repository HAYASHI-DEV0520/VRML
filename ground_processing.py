# ==============================
# 地面の処理
# ==============================

import numpy as np
from collections import deque
from config import GROUND_RATE, GROUND_BORDER, SMOOTH_ROUNDS, SMOOTH_BORDER


def judge_field(points, grid, valid_grid):
    """低い点を基準にして、隣接する地面の点を判定する."""
    ground_grid = np.zeros(grid.shape, dtype=bool)

    valid_ids = grid[valid_grid]
    heights = points[valid_ids, 2]

    if len(heights) == 0:
        return ground_grid

    border = np.percentile(heights, GROUND_RATE * 100)
    seeds = valid_grid & (points[np.maximum(grid, 0), 2] <= border)

    queue = deque()

    for i, j in zip(*np.where(seeds)):
        ground_grid[i, j] = True
        queue.append((i, j))

    while queue:
        i, j = queue.popleft()
        current_id = grid[i, j]
        current_z = points[current_id, 2]

        for x, y in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
            ni = i + x
            nj = j + y

            if not (0 <= ni < len(grid) and 0 <= nj < len(grid[i])):
                continue

            if not valid_grid[ni, nj] or ground_grid[ni, nj]:
                continue

            neighbor_id = grid[ni, nj]
            neighbor_z = points[neighbor_id, 2]

            if neighbor_z - current_z <= GROUND_BORDER:
                ground_grid[ni, nj] = True
                queue.append((ni, nj))

    return ground_grid


def fill_ground_holes(points, grid, ground_grid, x_grid):
    """地面の高さを行ごとに補間する."""
    ground_surface = np.full(grid.shape, np.nan)

    for i in range(len(grid)):
        ground_cols = np.where(ground_grid[i])[0]

        if len(ground_cols) == 0:
            continue

        ground_ids = grid[i, ground_cols]
        ground_heights = points[ground_ids, 2]

        if len(ground_cols) == 1:
            ground_surface[i, :] = ground_heights[0]
        else:
            ground_surface[i, :] = np.interp(
                np.arange(len(x_grid)),
                ground_cols,
                ground_heights
            )

    return ground_surface


def smoothing_field(ground_surface):
    """地面の高さを四近傍平均で平滑化."""
    for _ in range(SMOOTH_ROUNDS):
        new_surface = ground_surface.copy()

        for i in range(1, len(ground_surface) - 1):
            for j in range(1, len(ground_surface[i]) - 1):
                current_z = ground_surface[i, j]

                if not np.isfinite(current_z):
                    continue

                neighbors = []

                for x, y in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                    neighbor_z = ground_surface[i + x, j + y]

                    if np.isfinite(neighbor_z) and abs(neighbor_z - current_z) <= SMOOTH_BORDER:
                        neighbors.append(neighbor_z)

                if len(neighbors) > 0:
                    new_surface[i, j] = (current_z + sum(neighbors)) / (len(neighbors) + 1)

        ground_surface = new_surface

    return ground_surface


def process_ground(points, grid, ground_grid, x_grid):
    """地面を補完・平滑化して返す."""
    ground_surface = fill_ground_holes(points, grid, ground_grid, x_grid)
    ground_surface = smoothing_field(ground_surface)

    for i, j in zip(*np.where(ground_grid)):
        point_id = grid[i, j]
        points[point_id, 2] = ground_surface[i, j]

    return ground_surface
