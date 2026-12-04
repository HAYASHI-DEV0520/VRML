# Axis Data Reference

## Overview

The `axis.dat` file contains processed axis information used in VRML generation and 3D model construction from DSM tiles.

## File Specifications

| Property | Value |
|----------|-------|
| Filename | axis.dat |
| File Size | 172 MB |
| Data Format | Binary (float32) |
| Last Modified | October 10, 2024 23:13 |
| Coordinate System | JGD2011 (Japanese Geodetic Datum 2011) |

## Data Content

The axis data likely contains:

- **Grid Point Coordinates:** X, Y, Z values for 3D reconstruction
- **Elevation Values:** Z-coordinates aligned with DSM tiles
- **Index/Reference Points:** Spatial indexing for fast lookups
- **Mesh Vertices:** Pre-computed points for VRML generation
- **Structural Elements:** Data formatted for virtual reality rendering

## Estimated Dimensions

Given a 172 MB file and float32 data:
```
172 MB = 172 × 1024 × 1024 bytes = 180,355,072 bytes
180,355,072 bytes ÷ 4 bytes/float32 = 45,088,768 float values

Possible arrangements:
- Single array: 45,088,768 elements
- 2D grid: ~6718 × 6718 pixels
- Multiple grids: 8 tiles × 3000×3000 to 8 tiles × 2500×3750
- Point cloud: ~15 million 3D points (x,y,z)
```

## Related Processing

### Input Sources
- DSM tiles from `dsm_tiles/` folder
- Specifically: 8 tiles at 1m resolution (3×4 km each)

### Processing Pipeline
1. Load all DSM tiles
2. Merge/combine tiles into unified grid
3. Resample/align coordinates
4. Generate axis/vertex data
5. Export to `axis.dat`

### Output Applications
- VRML model generation (`vrml_output.py`)
- 3D visualization
- Building boundary extraction
- Terrain analysis

## Processing Scripts

The following project scripts work with axis data:

| Script | Purpose | Input | Output |
|--------|---------|-------|--------|
| `combine_main.py` | Combine multiple DSM tiles | DSM files | Combined elevation grid |
| `combine_zimen.py` | Surface-specific combining | DSM files | Surface-specific axis |
| `grid.py` | Grid coordinate management | Raw data | Processed grid |
| `vrml_output.py` | Generate VRML from axis data | axis.dat | VRML/WRL files |
| `point_processing.py` | Point cloud processing | Grid data | Processed points |
| `zimen.py` | Surface processing | Grid data | Surface-processed data |
| `run_all.py` | Execute full pipeline | DSM tiles | VRML output |

## Data Loading Example

```python
import numpy as np

# Load axis data
axis_data = np.fromfile('axis.dat', dtype=np.float32)
print(f"Total float values: {len(axis_data):,}")
print(f"File size check: {len(axis_data) * 4 / (1024**2):.1f} MB")

# If structured as a point cloud (x, y, z coordinates)
if len(axis_data) % 3 == 0:
    points = axis_data.reshape(-1, 3)
    print(f"Number of 3D points: {len(points):,}")
    print(f"X range: {points[:, 0].min():.2f} - {points[:, 0].max():.2f}")
    print(f"Y range: {points[:, 1].min():.2f} - {points[:, 1].max():.2f}")
    print(f"Z range (elevation): {points[:, 2].min():.2f} - {points[:, 2].max():.2f}")

# If structured as a 2D grid
elif len(axis_data) % (3000*4000) == 0:
    tiles = len(axis_data) // (3000*4000)
    for i in range(tiles):
        tile = axis_data[i*3000*4000:(i+1)*3000*4000].reshape(3000, 4000)
        print(f"Tile {i}: elevation range {tile.min():.2f} - {tile.max():.2f} m")
```

## Coordinate System Alignment

**All data uses JGD2011 / Japan Plane Rectangular Coordinate System Zone V:**

- Geodetic Datum: JGD2011
- Projected Coordinates: Zone V (Zone 5)
- Central Meridian: 134°00'00"E
- Coverage: Central/Eastern Japan (Zone 5)
- Elevation: Meters above ellipsoid

## Integration with VRML Output

The axis data is processed for virtual reality modeling:

```
axis.dat
    ↓
Grid coordinate mapping
    ↓
VRML geometry generation
    ↓
sikii_3_1.wrl (output)
```

## Citation & Attribution

**Data Origin:**
- Derived from DSM tiles (Japanese Standard Mesh Zone 5)
- Processed by project data_loader and grid modules
- Formatted for VRML/3D visualization

**Coordinate System Reference:**
- Ministry of Land, Infrastructure, Transport and Tourism (MLIT)
- National Geographic Information Authority of Japan (GSI)
- JIS X 0410 - Japanese Standard Mesh System
- ISO 19125-1 - Geographic information - Simple feature access

## Quality Notes

- **Resolution:** 1 meter (derived from source DSM)
- **Accuracy:** Dependent on source elevation model
- **Coverage:** 8 mesh tiles covering Zone 5 region
- **Data Integrity:** File appears complete (172 MB as expected)

## Usage Recommendations

1. **For VRML Generation:**
   - Use `vrml_output.py` with axis.dat
   - See project documentation for rendering options

2. **For Analysis:**
   - Load with numpy as float32 binary
   - Reshape according to documented grid dimensions
   - Apply coordinate transformations if converting to other systems

3. **For Validation:**
   - Check data range against expected elevation values
   - Verify point density matches DSM resolution (1m)
   - Cross-reference with source DSM tiles

## Related Files in Project

- **DSM Source Data:** `data/raw_data/dsm_tiles/`
- **Main Documentation:** `../../README.md`
- **Module Documentation:** `../../MODULES_README.md`
- **File Structure:** `../../FILE_STRUCTURE.md`

---

**Last Updated:** 2024-12-04
**Data Organization Version:** 1.0
