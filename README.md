# Palm Clusters / דקליות
Static research dashboard (GitHub Pages): https://eliezerba.github.io/PalmClusters/
Open index.html directly to view it locally. Leaflet and the basemaps need internet; data and photos are local.

## Data versions
The data live in numbered workbooks, data/versions/PalmClusters_vN.xlsx, with four sheets:
- Points: ID, area, coordinates, crowns, notes. IDs are permanent: do not renumber.
- Areas: crowns without coordinates, map links, notes. Any column added here (or in Points) appears in the app's table.
- Versions, Changes: the history, written automatically.

When a new workbook arrives, either an edited PalmClusters_vN.xlsx or Roy Galili's own format:

    pip install numpy openpyxl shapely pyproj
    python import_version.py NEW_FILE.xlsx 2027-01-15
    python build_data.py

The first command saves it as the next version, carries the notes over by ID, and logs what changed. The second rebuilds the site's data.
Earlier versions are never overwritten.

## Photos
Files are in photos/, max 2000px. data/photos.json assigns each one to an area and keeps its original name. Historical photographs are included as catalogued, not independently authenticated.
