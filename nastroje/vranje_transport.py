"""Offline preparation of Vranje's normalized timetable for jizdni_rady.

Network access is explicit (--download), rate limited and cached. The routing
service supplies road geometry, not verified bus routes or arrival times.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
import unicodedata
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import shapely

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
UA = 'izomapa-vranje-transport/1.0 (https://github.com/iricigor/izomapa-srbija)'
STATION = 'station-vranje-main'
DAY = {'weekday': [0, 1, 2, 3, 4], 'saturday': [5], 'sunday': [6]}


def digest(data):
    return hashlib.sha256(json.dumps(data, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    tmp.replace(path)


class Sources:
    def __init__(self, cache, download):
        self.cache, self.download, self.last = cache, download, 0.0

    def get(self, url):
        path = self.cache / (hashlib.sha256(url.encode()).hexdigest() + '.json')
        if path.is_file():
            return json.loads(path.read_text(encoding='utf-8'))
        if not self.download:
            raise ValueError(f'Chybí uložený zdroj; spusť --download: {url}')
        time.sleep(max(0, 1.1 - (time.monotonic() - self.last)))
        self.last = time.monotonic()
        with urlopen(Request(url, headers={'User-Agent': UA}), timeout=90) as response:
            data = json.load(response)
        save(path, data)
        return data


def norm(name):
    return ''.join(c for c in unicodedata.normalize('NFKD', name.casefold()) if not unicodedata.combining(c))


LATIN_TO_CYR = [('lj', 'љ'), ('nj', 'њ'), ('dž', 'џ'), *zip('abvgdđežzijklmnoprstćufhcčš', 'абвгдђежзијклмнопрстћуфхцчш')]
VRANJE = (42.5573, 21.9022)


def cyrillic(text):
    out = text.lower()
    for a, b in LATIN_TO_CYR:
        out = out.replace(a, b)
    return out


def km(lat, lon):
    return math.hypot((lat - VRANJE[0]) * 111.32, (lon - VRANJE[1]) * 111.32 * math.cos(math.radians(VRANJE[0])))


def locate(place, sources):
    country = ', Kosovo' if place['name'] == 'Kosovska Kamenica' else ', Serbia'
    wanted = {norm(place['name']), norm(cyrillic(place['name']))}
    far = place['name'] in {'Beograd', 'Novi Sad', 'Niš', 'Kragujevac', 'Bor'}
    matches = []
    # OSM names in Serbia are Cyrillic; Latin search misses some villages.
    for query in (place['name'], cyrillic(place['name'])):
        url = 'https://nominatim.openstreetmap.org/search?' + urlencode({
            'q': query + country, 'format': 'jsonv2', 'namedetails': 1, 'limit': 10,
        })
        for item in sources.get(url):
            names = [item.get('name', ''), *item.get('namedetails', {}).values()]
            if not wanted & {norm(n) for n in names} or item.get('category') not in {'place', 'boundary'}:
                continue
            lat, lon = float(item['lat']), float(item['lon'])
            if not (42 < lat < 46.5 and 19 < lon < 23.5) or (not far and km(lat, lon) > 40):
                continue
            if all(p['osm_id'] != item['osm_id'] for p in matches):
                matches.append(item)
        if matches:
            break
    if not matches:
        return None
    # Prefer exact main names (village over "Gradska opština …"), then nodes, then nearest to Vranje.
    exact = [p for p in matches if norm(p.get('name', '')) in wanted]
    matches = exact or matches
    matches.sort(key=lambda p: (p['osm_type'] != 'node', km(float(p['lat']), float(p['lon']))))
    best = matches[0]
    bl, bo = float(best['lat']), float(best['lon'])
    # Same-named villages elsewhere are accepted only if clearly farther than the nearest one.
    for other in matches[1:]:
        ol, oo = float(other['lat']), float(other['lon'])
        apart = math.hypot((ol - bl) * 111.32, (oo - bo) * 82)
        if apart > 3 and km(ol, oo) < 1.5 * km(bl, bo):
            return None
    p = best
    return {'lat': float(p['lat']), 'lon': float(p['lon']), 'kind': 'settlement_reference',
            'source': f'https://www.openstreetmap.org/{p["osm_type"]}/{p["osm_id"]}',
            'note': 'Settlement reference nearest Vranje, not a verified boarding stop'}


def main_station(sources):
    url = 'https://www.openstreetmap.org/api/0.6/way/1377771726/full.json'
    data = sources.get(url)
    way = next(p for p in data['elements'] if p['type'] == 'way' and p['id'] == 1377771726)
    if way.get('tags', {}).get('amenity') != 'bus_station':
        raise ValueError('OSM objekt hlavní stanice již není autobusovou stanicí')
    nodes = {p['id']: p for p in data['elements'] if p['type'] == 'node'}
    polygon = shapely.Polygon([(nodes[n]['lon'], nodes[n]['lat']) for n in way['nodes']])
    p = polygon.representative_point()
    return {'lat': p.y, 'lon': p.x, 'kind': 'bus_station',
            'source': 'https://www.openstreetmap.org/way/1377771726',
            'note': 'OSM bus-station area; road attachment is checked against its area',
            'area': list(map(list, polygon.exterior.coords))}


def route_points(record, route):
    ids = list(route['ordered_named_places'])
    if record['direction'] == 'reverse':
        ids.reverse()
    ids[0], ids[-1] = record['origin_id'], record['destination_id']
    # Generic Vranje endpoint is replaced with the confirmed category station.
    return ids


def clip_path(coords, area, to_xy):
    line = shapely.LineString([to_xy(lat, lon) for lon, lat in coords])
    cut = line.intersection(area)
    if cut.is_empty:
        return None
    if cut.geom_type != 'LineString':
        segments = [g for g in getattr(cut, 'geoms', []) if g.geom_type == 'LineString']
        segments.sort(key=lambda g: min(line.project(shapely.Point(p)) for p in (g.coords[0], g.coords[-1])))
        if area.covers(shapely.Point(line.coords[0])):
            cut = segments[0]
        elif area.covers(shapely.Point(line.coords[-1])):
            cut = segments[-1]
        else:
            raise ValueError('Více průjezdů mapou bez koncové zastávky vyžaduje ruční kontrolu')
    points = list(cut.coords)
    start, end = line.project(shapely.Point(points[0])), line.project(shapely.Point(points[-1]))
    if end < start:
        points.reverse()
        start, end = end, start
    points = list(shapely.LineString(points).simplify(0.2).coords)
    return points, start, end, line.length


def compile_transport(timetable, places, get_route, area, to_xy, road_kmh=50, map_kmh=30, buildings=None, roads=None):
    if not 5 <= road_kmh <= 90 or not 5 <= map_kmh <= 60:
        raise ValueError('Odhad rychlosti mimo rozsah 5–90 / 5–60 km/h')
    routes = {r['id']: r for r in timetable['routes']}
    shapes, trips, excluded = {}, [], []
    cache = {}
    for record in timetable['departures']:
        route = routes[record['route_id']]
        reason = None
        ids = route_points(record, route)
        if record.get('geographic_condition'):
            reason = 'Geographic condition requires explicit operational verification'
        elif record.get('geographic_overrides'):
            reason = 'Geographic overrides require explicit route verification'
        elif any(i not in places for i in ids):
            reason = 'Unverified boarding point or waypoint: ' + ', '.join(i for i in ids if i not in places)
        if reason:
            excluded.append({'id': record['id'], 'route_id': route['id'], 'reason': reason})
            continue
        key = tuple(ids)
        if key not in cache:
            response = get_route([places[i] for i in ids])
            if response.get('code') != 'Ok' or not response.get('routes'):
                cache[key] = ('No verified road route from routing source', None)
            else:
                path = response['routes'][0]
                waypoints = response['waypoints']
                if len(waypoints) != len(ids) or any(float(p['distance']) > (80 if places[i]['kind'] == 'bus_station' else 1000)
                                                    for i, p in zip(ids, waypoints)):
                    cache[key] = ('Endpoint exceeds its road attachment limit (station 80 m, settlement reference 1 km)', None)
                else:
                    clipped = clip_path(path['geometry']['coordinates'], area, to_xy)
                    if clipped is None:
                        cache[key] = ('Route does not intersect the map', None)
                    else:
                        points, a, b, full_length = clipped
                        if full_length <= 0 or b - a < 1:
                            raise ValueError('Neplatná délka trasy')
                        unverified = [i for i in (ids[0], ids[-1]) if places[i]['kind'] != 'bus_station'
                                      and area.covers(shapely.Point(to_xy(places[i]['lat'], places[i]['lon'])))]
                        if unverified:
                            reason = 'In-map endpoint is a settlement reference, not a verified stop: ' + ', '.join(unverified)
                            cache[key] = (reason, None)
                            excluded.append({'id': record['id'], 'route_id': route['id'], 'reason': reason})
                            continue
                        visible = shapely.LineString(points)
                        crossing = visible.intersection(buildings) if buildings is not None else None
                        if crossing is not None and crossing.length > 1:
                            parts = sorted(getattr(crossing, 'geoms', [crossing]), key=lambda g: -g.length)
                            where = '; '.join(f'{p.centroid.x:.0f},{p.centroid.y:.0f} ({p.length:.0f} m)' for p in parts[:3])
                            reason = f'Route crosses a building footprint in map data: {crossing.length:.0f} m at map x,y {where}'
                            cache[key] = (reason, None)
                            excluded.append({'id': record['id'], 'route_id': route['id'], 'reason': reason})
                            continue
                        if roads is not None and visible.difference(roads).length > 10:
                            reason = 'Route leaves the mapped road corridor by more than 10 m'
                            cache[key] = (reason, None)
                            excluded.append({'id': record['id'], 'route_id': route['id'], 'reason': reason})
                            continue
                        station_idx = 0 if ids[0] == STATION else -1 if ids[-1] == STATION else None
                        if station_idx is not None:
                            point = waypoints[station_idx]['location']
                            station_area = shapely.Polygon(places[STATION]['area'])
                            if not station_area.buffer(0.0001).covers(shapely.Point(point)):
                                reason = 'Routing endpoint is outside the main bus-station area'
                                cache[key] = (reason, None)
                                excluded.append({'id': record['id'], 'route_id': route['id'], 'reason': reason})
                                continue
                        # Geometry and time are separate: estimates never become PDF arrivals.
                        map_length = sum(math.dist(p, q) for p, q in zip(points, points[1:]))
                        visible_seconds = map_length / (map_kmh / 3.6)
                        total_seconds = max(float(path['distance']) / (road_kmh / 3.6), visible_seconds * full_length / (b - a))
                        before = total_seconds * a / full_length
                        after = total_seconds * (full_length - b) / full_length
                        spatial = [[round(x, 2), round(y, 2)] for x, y in points]
                        sid = 'shape-' + digest(spatial)[:16]
                        shape = {'id': sid, 'points': spatial,
                                 'length': round(map_length, 2), 'full_distance': round(float(path['distance']), 1),
                                 'before_seconds': round(before, 2), 'visible_seconds': round(visible_seconds, 2),
                                 'after_seconds': round(after, 2), 'place_ids': ids,
                                 'routing_source': 'https://router.project-osrm.org/',
                                 'routing_digest': digest(response), 'estimated': True}
                        shape['attachments'] = [{'place_id': i, 'lon': p['location'][0], 'lat': p['location'][1],
                                                 'distance': p['distance']} for i, p in zip(ids, waypoints)]
                        shapes[sid] = shape
                        cache[key] = (None, shape)
        reason, shape = cache[key]
        if reason:
            excluded.append({'id': record['id'], 'route_id': route['id'], 'reason': reason})
            continue
        depart = record['service_day_seconds']
        entry = depart + shape['before_seconds']
        exit_time = entry + shape['visible_seconds']
        origin_in = area.covers(shapely.Point(to_xy(places[ids[0]]['lat'], places[ids[0]]['lon'])))
        destination_in = area.covers(shapely.Point(to_xy(places[ids[-1]]['lat'], places[ids[-1]]['lon'])))
        trips.append({'id': record['id'], 'route_id': route['id'], 'name': route['name'], 'shape_id': shape['id'],
                      'days': DAY[record['service_id']], 'departure': depart, 'entry': round(entry, 2),
                      'exit': round(exit_time, 2), 'start': round(entry - (900 if origin_in else 0), 2),
                      'end': round(exit_time + (900 if destination_in else 0), 2),
                      'origin_id': ids[0], 'destination_id': ids[-1], 'estimated': True,
                      'estimate': {k: shape[k] for k in ('full_distance', 'before_seconds', 'after_seconds', 'routing_digest', 'attachments')}})
    return {'schema_version': 1, 'timezone': timetable['timezone'], 'timetable_snapshot_id': timetable['snapshot_id'],
            'status': 'scheduled_estimated_not_live', 'effective_date': timetable['effective_date'],
            'estimate': {'road_kmh': road_kmh, 'map_kmh': map_kmh, 'dwell_seconds': 900,
                         'method': 'Full road distance / speed; visible segment at map speed. No verified arrivals.'},
            'places': places, 'shapes': [{k: s[k] for k in ('id', 'points', 'length')} for s in shapes.values()],
            'trips': trips, 'excluded': excluded}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', action='store_true')
    parser.add_argument('--output', type=Path, default=ROOT / 'timetables/vranje/transport.json')
    parser.add_argument('--locations', type=Path, default=ROOT / 'timetables/vranje/locations.json',
                        help='Doložená místa {place_id: {lat, lon, kind, source, note}}')
    args = parser.parse_args()
    import geo
    timetable = json.loads((ROOT / 'timetables/vranje/timetable.json').read_text(encoding='utf-8'))
    source = Sources(ROOT / 'build/vranje-transport/cache', args.download)
    places = {STATION: main_station(source)}
    if args.locations.is_file():
        supplied = json.loads(args.locations.read_text(encoding='utf-8'))
        known = {p['id'] for p in timetable['places']}
        for key, value in supplied.items():
            if key not in known or not value.get('source') or not value.get('note') or value.get('kind') not in {'bus_station', 'settlement_reference'}:
                raise ValueError(f'Neplatné doložené místo: {key}')
            if not all(isinstance(value.get(k), (int, float)) and math.isfinite(value[k]) for k in ('lat', 'lon')):
                raise ValueError(f'Neplatné souřadnice: {key}')
        places.update(supplied)
    # City-route terminals are inside the map and need verified stops, not geocoded references.
    needed = {i for r in timetable['routes'] if r['category'] != 'city' for i in r['ordered_named_places']}
    needed |= {d[k] for d in timetable['departures'] if d['origin_id'] == STATION or d['destination_id'] == STATION
               for k in ('origin_id', 'destination_id')}
    for p in timetable['places']:
        if p['id'] in needed and p['id'] not in places and p['name'] != 'Vranje':
            result = locate(p, source)
            if result:
                places[p['id']] = result
            else:
                print('Neověřené místo:', p['name'], flush=True)
    def get_route(stops):
        coords = ';'.join(f'{p["lon"]:.7f},{p["lat"]:.7f}' for p in stops)
        url = f'https://router.project-osrm.org/route/v1/driving/{coords}?overview=full&geometries=geojson&steps=false'
        print('Trasa:', coords, flush=True)
        return source.get(url)
    area = shapely.union_all([shapely.box(x - geo.HALF, y - geo.HALF, x + geo.HALF, y + geo.HALF)
                             for x, y in map(geo.chunk_center, geo.CHUNKS)])
    import numpy as np
    import pyarrow.parquet as pq
    from road_route import COST
    def local_geometries(file, keep=lambda r: True):
        rows = pq.read_table(ROOT / 'data_all' / file, columns=['geometry', 'subtype', 'class']).to_pylist()
        geometries = shapely.from_wkb([r['geometry'] for r in rows if keep(r)])
        return shapely.transform(geometries, lambda c: np.column_stack(geo.to_local(c[:, 0], c[:, 1])))
    # Roofs/canopies (fuel stations, tolls) are passable; vehicles drive under them.
    buildings = shapely.union_all(shapely.buffer(shapely.make_valid(
        local_geometries('building.parquet', lambda r: r['class'] != 'roof')), -1))
    roads = shapely.union_all(shapely.buffer(local_geometries(
        'segment.parquet', lambda r: r['subtype'] == 'road' and r['class'] in COST), 12))
    result = compile_transport(timetable, places, get_route, area,
                               lambda lat, lon: tuple(float(v) for v in geo.to_local(lon, lat)),
                               buildings=buildings, roads=roads)
    if not result['trips']:
        raise ValueError('Žádný použitelný spoj; poslední dobrý soubor zůstává beze změny')
    if {r['id'] for r in result['trips']} | {r['id'] for r in result['excluded']} != {r['id'] for r in timetable['departures']}:
        raise ValueError('Některé odjezdy nemají výsledek; poslední dobrý soubor zůstává beze změny')
    result['map'] = {'center': [geo.LON0, geo.LAT0], 'half': geo.HALF, 'chunks': sorted(map(list, geo.CHUNKS))}
    result['snapshot_id'] = digest(result)
    save(args.output, result)
    print(f'{len(result["trips"])} spojů, {len(result["shapes"])} tras; {len(result["excluded"])} vyřazeno')


if __name__ == '__main__':
    main()
