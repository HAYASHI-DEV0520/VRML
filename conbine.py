import sys
import numpy as np
from scipy.spatial import Delaunay, cKDTree

files = [
    "53394610_dsm_1m.dat",
    "53394611_dsm_1m.dat",
    "53394620_dsm_1m.dat",
    "53394621_dsm_1m.dat",
    "53394630_dsm_1m.dat",
    "53394631_dsm_1m.dat",
    "53394640_dsm_1m.dat",
    "53394641_dsm_1m.dat",
]

NODATA = -9999.99


def read_dad():
    """グリッド作成に使うX座標と符号反転したY座標を読み込む."""
    coordinate_parts = []

    for filename in files:
        with open(filename) as f:
            coordinate_parts.append(
                np.loadtxt(f, usecols=(0, 1, 2), dtype=np.float32, ndmin=2)
            )

    points = np.concatenate(coordinate_parts, axis=0)
    points[:, 1] *= -1
    return points


# 近い値でグループ化
def align_axis(values, eps):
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


def miss_point(points, grid):
    """欠損値を周囲8点のうち小さい方から4番目の値で補完する."""

    for i in range(len(grid)):
        for j in range(len(grid[i])):

            point_index = grid[i, j]

            # 点が存在しない場所は飛ばす
            if point_index < 0:
                continue

            if points[point_index, 2] == NODATA:

                neighbors = []

                for x in range(-1, 2):
                    for y in range(-1, 2):

                        if x == 0 and y == 0:
                            continue

                        ni = i + x
                        nj = j + y

                        if not (0 <= ni < grid.shape[0]):
                            continue

                        if not (0 <= nj < grid.shape[1]):
                            continue

                        neighbor_index = grid[ni, nj]

                        if neighbor_index < 0:
                            continue

                        z = points[neighbor_index, 2]

                        if z != NODATA and np.isfinite(z):
                            neighbors.append(z)

                neighbors.sort()

                if len(neighbors) > 0:
                    points[point_index, 2] = neighbors[(len(neighbors) - 1) // 2]


def calc_curvs(points, grid):
    """曲率を計算する。計算できない点は-1を格納する."""

    curvs = [-1] * len(points)

    dx = 1.0
    dy = 1.0

    for i in range(1, len(y_grid) - 1):
        for k in range(1, len(x_grid) - 1):

            if np.any(grid[i-1:i+2, k-1:k+2] < 0):
                continue

            # 周囲に欠損値が残っている場合も計算しない
            indices = grid[i-1:i+2, k-1:k+2]
            heights = points[indices, 2]

            if np.any(heights == NODATA) or not np.isfinite(heights).all():
                continue

            Dxx = (
                points[grid[i, k+1], 2]
                - 2 * points[grid[i, k], 2]
                + points[grid[i, k-1], 2]
            ) / dx**2

            Dyy = (
                points[grid[i+1, k], 2]
                - 2 * points[grid[i, k], 2]
                + points[grid[i-1, k], 2]
            ) / dy**2

            Dxy = (
                points[grid[i+1, k+1], 2]
                - points[grid[i+1, k-1], 2]
                - points[grid[i-1, k+1], 2]
                + points[grid[i-1, k-1], 2]
            ) / (4 * dx * dy)

            curv = np.sqrt(Dxx**2 + 2 * Dxy**2 + Dyy**2)

            curvs[grid[i, k]] = curv

    print("\n曲率最大", max(curvs))
    print("曲率最小", min(curvs))

    strs = '\n'.join(map(str, curvs))
    with open("curvs.txt", 'wt') as f:
        f.write(strs)

    return curvs


def reduce_points2(points, curvs, sikii):
    """曲率が閾値以上の点と、格子の外周など計算できない点を残す."""

    reduced_points = []

    for i in range(len(points)):

        # 欠損値はVRMLに含めない
        if points[i, 2] == NODATA or not np.isfinite(points[i, 2]):
            continue

        if curvs[i] == -1 or curvs[i] >= sikii:
            reduced_points.append(points[i])

    return reduced_points


def zimen(grid, points):
    """低い点を種として、周囲に広がる地面の点を判定する."""

    grid = grid.copy()

    # 欠損値や高さが不正な点を除外
    valid = grid >= 0
    invalid_indices = grid[valid]

    invalid_points = (
        (points[invalid_indices, 2] == NODATA)
        | (~np.isfinite(points[invalid_indices, 2]))
    )

    valid_cells = np.argwhere(valid)
    for cell, invalid in zip(valid_cells, invalid_points):
        if invalid:
            grid[cell[0], cell[1]] = -1

    valid = grid >= 0
    indices = grid[valid]

    if len(indices) == 0:
        return np.array([], dtype=int)

    # Z座標が低い順に並べる
    order = np.argsort(points[indices, 2])

    # 低い方から1/4を地面の種にする
    n = len(indices)
    seeds = indices[order[:max(1, n // 4)]]

    ground = list(seeds)

    # 点の番号から格子上の位置を取得できるようにする
    cells = {
        grid[i, j]: (i, j)
        for i, j in np.argwhere(valid)
    }

    stack = list(seeds)

    while stack:
        current = stack.pop()

        i, j = cells[current]

        neighbors = [
            (i-1, j),
            (i+1, j),
            (i, j-1),
            (i, j+1)
        ]

        for ni, nj in neighbors:

            if not (0 <= ni < grid.shape[0] and 0 <= nj < grid.shape[1]):
                continue

            neighbor = grid[ni, nj]

            if neighbor == -1:
                continue

            dz = abs(points[neighbor, 2] - points[current, 2])

            if dz < 2 and neighbor not in ground:
                ground[neighbor] = True
                stack.append(neighbor)

    return np.array(list(ground), dtype=int)


try:
    points = read_dad()

except FileNotFoundError as error:
    print(f"ファイルが見つかりません: {error.filename}")
    sys.exit(1)


print(len(points))


# 調整するパラメータ
EPS_X = 0.3
EPS_Y = 0.3

cols, x_grid = align_axis(points[:, 0], EPS_X)
rows, y_grid = align_axis(points[:, 1], EPS_Y)

print("X方向の列数:", len(x_grid))
print("Y方向の行数:", len(y_grid))


# 2次元配列を作成（-1は点が存在しない場所）
grid = np.full(
    (len(y_grid), len(x_grid)),
    -1,
    dtype=int
)

# 格子に元の点の番号を格納
grid[rows, cols] = np.arange(len(rows))


# 欠損値を補完
miss_point(points, grid)


before = len(points)

print("元の点数", before)


if input("ENTERでcurvs.txtから読み込み: "):
    curvs = calc_curvs(points, grid)

else:
    try:
        with open("curvs.txt", "rt") as f:
            curvs = [float(line) for line in f.read().splitlines()]

        if len(curvs) != len(points):
            print("点数が異なるため、曲率を再計算します")
            curvs = calc_curvs(points, grid)

    except FileNotFoundError:
        curvs = calc_curvs(points, grid)


# 曲率の閾値
i = 1

reduced_points = reduce_points2(points, curvs, i)

after = len(reduced_points)

print(
    "sikii =", i,
    "点数:", after,
    "削減率:", 1 - after / before
)


# 曲率によって残す点の元のインデックスも取得する
keep_indices = np.array([
    index
    for index in range(len(points))
    if points[index, 2] != NODATA
    and np.isfinite(points[index, 2])
    and (curvs[index] == -1 or curvs[index] >= i)
], dtype=int)

points_to_vrml = np.asarray(reduced_points)


# --------------------------------------------------
# ここからVRML化の処理
# --------------------------------------------------


def triangulate(points):
    """XY平面でドロネー三角形分割する."""

    xy_points = points[:, :2]

    triangles = Delaunay(xy_points).simplices.copy()

    # 三角形の頂点を反時計回りに統一
    for index, triangle in enumerate(triangles):

        a = points[triangle[0]]
        b = points[triangle[1]]
        c = points[triangle[2]]

        cross = (
            (b[0] - a[0]) * (c[1] - a[1])
            - (b[1] - a[1]) * (c[0] - a[0])
        )

        if cross < 0:
            triangles[index] = triangle[::-1]

    return triangles


def make_prism(top_points, bottom_points, triangles):
    """
    上面・底面・側面から閉じた立体を作る。

    top_points: 上面の点
    bottom_points: 底面の点
    triangles: 上面の三角形
    """

    n = len(top_points)

    # 上面と底面の点を結合
    vertices = np.vstack([top_points, bottom_points])

    faces = []

    # 上面の三角形
    # VRML座標では上向きになるように順番を逆にする
    top_faces = triangles[:, [0, 2, 1]]

    for triangle in top_faces:
        faces.append(list(triangle))

    # 底面の三角形
    for triangle in triangles:
        faces.append([
            triangle[0] + n,
            triangle[1] + n,
            triangle[2] + n
        ])

    # 上面の三角形に1回だけ現れる辺が外周
    edge_count = {}

    for triangle in top_faces:
        for j in range(3):

            a = int(triangle[j])
            b = int(triangle[(j + 1) % 3])

            key = tuple(sorted((a, b)))

            if key not in edge_count:
                edge_count[key] = [1, a, b]
            else:
                edge_count[key][0] += 1

    # 外周に側面を追加
    for count, a, b in edge_count.values():

        if count == 1:
            faces.append([
                a,
                a + n,
                b + n,
                b
            ])

    return vertices, faces


def write_shape(f, top_points, bottom_points, triangles, color, crease_angle):
    """1つの閉じた立体をVRMLに出力する."""

    vertices, faces = make_prism(
        top_points,
        bottom_points,
        triangles
    )

    # VRMLの座標: x=X, y=Z(高さ), z=Y
    vrml_points = np.column_stack([
        vertices[:, 0],
        vertices[:, 2],
        vertices[:, 1]
    ])

    f.write("Shape {\n")

    f.write(
        "  appearance Appearance {\n"
        "    material Material {\n"
        f"      diffuseColor {color[0]} {color[1]} {color[2]}\n"
        "    }\n"
        "  }\n"
    )

    f.write("  geometry IndexedFaceSet {\n")
    f.write("    solid TRUE\n")
    f.write(f"    creaseAngle {crease_angle}\n")

    f.write("    coord Coordinate {\n")
    f.write("      point [\n")

    for point in vrml_points:
        f.write(
            f"        {point[0]} {point[1]} {point[2]},\n"
        )

    f.write("      ]\n")
    f.write("    }\n")

    f.write("    coordIndex [\n")

    for face in faces:
        f.write(
            "      "
            + ", ".join(map(str, face))
            + ", -1\n"
        )

    f.write("    ]\n")
    f.write("  }\n")
    f.write("}\n")


def write_vrml(path, objects):
    """複数の立体を1つのVRMLファイルに出力する."""

    with open(path, "w") as f:

        f.write("#VRML V2.0 utf8\n")

        for obj in objects:
            write_shape(
                f,
                obj[0],
                obj[1],
                obj[2],
                obj[3],
                obj[4]
            )


# --------------------------------------------------
# 地面と建物を分類
# --------------------------------------------------

ground_indices = zimen(grid, points)

# 元のpointsのインデックス順に地面かどうかを記録
ground_mask = np.zeros(len(points), dtype=bool)
ground_mask[ground_indices] = True

# 曲率によって残した点だけに絞る
ground_mask = ground_mask[keep_indices]

ground_points = points_to_vrml[ground_mask]
building_points = points_to_vrml[~ground_mask]

print("地面の点数:", len(ground_points))
print("建物などの点数:", len(building_points))


# --------------------------------------------------
# 地面の立体を作成
# --------------------------------------------------

ground_triangles = triangulate(ground_points)

# 地面の底面を地形の最低点から1m下に作る
GROUND_THICKNESS = 1.0

ground_bottom_z = np.min(ground_points[:, 2]) - GROUND_THICKNESS

ground_bottom_points = ground_points.copy()
ground_bottom_points[:, 2] = ground_bottom_z

# 地面の色は緑、creaseAngleは1.2
ground_object = (
    ground_points,
    ground_bottom_points,
    ground_triangles,
    (0.1, 0.8, 0.1),
    1.2
)


# --------------------------------------------------
# 建物の立体を作成
# --------------------------------------------------

building_object = None

if len(building_points) >= 3:

    building_triangles = triangulate(building_points)

    # 地面の点から、建物の各点に最も近い地面の高さを探す
    ground_tree = cKDTree(ground_points[:, :2])

    distances, nearest_indices = ground_tree.query(
        building_points[:, :2]
    )

    # 建物の点と同じXY座標に、地面の高さを持つ根元の点を作る
    building_bottom_points = building_points.copy()

    building_bottom_points[:, 2] = (
        ground_points[nearest_indices, 2]
    )

    # 建物の色は赤、creaseAngleは0.2
    building_object = (
        building_points,
        building_bottom_points,
        building_triangles,
        (0.9, 0.1, 0.1),
        0.2
    )


# --------------------------------------------------
# 3種類のVRMLを出力
# --------------------------------------------------

# 1. 全体（地面＋建物）
all_objects = [ground_object]

if building_object is not None:
    all_objects.append(building_object)

write_vrml("all.wrl", all_objects)


# 2. 地面のみ
write_vrml("ground.wrl", [ground_object])


# 3. 建物のみ
if building_object is not None:
    write_vrml("buildings.wrl", [building_object])


print("VRML出力:")
print("all.wrl")
print("ground.wrl")
print("buildings.wrl")