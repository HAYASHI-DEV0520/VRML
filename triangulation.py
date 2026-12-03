# ==============================
# 三角形分割
# ==============================

import numpy as np
from scipy.spatial import Delaunay, QhullError


def triangulate(points):
    """XY平面でドロネー三角形分割する."""
    if len(points) < 3:
        return np.empty((0, 3), dtype=int)

    xy_points = points[:, :2]

    try:
        triangles = Delaunay(xy_points).simplices
    except QhullError:
        print("三角形分割できない点群がありました")
        return np.empty((0, 3), dtype=int)

    # 三角形の頂点を反時計回りに統一
    for triangle in triangles:
        a = points[triangle[0]]
        b = points[triangle[1]]
        c = points[triangle[2]]

        cross = (
            (b[0] - a[0]) * (c[1] - a[1])
            - (b[1] - a[1]) * (c[0] - a[0])
        )

        if cross < 0:
            triangle[1], triangle[2] = triangle[2], triangle[1]

    return triangles
