"""Rebuild every file in data/ from Roy Galili's workbook (sheets: Sheet1, Additional sites).
Usage: pip install openpyxl shapely pyproj ; python build_data.py"""
import csv, json, math
from collections import defaultdict
from pathlib import Path
import numpy as np
import openpyxl
from pyproj import Geod, Transformer
from shapely import transform
from shapely.geometry import MultiPoint, mapping

root = Path(__file__).parent
SOURCE = root / 'data/Datepalms_maristema_28.12.26.xlsx'
# Workbook spelling -> name shown in the app (all other names are shown exactly as in the workbook)
NAMES = {'ein hkikar': 'Ein Hkikar', 'ein hasheket': 'Ein Hasheket', "melehat sdom'": 'Melehat Sdom',
         'ein tamar (ein arus)': 'Ein Tamar (Ein Arus)', 'ein plutit': 'Ein Plutit', 'nahal ramon': 'Nahal Ramon'}
name = lambda s: NAMES.get(s.strip(), s.strip())
dump = lambda o: json.dumps(o, ensure_ascii=False)
collection = lambda fs: {'type': 'FeatureCollection', 'features': fs}
def write(path, text): (root / path).write_text(text, encoding='utf-8', newline='\n')

wb = openpyxl.load_workbook(SOURCE, read_only=True)
rows = [r[:4] for r in list(wb['Sheet1'].iter_rows(values_only=True))[1:] if r[1]]
with open(root / 'data/source.csv', 'w', encoding='utf-8-sig', newline='') as fh:
    csv.writer(fh, lineterminator='\n').writerows([('ID', 'location', 'POINT_X', 'POINT_Y'), *rows])

features, groups = [], defaultdict(list)
for i, (source_id, location, x, y) in enumerate(rows, 1):
    x, y, location = float(x), float(y), name(location)
    assert -180 <= x <= 180 and -90 <= y <= 90
    features.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [x, y]}, 'properties': {
        'record_id': f'palm-{i:04d}', 'source_id': str(source_id), 'location': location, 'type': 'palm trees cluster'}})
    groups[location].append([x, y])

# Research hull per location, plus a rounded display envelope buffered by 0.4% of the extent (5-30 m)
geod = Geod(ellps='WGS84')
utm = Transformer.from_crs(4326, 32636, always_xy=True)
to_utm = lambda c: np.column_stack(utm.transform(c[:, 0], c[:, 1]))
to_wgs = lambda c: np.column_stack(utm.transform(c[:, 0], c[:, 1], direction='INVERSE'))
regions, display = [], []
for location, xy in sorted(groups.items()):
    hull = MultiPoint(xy).convex_hull
    area = abs(geod.geometry_area_perimeter(hull)[0]) / 10000 if hull.geom_type == 'Polygon' else None
    xs, ys = zip(*xy)
    props = {'location': location, 'region_id': location, 'count': len(xy), 'area_ha': area,
             'density_per_ha': len(xy) / area if area else None, 'photos': [],
             'bounds': [min(xs), min(ys), max(xs), max(ys)], 'method': 'convex hull' if area else 'insufficient points'}
    regions.append({'type': 'Feature', 'geometry': mapping(hull) if area else None, 'properties': props})
    flat = transform(hull, to_utm)
    x0, y0, x1, y1 = flat.bounds
    envelope = transform(flat.buffer(min(30, max(5, .004 * math.hypot(x1 - x0, y1 - y0))), quad_segs=12), to_wgs)
    display.append({'type': 'Feature', 'properties': props, 'geometry': mapping(envelope)})

# Sites without verified coordinates: listed in the app, never placed on the map or added to the totals
unlocated = {}
for location, crowns, status, notes, link in (r[:5] for r in list(wb['Additional sites'].iter_rows(values_only=True))[1:]):
    if not location: continue
    site = unlocated.setdefault(name(location), {'location': name(location), 'crowns': 0, 'status': status, 'parts': []})
    site['crowns'] += crowns
    site['parts'].append({'crowns': crowns, 'notes': notes, 'link': link})

photos = defaultdict(list)
for p in json.loads((root / 'data/photos.json').read_text(encoding='utf-8')):
    assert p['location'] in groups or p['location'] in unlocated, p
    assert (root / p['path']).exists(), p
    photos[p['location']].append({k: p[k] for k in ('group', 'name', 'path')})

write('data/points.geojson', dump(collection(features)))
write('data/regions.geojson', dump(collection(regions)))
write('data/display.geojson', dump(collection(display)))
write('data/data.js', 'window.PALMS=' + dump({'points': features, 'regions': regions, 'unlocated': list(unlocated.values())}) + ';')
write('data/display.js', 'window.PALM_DISPLAY=' + dump(display) + ';')
write('data/photos.js', 'window.PALM_PHOTOS=' + dump(photos) + ';')
assert sum(r['properties']['count'] for r in regions) == len(features)
print(len(features), 'points,', len(regions), 'locations,', sum(r['geometry'] is not None for r in regions), 'polygons,',
      len(unlocated), 'unlocated,', sum(map(len, photos.values())), 'photos')
