# ==============================
# 建物の処理
# ==============================

import numpy as np
from scipy.ndimage import label
from config import MIN_BUILDING_POINTS


def divide_buildings(building_grid):
    """隣接する建物の点をグループ分けする."""
    structure = np.array([
        [0, 1, 0],
        [1, 1, 1],
        [0, 1, 0]
    ])

    labels, count = label(building_grid, structure)
    return labels, count


def extract_building_groups(points, grid, building_grid, building_labels, 
                           building_count, building_keep, triangulate_func):
    """建物をグループ分けし、3角形分割を行う."""
    #building_gridは消してもいいかも
    building_groups = []    #三角形分割した建物を格納するリスト.
    building_after = 0  #削減後に残った建物の点数.

    for group_id in range(1, building_count + 1):
        group_grid = building_labels == group_id    #あるgroup_idに属するのだけ取り出す.
        group_ids = grid[group_grid]    #そのID.

        #ちっちゃいのは残さない(削減前)
        if len(group_ids) < MIN_BUILDING_POINTS:
            continue

        #keepがtrueのものだけ.
        selected_ids = group_ids[building_keep[group_ids]]

        if len(selected_ids) < 3:
            continue

        group_points = points[selected_ids]
        group_triangles = triangulate_func(group_points)

        if len(group_triangles) == 0:
            continue

        building_groups.append((group_points, group_triangles)) #三角形分割に成功した建物の点群と三角形データ.
        building_after += len(group_points) #建物の点数.

    return building_groups, building_after
