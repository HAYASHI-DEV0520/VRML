# DSM Tiles - Detailed Reference

## Japanese Standard Mesh System (日本標準メッシュ) Reference

### Grid ID Breakdown

The DSM files use **2nd-level mesh** (3×4 km cells) from the Japanese Standard Mesh System.

#### Mesh ID Format: `53394{XY}`

| Component | Value | Meaning |
|-----------|-------|---------|
| First digit: 5 | Zone | Japan Plane Rectangular Coordinate System Zone 5 |
| 2nd digit: 3 | Latitude band | Approximately 36°00' - 40°00'N |
| 3rd digit: 3 | Longitude band | Within zone 5 |
| 4th digit: 9 | 1st level mesh | Specific 10×10 km cell |
| 5th-6th digits: {XY} | 2nd level mesh | Specific 3×4 km sub-cell within 1st level |

### Tile Descriptions

#### Zone 5 Tiles (53394xxx series)

```
Geographic Coverage: Zone 5 (Central/Eastern Japan)
Coordinate System: JGD2011 / Japan Plane Rectangular Coordinate System Zone V
```

**Tile Distribution:**
```
     [10]  [11]
     [20]  [21]
     [30]  [31]
     [40]  [41]
```

#### Individual Tile Metadata

| Grid ID | Quad Position | Approx. Location | Last Update | Status |
|---------|---------------|------------------|-------------|--------|
| 53394610 | Upper-Left (1,0) | Northwestern zone 5 | Oct 2024 | Recent |
| 53394611 | Upper-Right (1,1) | Northeastern zone 5 | Oct 2024 | Recent |
| 53394620 | Middle-Left (2,0) | Central-west zone 5 | Sep 2018 | Older |
| 53394621 | Middle-Right (2,1) | Central-east zone 5 | Sep 2018 | Older |
| 53394630 | Lower-middle-Left (3,0) | Southern-west zone 5 | Oct 2023 | Mid-age |
| 53394631 | Lower-middle-Right (3,1) | Southern-east zone 5 | Sep 2018 | Older |
| 53394640 | Bottom-Left (4,0) | Far southern-west zone 5 | Nov 2024 | Most Recent |
| 53394641 | Bottom-Right (4,1) | Far southern-east zone 5 | Sep 2018 | Older |

### Data Specifications

#### Format Details
- **File Type:** Binary DAT (single precision float - float32)
- **Byte Order:** System default (usually little-endian on modern systems)
- **Grid Resolution:** 1 meter pixel spacing
- **Typical Grid Dimensions:** 3000 × 4000 pixels (for 3km × 4km at 1m resolution)

#### Coordinate Systems

**Geodetic Reference:**
- System: JGD2011 (Japanese Geodetic Datum 2011)
- Ellipsoid: GRS80

**Projected Coordinate System:**
- System: Japan Plane Rectangular Coordinate System
- Zone: Zone V (Zone 5)
- Central Meridian: 134°00'00"E
- Scale Factor at Center: 0.9999
- False Easting: 500,000 m
- False Northing: 0 m

**Approximate Zone 5 Coverage:**
- Latitude Range: 36°00'N to 40°00'N
- Longitude Range: Within central Japan

### Data Units
- **Elevation:** Meters above ellipsoid (JGD2011)
- **Horizontal:** Meters (projected coordinates)
- **No Data Value:** Typically 0 or -9999 (check data documentation)

## Related References

### Japanese Standards
- **Ministry Reference:** 国土交通省地理情報部 (MLIT Geographic Information Division)
- **Mesh Standard:** 日本標準メッシュ (Japanese Standard Mesh System)
- **Standard Document:** JIS X 0410, ISO 19125-1

### Data Sources

The DSM data likely originates from:
1. **Aerial LiDAR Survey** - GSI/MLIT conducted national LiDAR campaigns
2. **ALOS-3 Satellite Data** - Japanese earth observation satellite
3. **National Topographic Database** - Regularly updated elevation models

### Processing Context

This data is used in the VRML project for:
- 3D terrain visualization
- Building height extraction
- Surface reconstruction
- Virtual reality modeling

## Loading Example in Python

```python
import numpy as np
from pathlib import Path

class DSMTileLoader:
    """Load DSM tiles from Japanese standard mesh"""
    
    # Typical dimensions for 3km × 4km at 1m resolution
    DEFAULT_HEIGHT = 3000  # 3 km
    DEFAULT_WIDTH = 4000   # 4 km
    
    @staticmethod
    def load_tile(grid_id, folder_path='dsm_tiles', 
                  height=DEFAULT_HEIGHT, width=DEFAULT_WIDTH):
        """
        Load a single DSM tile
        
        Args:
            grid_id: Mesh ID (e.g., '53394610')
            folder_path: Path to dsm_tiles folder
            height: Grid height in pixels (default 3000)
            width: Grid width in pixels (default 4000)
            
        Returns:
            numpy array of shape (height, width)
        """
        file_path = Path(folder_path) / f"{grid_id}_dsm_1m.dat"
        data = np.fromfile(file_path, dtype=np.float32)
        return data.reshape(height, width)
    
    @staticmethod
    def get_tile_bounds(grid_id, cell_size=1.0):
        """Get approximate bounds for a tile in JGD2011 coordinates"""
        # This would require a lookup table or calculation
        # based on the mesh ID and coordinate system
        pass

# Example usage:
tile_data = DSMTileLoader.load_tile('53394610')
print(f"Tile shape: {tile_data.shape}")
print(f"Elevation range: {tile_data.min():.2f} - {tile_data.max():.2f} m")
```

## Citation Format

### For Academic Papers

**BibTeX:**
```bibtex
@dataset{japan_dsm_zone5_2024,
  title={Digital Surface Model (DSM) - Japanese Standard Mesh Zone 5},
  author={{Ministry of Land, Infrastructure, Transport and Tourism (MLIT)}},
  year={2024},
  publisher={National Geographic Information Authority of Japan},
  note={1-meter resolution, JGD2011 coordinates, Zone V projection}
}
```

### For Documentation
"This research utilizes 1-meter resolution Digital Surface Model (DSM) data from the Japanese Standard Mesh System Zone 5, provided by the National Geographic Information Authority of Japan (GSI) under the MLIT open data initiative."

## Related Project Files

- **Data Loader:** `data_loader.py` - Implements tile loading
- **Grid Processing:** `grid.py` - Handles mesh grid operations
- **Point Processing:** `point_processing.py` - Processes elevation points
- **VRML Output:** `vrml_output.py` - Generates 3D visualization
- **Main Processing:** `run_all.py` - Batch tile processing

---

**Last Updated:** 2024-12-04
**Data Organization:** Structured for efficient access and processing
