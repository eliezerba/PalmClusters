import csv,json
from collections import defaultdict
from pathlib import Path
from shapely.geometry import MultiPoint,mapping
from pyproj import Geod
root=Path(__file__).parent
rows=list(csv.reader(open(root/'data/source.csv',encoding='utf-8-sig')))[1:]
groups=defaultdict(list); features=[]
for i,(source_id,location,x,y) in enumerate(rows,1):
    x,y=float(x),float(y); assert -180<=x<=180 and -90<=y<=90
    f={'type':'Feature','geometry':{'type':'Point','coordinates':[x,y]},'properties':{'record_id':f'palm-{i:04d}','source_id':source_id,'location':location,'type':'palm trees cluster'}}
    features.append(f);groups[location].append(f)
regions=[];geod=Geod(ellps='WGS84')
for name,pts in sorted(groups.items()):
    xy=[p['geometry']['coordinates'] for p in pts];h=MultiPoint(xy).convex_hull
    area=abs(geod.geometry_area_perimeter(h)[0])/10000 if h.geom_type=='Polygon' else None
    regions.append({'type':'Feature','geometry':mapping(h) if area else None,'properties':{'location':name,'region_id':name,'count':len(pts),'area_ha':area,'density_per_ha':len(pts)/area if area else None,'photos':[],'bounds':[min(p[0] for p in xy),min(p[1] for p in xy),max(p[0] for p in xy),max(p[1] for p in xy)],'method':'convex hull' if area else 'insufficient points'}})
for name,fs in [('points',features),('regions',regions)]:
    (root/f'data/{name}.geojson').write_text(json.dumps({'type':'FeatureCollection','features':fs},ensure_ascii=False))
(root/'data/data.js').write_text('window.PALMS='+json.dumps({'points':features,'regions':regions},ensure_ascii=False)+';')
assert sum(r['properties']['count'] for r in regions)==len(features)
print(len(features),len(regions),sum(r['geometry'] is not None for r in regions))
