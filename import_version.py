"""Take in a new workbook as the next data version.

    python import_version.py NEW_FILE.xlsx 2027-01-15
    python build_data.py

NEW_FILE may be the last data/versions/PalmClusters_vN.xlsx after editing (sheets Points, Areas),
or Roy Galili's own workbook (sheets "Clean Data", "Additional sites").
Notes and extra columns are carried over from the previous version by point ID / area name,
and everything that changed is added to the "Changes" sheet."""
import math, re, sys
from collections import defaultdict
from pathlib import Path
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

VERSIONS = Path(__file__).parent / 'data/versions'
P_COLS = ['ID', 'Area', 'Latitude', 'Longitude', 'Crowns', 'Notes']
A_COLS = ['Area', 'Points', 'Crowns total', 'Crowns without coordinates', 'Map links', 'Notes']
V_COLS = ['Version', 'Date', 'Source file']
C_COLS = ['Version', 'Change', 'Area', 'Point IDs', 'Detail']
NAMES = {'nahal ramon': 'Nahal Ramon', 'ein plutit': 'Ein Plutit'}  # spelling in "Additional sites" -> area name
key = lambda s: str(s).lower().replace(' ', '')
def table(ws):
    rows = [r for r in ws.iter_rows(values_only=True) if any(c is not None for c in r)]
    return [dict(zip(rows[0], r)) for r in rows[1:]]
metres = lambda a, b: math.hypot((a['Longitude'] - b['Longitude']) * 95700, (a['Latitude'] - b['Latitude']) * 110900)

count = lambda l: 'נקודה אחת' if len(l) == 1 else f'{len(l)} נקודות'

def ranges(ids):
    out = []
    for i in sorted(ids):
        if out and i == out[-1][1] + 1: out[-1][1] = i
        else: out.append([i, i])
    return ', '.join(str(a) if a == b else f'{a}-{b}' for a, b in out)

def latest():
    files = sorted(VERSIONS.glob('PalmClusters_v*.xlsx'), key=lambda p: int(p.stem.split('_v')[1]))
    return files[-1] if files else None

def read(path):
    """-> {'points': {id: row}, 'areas': {name: row}, 'versions': [...], 'changes': [...], 'own': is it our own format}"""
    wb = openpyxl.load_workbook(path, data_only=True)
    if 'Points' in wb.sheetnames:
        points = table(wb['Points'])
        areas = {r['Area']: r for r in table(wb['Areas'])}
        log = {s.lower(): table(wb[s]) if s in wb.sheetnames else [] for s in ('Versions', 'Changes')}
    elif 'Clean Data' in wb.sheetnames:
        raw = [r for r in wb['Clean Data'].iter_rows(values_only=True)][1:]
        extra = {r[14]: r[15] for r in raw if r[14] is not None}      # "Extra individuals at point", by source row
        points = [dict(zip(P_COLS, (r[0], r[6], r[4], r[5], 1 + (extra.get(r[1]) or 0), None))) for r in raw if r[6]]
        areas, log = {}, {'versions': [], 'changes': []}
        for location, crowns, _, _, link in (r[:5] for r in list(wb['Additional sites'].iter_rows(values_only=True))[1:]):
            if not location: continue
            name = NAMES.get(location.strip().lower(), location.strip())
            a = areas.setdefault(name, {'Area': name, 'Crowns without coordinates': 0, 'Map links': '', 'Notes': None})
            a['Crowns without coordinates'] += crowns
            a['Map links'] = ' '.join(filter(None, [a['Map links'], link]))
        totals = {r[8]: r[9] for r in raw if r[8] and r[8] != 'Total' and not str(r[8]).startswith('Rows')}
        ours = defaultdict(int)
        for p in points: ours[p['Area']] += p['Crowns']
        for n, a in areas.items(): ours[n] += a['Crowns without coordinates']
        for n in set(totals) | set(ours):
            if totals.get(n) != ours.get(n): print(f'WARNING: {n}: {ours.get(n)} crowns by our count, {totals.get(n)} in the workbook summary')
    else:
        sys.exit(f'{path}: expected a sheet called "Points" or "Clean Data", found {wb.sheetnames}')
    bad = [p for p in points if not all(isinstance(p[c], (int, float)) for c in ('ID', 'Latitude', 'Longitude'))]
    if bad: sys.exit(f'Rows without an ID or a numeric coordinate: {bad[:5]}')
    ids = [p['ID'] for p in points]
    if len(set(ids)) != len(ids): sys.exit(f'Repeated IDs: {sorted({i for i in ids if ids.count(i) > 1})}')
    for p in points: areas.setdefault(p['Area'], {'Area': p['Area'], 'Crowns without coordinates': 0, 'Map links': '', 'Notes': None})
    return {'points': {p['ID']: p for p in points}, 'areas': areas, **log, 'own': 'Points' in wb.sheetnames}

def compare(old, new, v):
    out, moved_area = [], defaultdict(list)
    o, n = old['points'], new['points']
    def grouped(ids, src, change):
        g = defaultdict(list)
        for i in ids: g[src[i]['Area']].append(i)
        for a, l in sorted(g.items()): out.append((v, change, a, l, count(l)))
    grouped(sorted(n.keys() - o.keys()), n, 'נקודות נוספו')
    grouped(sorted(o.keys() - n.keys()), o, 'נקודות הוסרו')
    for i in sorted(o.keys() & n.keys()):
        a, b = o[i], n[i]
        if key(a['Area']) != key(b['Area']): moved_area[a['Area'], b['Area']].append(i)
        d = metres(a, b)
        if d > .5: out.append((v, 'מיקום השתנה', b['Area'], [i], f'{d:,.0f} מ׳'))
        if a['Crowns'] != b['Crowns']: out.append((v, 'מספר כותרות השתנה', b['Area'], [i], f"{a['Crowns']} ← {b['Crowns']}".replace('←', '→')))
    for (a, b), l in moved_area.items(): out.append((v, 'שיוך לאזור השתנה', b, l, f'{count(l)}, קודם: {a}'))
    for name in {**old['areas'], **new['areas']}:
        a, b = ((x['areas'].get(name) or {}).get('Crowns without coordinates') or 0 for x in (old, new))
        if a != b: out.append((v, 'כותרות בלי נ״צ', name, [], f'{a} → {b}'))
    return [dict(zip(C_COLS, c[:3] + (ranges(c[3]), c[4]))) for c in out]

def carry_over(old, new, v):
    for kind, core in (('points', P_COLS), ('areas', A_COLS)):
        for k, row in new[kind].items():
            before = old[kind].get(k)
            if not before: continue
            for c in before:
                if c not in core and c not in row: row[c] = before[c]
            if not new['own']:
                row['Notes'] = before['Notes']
                if kind == 'points' and before['Notes'] and (key(before['Area']) != key(row['Area']) or metres(before, row) > .5):
                    row['Notes'] = f"[השתנתה בגרסה {v}, לבדוק אם ההערה עדיין נכונה] {before['Notes']}"

def check(data):
    """Note points that sit almost on top of a point of another area."""
    pts = list(data['points'].values())
    for p in pts:
        if p['Notes'] and not re.match(r'נמצאת \d+ מ׳ מנקודה \d+ של ', p['Notes']): continue  # written by a person
        p['Notes'] = None
        near = min(((metres(p, q), q) for q in pts if q['Area'] != p['Area'] and abs(q['Latitude'] - p['Latitude']) < .001), key=lambda x: x[0], default=(99, None))
        if near[0] < 25: p['Notes'] = f"נמצאת {near[0]:.0f} מ׳ מנקודה {near[1]['ID']} של {near[1]['Area']}"

def write(data, v):
    wb = openpyxl.Workbook(); wb.remove(wb.active)
    def sheet(title, core, rows, widths):
        ws = wb.create_sheet(title)
        cols = core + sorted({c for r in rows for c in r if c and c not in core})
        ws.append(cols)
        for r in rows: ws.append([r.get(c) for c in cols])
        for c in ws[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='1E40AF')
        for i, w in enumerate(widths): ws.column_dimensions[chr(65 + i)].width = w
        ws.freeze_panes = 'A2'; ws.auto_filter.ref = ws.dimensions
        return ws
    ws = sheet('Points', P_COLS, sorted(data['points'].values(), key=lambda p: p['ID']), (8, 24, 13, 13, 9, 90))
    for name, a in data['areas'].items():
        mine = [p['Crowns'] for p in data['points'].values() if p['Area'] == name]
        a['Points'], a['Crowns total'] = len(mine), sum(mine) + (a['Crowns without coordinates'] or 0)
    sheet('Areas', A_COLS, sorted(data['areas'].values(), key=lambda a: a['Area']), (24, 9, 13, 26, 40, 90))
    sheet('Versions', V_COLS, data['versions'], (9, 13, 45))
    sheet('Changes', C_COLS, data['changes'], (9, 24, 24, 60, 45))
    for ws in wb:
        for row in ws.iter_rows(min_row=2):
            for c in row:
                if isinstance(c.value, str) and any('\u0590' < ch < '\u05ff' for ch in c.value): c.alignment = Alignment(readingOrder=2, horizontal='right')
    VERSIONS.mkdir(parents=True, exist_ok=True)
    path = VERSIONS / f'PalmClusters_v{v}.xlsx'; wb.save(path); return path

def add_version(new, date, source, notes=None):
    last = latest(); old = read(last) if last else None
    v = int(last.stem.split('_v')[1]) + 1 if last else 1
    changes = []
    if old: carry_over(old, new, v); changes = compare(old, new, v)
    for kind, d in (notes or {}).items():
        for k, t in d.items(): new[kind][k]['Notes'] = t
    check(new)
    new['versions'] = (old['versions'] if old else []) + [dict(zip(V_COLS, (v, date, source)))]
    new['changes'] = (old['changes'] if old else []) + changes
    path = write(new, v)
    print(path.name, len(new['points']), 'points,', len(new['areas']), 'areas,', len(changes), 'changes')
    for c in changes[:40]: print('  ', c['Change'], '|', c['Area'], '|', c['Detail'], '|', c['Point IDs'][:60])

if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    add_version(read(sys.argv[1]), sys.argv[2], Path(sys.argv[1]).name)
