"""Publish validated offline bus data lazily by map square."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import shapely


def validate(data, timetable):
    if data.get('schema_version') != 1 or data.get('status') != 'scheduled_estimated_not_live':
        raise ValueError('jizdni_rady: neplatné schéma nebo označení provozu')
    payload = {k: v for k, v in data.items() if k != 'snapshot_id'}
    sha = hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    if data.get('snapshot_id') != sha or data['timetable_snapshot_id'] != timetable['snapshot_id']:
        raise ValueError('jizdni_rady: data neodpovídají snapshotu')
    if data['timezone'] != timetable['timezone']:
        raise ValueError('jizdni_rady: časové pásmo neodpovídá jízdnímu řádu')
    usable = {d['id']: d for d in timetable['departures']}
    days = {'weekday': [0, 1, 2, 3, 4], 'saturday': [5], 'sunday': [6]}
    shapes = {s['id']: s for s in data['shapes']}
    if len(shapes) != len(data['shapes']):
        raise ValueError('jizdni_rady: duplicitní trasa')
    for shape in shapes.values():
        if len(shape['points']) < 2 or any(len(p) != 2 or not all(isinstance(x, (int, float)) and math.isfinite(x) for x in p) for p in shape['points']):
            raise ValueError('jizdni_rady: neplatné souřadnice trasy')
        if shapely.LineString(shape['points']).length <= 0:
            raise ValueError('jizdni_rady: nulová délka trasy')
    seen = set()
    for trip in data['trips']:
        if trip['id'] not in usable or trip['id'] in seen or trip['shape_id'] not in shapes:
            raise ValueError('jizdni_rady: neznámý, pozdržený nebo duplicitní spoj')
        seen.add(trip['id'])
        if not trip['days'] or any(type(d) is not int or not 0 <= d <= 6 for d in trip['days']):
            raise ValueError('jizdni_rady: neplatné provozní dny')
        source = usable[trip['id']]
        if (trip['departure'] != source['service_day_seconds'] or trip['days'] != days[source['service_id']]
                or any(trip[k] != source[k] for k in ('route_id', 'origin_id', 'destination_id'))
                or trip.get('estimated') is not True):
            raise ValueError('jizdni_rady: spoj neodpovídá původnímu odjezdu')
        if not all(type(trip[k]) in (int, float) and math.isfinite(trip[k]) for k in ('start', 'entry', 'exit', 'end')):
            raise ValueError('jizdni_rady: neplatný čas')
        if not trip['start'] <= trip['entry'] < trip['exit'] <= trip['end'] or trip['end'] - trip['start'] >= 86400:
            raise ValueError('jizdni_rady: neplatný časový interval')
    for excluded in data['excluded']:
        if (excluded['id'] not in usable or excluded['id'] in seen
                or excluded['route_id'] != usable[excluded['id']]['route_id'] or not excluded['reason']):
            raise ValueError('jizdni_rady: neplatná evidence vyřazeného spoje')
        seen.add(excluded['id'])
    if seen != set(usable):
        raise ValueError('jizdni_rady: chybí evidence některých odjezdů')
    return shapes


def build_overlay(ctx):
    config = json.loads(ctx['data_file'].read_text(encoding='utf-8'))
    root = Path(ctx['assets_dir']).resolve().parent
    path = (root / config['file']).resolve()
    if not path.is_relative_to(root):
        raise ValueError('jizdni_rady: zdroj musí být v repozitáři')
    data = json.loads(path.read_text(encoding='utf-8'))
    timetable_path = (root / config['timetable']).resolve()
    if not timetable_path.is_relative_to(root):
        raise ValueError('jizdni_rady: jízdní řád musí být v repozitáři')
    timetable = json.loads(timetable_path.read_text(encoding='utf-8'))
    shapes = validate(data, timetable)
    import geo
    if data['map'] != {'center': [geo.LON0, geo.LAT0], 'half': geo.HALF, 'chunks': sorted(map(list, geo.CHUNKS))}:
        raise ValueError('jizdni_rady: snapshot byl připraven pro jinou mapu; znovu jej přepočítej')
    dest = Path(ctx['site_dir']) / 'doplnky/jizdni_rady'
    dest.mkdir(parents=True, exist_ok=True)
    chunks = {}
    for i, j in geo.CHUNKS:
        x, y = geo.chunk_center((i, j))
        box = shapely.box(x - geo.HALF, y - geo.HALF, x + geo.HALF, y + geo.HALF)
        local = [s for s in shapes.values() if shapely.LineString(s['points']).intersects(box)]
        if not local:
            continue
        ids = {s['id'] for s in local}
        fields = ('id', 'name', 'shape_id', 'days', 'departure', 'start', 'entry', 'exit', 'end')
        payload = {'shapes': local, 'trips': [{k: t[k] for k in fields} for t in data['trips'] if t['shape_id'] in ids]}
        text = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
        sha = hashlib.sha256(text.encode()).hexdigest()[:16]
        name = f'{i}_{j}_{sha}.json'
        (dest / name).write_text(text, encoding='utf-8')
        chunks[f'{i}_{j}'] = name
    for old in dest.glob('*.json'):
        if old.name not in chunks.values():
            old.unlink()
    return {'chunks': chunks, 'half': geo.HALF, 'timezone': data['timezone'],
            'status': data['status'], 'effective_date': data['effective_date'],
            'estimate': data['estimate'], 'source': timetable['sources'][0]['url'],
            'snapshot_id': data['snapshot_id']}
