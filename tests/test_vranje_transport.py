import copy
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from types import SimpleNamespace

import shapely

from nastroje.vranje_transport import STATION, clip_path, compile_transport, digest
from doplnky.jizdni_rady.overlay_hook import build_overlay, validate

ROOT = Path(__file__).resolve().parents[1]


class TransportTest(unittest.TestCase):
    def setUp(self):
        self.places = {
            STATION: {'lat': 0, 'lon': 0, 'kind': 'bus_station', 'area': [[-1, -1], [1, -1], [1, 1], [-1, 1], [-1, -1]]},
            'other': {'lat': 0, 'lon': 30, 'kind': 'settlement_reference'},
        }
        self.record = {'id': 'd', 'route_id': 'r', 'direction': 'forward', 'origin_id': STATION,
                       'destination_id': 'other', 'service_id': 'weekday', 'service_day_seconds': 60}
        self.timetable = {'timezone': 'Europe/Belgrade', 'snapshot_id': 'source', 'effective_date': None,
                          'sources': [{'url': 'https://example.org/timetable.pdf'}],
                          'routes': [{'id': 'r', 'name': 'A — B', 'ordered_named_places': [STATION, 'other']}],
                          'departures': [self.record]}
        self.area = shapely.box(-10, -10, 10, 10)

    def response(self, places):
        coordinates = [[p['lon'], p['lat']] for p in places]
        return {'code': 'Ok', 'waypoints': [{'location': p, 'distance': 0} for p in coordinates],
                'routes': [{'geometry': {'coordinates': coordinates}, 'distance': 30}]}

    def compile(self, **kwargs):
        return compile_transport(self.timetable, self.places, self.response, self.area, lambda lat, lon: (lon, lat), **kwargs)

    def test_outbound_dwell_and_boundary(self):
        data = self.compile()
        trip = data['trips'][0]
        self.assertEqual(trip['entry'], 60)
        self.assertEqual(trip['start'], -840)
        self.assertEqual(trip['exit'], trip['end'])
        self.assertEqual(data['shapes'][0]['points'][-1], [10, 0])

    def test_inbound_does_not_use_remote_departure_as_arrival(self):
        self.record.update(direction='reverse', origin_id='other', destination_id=STATION)
        trip = self.compile()['trips'][0]
        self.assertGreater(trip['entry'], trip['departure'])
        self.assertGreater(trip['exit'], trip['entry'])
        self.assertEqual(trip['end'] - trip['exit'], 900)
        self.assertEqual(trip['start'], trip['entry'])

    def test_unverified_and_geographic_candidates_stay_excluded(self):
        del self.places['other']
        data = self.compile()
        self.assertFalse(data['trips'])
        self.assertEqual([p['id'] for p in data['excluded']], ['d'])
        self.places['other'] = {'lat': 0, 'lon': 30, 'kind': 'settlement_reference'}
        self.record['geographic_condition'] = 'Po potrebi'
        self.assertFalse(self.compile()['trips'])

    def test_in_map_settlement_reference_is_not_a_stop(self):
        self.places['other'] = {'lat': 0, 'lon': 5, 'kind': 'settlement_reference'}
        data = self.compile()
        self.assertFalse(data['trips'])
        self.assertIn('not a verified stop', data['excluded'][0]['reason'])
        self.places['other']['kind'] = 'bus_station'
        trip = self.compile()['trips'][0]
        self.assertEqual(trip['end'] - trip['exit'], 900)

    def test_building_crossing_is_accounted_even_on_first_route(self):
        data = self.compile(buildings=shapely.box(3, -2, 6, 2))
        self.assertFalse(data['trips'])
        self.assertEqual(len(data['excluded']), 1)
        self.assertIn('building', data['excluded'][0]['reason'])

    def test_directional_route_cache_does_not_reverse_path(self):
        self.timetable['departures'].append({**self.record, 'id': 'return', 'direction': 'reverse',
                                             'origin_id': 'other', 'destination_id': STATION})
        data = self.compile()
        self.assertEqual(len(data['shapes']), 2)
        self.assertNotEqual(data['shapes'][0]['points'], data['shapes'][1]['points'])

    def test_first_exit_and_last_entry_on_reentering_route(self):
        coordinates = [[0, 0], [20, 0], [20, 5], [0, 5]]
        forward = clip_path(coordinates, self.area, lambda lat, lon: (lon, lat))
        self.assertEqual(forward[0][-1], (10, 0))
        inbound = clip_path([[30, 0], [0, 0], [20, 0], [20, 5], [0, 5]], self.area, lambda lat, lon: (lon, lat))
        self.assertEqual(inbound[0][-1], (0, 5))

    def test_snapshot_validation_rejects_injected_departure(self):
        data = self.compile()
        data['snapshot_id'] = digest(data)
        validate(data, self.timetable)
        data['trips'][0]['id'] = 'held'
        data['snapshot_id'] = digest({k: v for k, v in data.items() if k != 'snapshot_id'})
        with self.assertRaisesRegex(ValueError, 'pozdržený'):
            validate(data, self.timetable)

    def test_snapshot_rejects_changed_source_time_and_unaccounted_record(self):
        for key, value in (('departure', 61), ('days', [5])):
            data = self.compile()
            data['trips'][0][key] = value
            data['snapshot_id'] = digest(data)
            with self.assertRaisesRegex(ValueError, 'původnímu'):
                validate(data, self.timetable)
        data = self.compile()
        data['trips'] = []
        data['snapshot_id'] = digest(data)
        with self.assertRaisesRegex(ValueError, 'chybí evidence'):
            validate(data, self.timetable)

    def test_hook_publishes_shared_geometry_only_to_intersecting_squares(self):
        data = self.compile()
        data['map'] = {'center': [0, 0], 'half': 10, 'chunks': [[0, 0], [2, 0]]}
        data['snapshot_id'] = digest(data)
        geo = SimpleNamespace(CHUNKS=[(0, 0), (2, 0)], HALF=10, LON0=0, LAT0=0,
                              chunk_center=lambda c: (c[0] * 20, c[1] * 20))
        with TemporaryDirectory() as tmp, patch.dict('sys.modules', {'geo': geo}):
            root = Path(tmp)
            assets = root / 'assets'
            assets.mkdir()
            config = assets / 'enabled.json'
            config.write_text(json.dumps({'file': 'transport.json', 'timetable': 'timetable.json'}))
            (root / 'transport.json').write_text(json.dumps(data))
            (root / 'timetable.json').write_text(json.dumps(self.timetable))
            ctx = {'assets_dir': assets, 'site_dir': root / 'site', 'data_file': config}
            first = build_overlay(ctx)
            second = build_overlay(ctx)
            self.assertEqual(first, second)
            self.assertEqual(set(first['chunks']), {'0_0'})
            payload = json.loads((root / 'site/doplnky/jizdni_rady' / first['chunks']['0_0']).read_text(encoding='utf-8'))
            self.assertEqual(len(payload['shapes']), 1)
            self.assertEqual(payload['trips'][0]['departure'], 60)
            self.assertNotIn('estimate', payload['trips'][0])
            geo.HALF = 11
            with self.assertRaisesRegex(ValueError, 'jinou mapu'):
                build_overlay(ctx)
            geo.HALF = 10
            config.write_text(json.dumps({'file': '../outside.json', 'timetable': 'timetable.json'}))
            with self.assertRaisesRegex(ValueError, 'repozitáři'):
                build_overlay(ctx)

    def test_committed_data_accounts_every_usable_record(self):
        file = ROOT / 'timetables/vranje/transport.json'
        if not file.exists():
            self.skipTest('No published map snapshot')
        timetable = json.loads((ROOT / 'timetables/vranje/timetable.json').read_text(encoding='utf-8'))
        data = json.loads(file.read_text(encoding='utf-8'))
        validate(data, timetable)
        included = {p['id'] for p in data['trips']}
        excluded = {p['id'] for p in data['excluded']}
        self.assertFalse(included & excluded)
        self.assertEqual(included | excluded, {p['id'] for p in timetable['departures']})
        self.assertTrue(all(p['estimated'] for p in data['trips']))
        changed = copy.deepcopy(data)
        changed['trips'][0]['entry'] += 1
        with self.assertRaisesRegex(ValueError, 'snapshot'):
            validate(changed, timetable)


if __name__ == '__main__':
    unittest.main()
