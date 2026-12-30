"""Rebuild the site's data files from the newest data/versions/PalmClusters_vN.xlsx and data/photos.json.
Usage: pip install numpy openpyxl shapely pyproj ; python build_data.py"""
import csv, json, math
from collections import defaultdict
from pathlib import Path
import numpy as np
from pyproj import Geod, Transformer
from shapely import transform
from shapely.geometry import MultiPoint, mapping
from import_version import A_COLS, P_COLS, latest, read

root = Path(__file__).parent
data = read(latest())
dump = lambda o: json.dumps(o, ensure_ascii=False)
collection = lambda fs: {'type': 'FeatureCollection', 'features': fs}
def write(path, text): (root / path).write_text(text, encoding='utf-8', newline='\n')
extras = lambda row, core: {k: v for k, v in row.items() if k and k not in core and v is not None}  # any column added later shows up in the app

features, groups = [], defaultdict(list)
for p in data['points'].values():
    x, y = float(p['Longitude']), float(p['Latitude'])
    assert -180 <= x <= 180 and -90 <= y <= 90 and p['Area'], p
    features.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [x, y]}, 'properties': {
        'id': p['ID'], 'location': p['Area'], 'crowns': p['Crowns'], 'notes': p['Notes'] or '', **extras(p, P_COLS)}})
    groups[p['Area']].append([x, y])
with open(root / 'data/source.csv', 'w', encoding='utf-8-sig', newline='') as fh:
    csv.writer(fh, lineterminator='\n').writerows([P_COLS, *([p[c] for c in P_COLS] for p in data['points'].values())])

photos = defaultdict(list)
for p in json.loads((root / 'data/photos.json').read_text(encoding='utf-8')):
    assert p['location'] in data['areas'], p
    assert (root / p['path']).exists(), p
    photos[p['location']].append({k: p[k] for k in ('group', 'name', 'path')})

# Research hull per area, plus a rounded display envelope buffered by 0.4% of the extent (5-30 m)
geod = Geod(ellps='WGS84')
utm = Transformer.from_crs(4326, 32636, always_xy=True)
to_utm = lambda c: np.column_stack(utm.transform(c[:, 0], c[:, 1]))
to_wgs = lambda c: np.column_stack(utm.transform(c[:, 0], c[:, 1], direction='INVERSE'))
areas, regions, display = [], [], []
for name, a in sorted(data['areas'].items()):
    xy, loose = groups[name], a['Crowns without coordinates'] or 0
    props = {'location': name, 'count': len(xy), 'crowns': loose + sum(p['Crowns'] for p in data['points'].values() if p['Area'] == name),
             'crowns_no_coordinates': loose, 'photos': len(photos[name]), 'notes': a['Notes'] or '', 'links': (a['Map links'] or '').split(), **extras(a, A_COLS)}
    areas.append(props)
    if not xy: continue
    hull = MultiPoint(xy).convex_hull
    xs, ys = zip(*xy)
    props['area_ha'] = abs(geod.geometry_area_perimeter(hull)[0]) / 10000 if hull.geom_type == 'Polygon' else None
    props['bounds'] = [min(xs), min(ys), max(xs), max(ys)]
    regions.append({'type': 'Feature', 'geometry': mapping(hull) if props['area_ha'] else None, 'properties': props})
    flat = transform(hull, to_utm)
    x0, y0, x1, y1 = flat.bounds
    envelope = transform(flat.buffer(min(30, max(5, .004 * math.hypot(x1 - x0, y1 - y0))), quad_segs=12), to_wgs)
    display.append({'type': 'Feature', 'properties': {'location': name, 'count': len(xy)}, 'geometry': mapping(envelope)})

versions = [{**v, 'Date': str(v['Date'])[:10], 'file': f"data/versions/PalmClusters_v{v['Version']}.xlsx"} for v in data['versions']]
write('data/points.geojson', dump(collection(features)))
write('data/regions.geojson', dump(collection(regions)))
write('data/display.geojson', dump(collection(display)))
write('data/data.js', 'window.PALMS=' + dump({'points': features, 'regions': regions, 'areas': areas, 'versions': versions, 'changes': data['changes']}) + ';')
write('data/display.js', 'window.PALM_DISPLAY=' + dump(display) + ';')
write('data/photos.js', 'window.PALM_PHOTOS=' + dump({k: v for k, v in photos.items() if v}) + ';')
print(latest().name, '|', len(features), 'points,', sum(a['crowns'] for a in areas), 'crowns,', len(areas), 'areas,', sum(map(len, photos.values())), 'photos,',
      sum(bool(f['properties']['notes']) for f in features), 'points with notes')
