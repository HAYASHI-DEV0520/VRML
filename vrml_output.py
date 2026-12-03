# ==============================
# VRML出力
# ==============================

import numpy as np
from config import GROUND_CREASE_ANGLE, BUILDING_CREASE_ANGLE


def write_shape(f, points, triangles, color, crease_angle):
    """1つのShapeをVRMLに出力する."""
    if len(points) < 3 or len(triangles) == 0:
        return

    # VRMLの座標: x=X, y=Z(高さ), z=-Y
    vrml_points = np.column_stack([
        points[:, 0],
        points[:, 2],
        points[:, 1]
    ])

    f.write("Shape {\n")
    f.write(
        "  appearance Appearance { material Material { "
        f"diffuseColor {color[0]} {color[1]} {color[2]} "
        "ambientIntensity 0.25 "
        "} }\n"
    )

    f.write("  geometry IndexedFaceSet {\n")
    f.write("    solid FALSE\n")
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

    for triangle in triangles:
        f.write(
            f"        {triangle[0]},"
            f"{triangle[1]},"
            f"{triangle[2]},-1,\n"
        )

    f.write("    ]\n")
    f.write("  }\n")
    f.write("}\n")


def write_vrml(path, ground_points, ground_triangles, building_groups):
    """地面と建物を別々のShapeとしてVRMLに出力する."""
    with open(path, "w") as f:
        f.write("#VRML V2.0 utf8\n")

        # 地面（緑色）
        write_shape(
            f,
            ground_points,
            ground_triangles,
            (0.3, 0.5, 0.3),
            GROUND_CREASE_ANGLE
        )

        # 建物（灰色）
        for building_points, building_triangles in building_groups:
            write_shape(
                f,
                building_points,
                building_triangles,
                (0.7, 0.7, 0.7),
                BUILDING_CREASE_ANGLE
            )
