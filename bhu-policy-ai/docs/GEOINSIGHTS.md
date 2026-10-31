# BhuPolicy AI — GeoInsights Interactive GIS

## 1. Spatial Architecture
The GeoInsights module connects verified land indicators to administrative boundary polygons:
- **Spatial Storage**: PostGIS geometries (`geometry_geojson`, centroid coordinates).
- **Classification Engine**:
  - **Equal Intervals**: Divides range into equal numeric segments:
    $$\Delta = \frac{\max(V) - \min(V)}{N}$$
  - **Quantiles**: Equal number of observations per bucket break:
    $$q_k = \text{Quantile}\left(V, \frac{k}{N}\right)$$
- **Null Value Integrity**: Missing or unverified data points are rendered as "Unavailable" rather than treated as zero.

---

## 2. Interactive Map Layer
Rendered through React-Leaflet with dynamic client-side loading to prevent Next.js SSR hydration mismatches. Provides:
- State and district boundary selection.
- Multi-tier choropleth shading.
- Region inspection panel with verified source provenance and reporting years.

