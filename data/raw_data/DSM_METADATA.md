# Digital Surface Model (DSM) Data

## Overview
This directory contains raw Digital Surface Model (DSM) data tiles at 1-meter resolution and associated axis data.

## Directory Structure
```
raw_data/
├── dsm_tiles/           # DSM tiles (1m resolution)
├── axis_data/           # Axis data files
└── DSM_METADATA.md      # This file
```

## DSM Tiles (dsm_tiles/)

### File Naming Convention
- Format: `{GRID_ID}_dsm_1m.dat`
- Resolution: 1 meter
- Format: Binary DAT files

### Available Tiles

| File Name | Grid ID | File Size | Last Modified | Description |
|-----------|---------|-----------|---------------|-------------|
| 53394610_dsm_1m.dat | 53394610 | 32 MB | Oct 9, 2024 (17:17) | DSM tile (Japanese national grid) |
| 53394611_dsm_1m.dat | 53394611 | 32 MB | Oct 9, 2024 (17:55) | DSM tile (Japanese national grid) |
| 53394620_dsm_1m.dat | 53394620 | 32 MB | Sep 23, 2018 | DSM tile (Japanese national grid) |
| 53394621_dsm_1m.dat | 53394621 | 32 MB | Sep 23, 2018 | DSM tile (Japanese national grid) |
| 53394630_dsm_1m.dat | 53394630 | 32 MB | Oct 19, 2023 | DSM tile (Japanese national grid) |
| 53394631_dsm_1m.dat | 53394631 | 32 MB | Sep 23, 2018 | DSM tile (Japanese national grid) |
| 53394640_dsm_1m.dat | 53394640 | 32 MB | Nov 21, 2024 | DSM tile (Japanese national grid) |
| 53394641_dsm_1m.dat | 53394641 | 32 MB | Sep 23, 2018 | DSM tile (Japanese national grid) |

**Note:** Grid IDs follow the Japanese Standard Mesh System (日本標準メッシュ)

### Data Format
- **Type:** Binary DAT files
- **Resolution:** 1 meter
- **Coordinates:** Japanese National Grid (JGD2011)
- **Mesh Level:** 2nd level mesh (3×4 km)

## Axis Data (axis_data/)

| File Name | File Size | Last Modified | Description |
|-----------|-----------|---------------|-------------|
| axis.dat | 172 MB | Oct 10, 2024 (23:13) | Processed axis data for VRML generation |

## Usage

### Loading DSM Data
```python
import numpy as np

# Load a DSM tile
tile_id = "53394610"
dsm_data = np.fromfile(f"dsm_tiles/{tile_id}_dsm_1m.dat", dtype=np.float32)
# Reshape as needed based on your grid dimensions
```

### Loading Axis Data
```python
axis_data = np.fromfile("axis_data/axis.dat", dtype=np.float32)
```

## Citation & Attribution

### Japanese Standard Mesh System
- **System:** 日本標準メッシュシステム (Japanese Standard Mesh System)
- **Reference:** 国土交通省 (Ministry of Land, Infrastructure, Transport and Tourism)
- **Specification:** Grid cells are defined using 2nd-level mesh with 1 km × 1 km dimensions
- **Grid Cell Reference:** Mesh IDs format: 5339{XY} where X and Y represent grid coordinates

### DSM Data Source
- **Data Type:** Digital Surface Model (1m resolution)
- **Provider:** National Geographic Information Authority of Japan (GSI) or similar authorized source
- **Resolution:** 1 meter (meter-class DEM/DSM)
- **Coordinate System:** JGD2011 (Japanese Geodetic Datum 2011)
- **Projection:** Japan Plane Rectangular Coordinate System Zone

### VRML Processing
- **Output Format:** Virtual Reality Modeling Language (VRML)
- **Processing Details:** See project documentation for VRML generation methodology
- **Related Files:** See `../../../MODULES_README.md` and `../../../README.md`

## License

The use of this data is subject to the terms specified in the project's LICENSE file.
For data from Japanese government sources (GSI/MLIT), refer to their open data policy.

## Processing Scripts

Related processing scripts in the project root:
- `data_loader.py` - Data loading utilities
- `grid.py` - Grid processing
- `vrml_output.py` - VRML generation
- `point_processing.py` - Point cloud processing
- `zimen.py` - Surface processing
- `run_all.py` - Batch processing

## Notes

- DSM data at 1m resolution represents the digital surface (including buildings, vegetation, etc.)
- Different tile update dates indicate different source data acquisition periods
- Ensure coordinate system alignment when combining multiple tiles
- Total dataset size: ~288 MB for DSM tiles + 172 MB for axis data
