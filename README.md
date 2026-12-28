# Palm Clusters — Stage 2
Open index.html directly after extracting the ZIP. Internet is required for Leaflet and basemaps; photos and research data are local.
58 images from nine matched locations, compressed to max 2000px; names retained in data/photos.json. Historical photographs are included as catalogued, not independently authenticated. Uncertain matches are excluded.
Rounded display hulls are original point hulls projected to UTM 36N and buffered 5–30 m, including degenerate groups. Research GeoJSON and metrics are unchanged. Toggle Research hulls to inspect original boundaries.
Click a point, outline, or table row for location modal and gallery. Click a photo to enlarge; arrow keys navigate.
Location mapping workbook is supplied separately. Review all preliminary assignments before public release, including image rights. No synchronization or server is required.
Data come from data/Datepalms_maristema_28.12.26.xlsx. To rebuild everything in data/ after a change to the workbook or to data/photos.json, run `python build_data.py`.
