"""Vranje extraction tests; PDF integration runs only with the pinned local archives."""

import copy
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from nastroje import vranje_timetable as vt


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "timetables" / "vranje"
SOURCE_DIR = ROOT / "build" / "vranje-timetable" / "sources"


def cell(raw, route="feja", direction="forward", day="weekday", source="primary", suffix=""):
    ident = f"{source}-{route}-{day}-{direction}{suffix}"
    return {
        "id": ident, "source_id": source, "page": 1, "route_id": route,
        "service_id": day, "direction": direction, "raw": raw,
        "source_route_label": route, "source_endpoint_header": "Vranje",
        "bbox": [100, 100, 200, 200],
        "tokens": [{"id": f"{ident}-t{i}", "raw": m.group(), "offset": m.start(),
                    "bbox": [101, 101 + i, 130, 110 + i]}
                   for i, m in enumerate(vt.TIME_LIKE.finditer(raw), 1)],
    }


class CellParsingTests(unittest.TestCase):
    def test_clocks_punctuation_and_wrapped_notes(self):
        events, error = vt.parse_cell("4:30; 06:15 (Iz\nKorb.); 07:00,")
        self.assertIsNone(error)
        self.assertEqual([r["departure_time"] for r in events], ["04:30", "06:15", "07:00"])
        self.assertEqual(events[0]["service_day_seconds"], 16200)
        self.assertEqual(events[1]["raw_note"], "Iz\nKorb.")

    def test_corrupted_times_are_not_repaired(self):
        for raw in ("24:01", "06:60", "14:2", "07:00;)1;22:35:01;02 0:35 (šk",
                    "06:00 (unclosed", "06:00 arbitrary text", "06:00; 7:0"):
            with self.subTest(raw=raw):
                self.assertEqual(vt.parse_cell(raw), ([], "malformed_cell"))

    def test_parenthesized_departure_and_adjacent_tokens(self):
        events, error = vt.parse_cell("06:10; (22:30 Yumco);07:00 (Iz Kor) 12:10")
        self.assertIsNone(error)
        self.assertEqual(events[1]["raw_note"], "Yumco")
        self.assertEqual(events[2]["raw_note"], "Iz Kor")
        self.assertEqual(len(events), 4)

    def test_spatial_reconstruction_ignores_pdf_object_order(self):
        chars = [
            {"text": "B", "baseline": 20, "bbox": [4, 12, 8, 21]},
            {"text": "A", "baseline": 10, "bbox": [4, 2, 8, 11]},
            {"text": "C", "baseline": 20, "bbox": [10, 12, 14, 21]},
        ]
        raw, positions = vt.spatial_text(chars)
        self.assertEqual(raw, "A\nB C")
        self.assertEqual(len(raw), len(positions))
        self.assertEqual(vt.bbox_union(positions), [4, 2, 14, 21])


class NormalizationTests(unittest.TestCase):
    def test_remote_column_is_a_departure_not_an_arrival(self):
        records, issues, _ = vt.normalize([cell("05:45 (Iz Korb.)", direction="reverse")])
        self.assertFalse(issues)
        self.assertEqual(records[0]["origin_id"], vt.place_id("Korbevac"))
        self.assertEqual(records[0]["destination_id"], vt.SUBURBAN)
        self.assertIsNone(records[0]["arrival_time"])

    def test_calendar_simplification_preserves_geography_and_day(self):
        records, issues, _ = vt.normalize([cell("17:30 (Tib. šk)", route="trebesinje", day="saturday")])
        self.assertFalse(issues)
        self.assertEqual(records[0]["service_id"], "saturday")
        self.assertEqual(records[0]["destination_id"], vt.place_id("Tibužde"))
        self.assertTrue(records[0]["simplifications"])

    def test_seasonal_alternatives_hold_only_conflicting_times(self):
        records, issues, _ = vt.normalize([cell(
            "11:30; 17:00 (od 16.10 do 14.04); 11:30; 19:45 (od 15.04 do 15.10)",
            route="radovnica", direction="reverse")])
        self.assertEqual([r["departure_time"] for r in records], ["11:30"])
        self.assertEqual(len(records[0]["provenance"]), 2)
        self.assertEqual(issues[0]["type"], "seasonal_alternatives")
        self.assertEqual([r["departure_time"] for r in issues[0]["candidates"]], ["17:00", "19:45"])

    def test_single_season_restriction_can_be_relaxed(self):
        records, issues, _ = vt.normalize([cell("18:00 (od 15.04 do 15.10)")])
        self.assertFalse(issues)
        self.assertTrue(records[0]["simplifications"])

    def test_category_defaults_and_named_origins(self):
        regional, _ = vt.endpoints("beograd", "forward")
        suburban, _ = vt.endpoints("banja", "forward")
        named, _ = vt.endpoints("cukovac", "forward")
        city, _ = vt.endpoints("sobina", "forward")
        self.assertEqual(regional[0], vt.MAIN)
        self.assertEqual(suburban[0], vt.SUBURBAN)
        self.assertEqual(named[0], vt.place_id("Gornja Čaršija"))
        self.assertEqual(city[0], vt.place_id("Balinovac"))

    def test_geographic_overrides_are_not_calendar_conditions(self):
        cases = [
            ("feja", "forward", "19:40 (Do Klisurice)", "destination_id", vt.place_id("Klisurica")),
            ("feja", "forward", "22:15 (Do Korbevca)", "destination_id", vt.place_id("Korbevac")),
            ("han", "forward", "22:15 (samo sa AS)", "origin_id", vt.MAIN),
            ("prohor", "reverse", "06:00 (Po potrebi iz Klenike)", "origin_id", vt.place_id("Klenike")),
            ("trgoviste-sajince", "reverse", "15:10 (Trgovište)", "origin_id", vt.place_id("Trgovište")),
        ]
        for route, direction, raw, field, expected in cases:
            with self.subTest(raw=raw):
                records, issues, _ = vt.normalize([cell(raw, route=route, direction=direction)])
                self.assertFalse(issues)
                self.assertEqual(records[0][field], expected)
                self.assertEqual(records[0]["geographic_overrides"][field], expected)

    def test_ambiguous_connections_and_factory_extensions_are_held(self):
        for route, raw in (("sobina", "22:15 (Yumco)"),
                           ("bustranje", "22:20 (Veza Radovnica)"),
                           ("radovnica", "19:45 (Žbevac)")):
            records, issues, _ = vt.normalize([cell(raw, route=route)])
            self.assertFalse(records)
            self.assertEqual(issues[0]["type"], "geographic_interpretation")

    def test_factory_work_calendar_is_simplified_not_rerouted(self):
        fixture = cell("04:45; 14:15", route="sajince", day="saturday")
        fixture["source_route_label"] = "Radovnica - Trgovište - Šajince (Saobraća kad radi Yumco ili Simpo)"
        records, issues, _ = vt.normalize([fixture])
        self.assertFalse(issues)
        self.assertTrue(all(r["simplifications"] for r in records))
        self.assertTrue(all(r["destination_id"] == vt.place_id("Šajince") for r in records))

    def test_composite_terminal_heading_does_not_invent_destination(self):
        records, issues, _ = vt.normalize([cell("04:45; 14:15", route="trgoviste-sajince", day="saturday")])
        self.assertFalse(records)
        self.assertEqual(len(issues), 2)
        self.assertTrue(all(i["type"] == "geographic_interpretation" for i in issues))
        self.assertEqual(issues[0]["candidates"][0]["candidate_destination_ids"],
                         [vt.place_id("Trgovište"), vt.place_id("Šajince")])

    def test_on_request_geography_is_not_discarded_as_a_calendar_restriction(self):
        records, issues, _ = vt.normalize([
            cell("06:00 (Po\npotrebi iz Klenike)", route="prohor", direction="reverse")])
        self.assertFalse(issues)
        self.assertEqual(records[0]["origin_id"], vt.place_id("Klenike"))
        self.assertEqual(records[0]["geographic_condition"], "on_request")
        self.assertFalse(records[0]["simplifications"])

    def test_inactive_blank_and_other_day_reference_remain_distinct(self):
        fixtures = [cell("Ne saobraća", suffix="-inactive"), cell("", suffix="-blank"),
                    cell("Saobraća  Subotom i Nedeljom", suffix="-other")]
        records, issues, _ = vt.normalize(fixtures)
        self.assertFalse(records)
        self.assertFalse(issues)
        self.assertEqual([c["disposition"] for c in fixtures],
                         ["explicit_non_operation", "blank_unknown", "operates_other_days"])

    def test_exact_deduplication_does_not_merge_other_days_or_directions(self):
        fixtures = [cell("07:00"), cell("07:00", suffix="-copy"),
                    cell("07:00", day="saturday"), cell("07:00", direction="reverse")]
        records, issues, merged = vt.normalize(fixtures)
        self.assertFalse(issues)
        self.assertEqual(len(records), 3)
        self.assertEqual(merged, 1)
        self.assertEqual(len(records[0]["provenance"]), 2)

    def test_overlap_is_held_without_assigning_physical_trip_identity(self):
        records, issues, _ = vt.normalize([cell("23:00", route="beograd"), cell("23:00", route="novi-sad")])
        self.assertFalse(records)
        self.assertEqual(issues[0]["type"], "suspected_overlap")
        self.assertTrue(all(r["physical_trip_id"] is None for r in issues[0]["candidates"]))

    def test_as_waypoint_is_not_split_into_estimated_legs(self):
        places, routes = vt.catalogs([cell("06:00", route="sobina")])
        route = routes[0]
        self.assertEqual(route["ordered_named_places"],
                         [vt.place_id("Balinovac"), vt.MAIN, vt.place_id("Sobina")])
        self.assertIsNone(route["waypoint_times"])
        self.assertTrue(all(p["coordinates"] is None for p in places))
        self.assertNotEqual(vt.MAIN, vt.place_id("Vranje"))

    def test_comparison_only_does_not_fill_primary_blank(self):
        primary = cell("", route="bustranje", day="sunday")
        comparison = cell("07:00", route="bustranje", day="sunday", source="comparison")
        records, _, _ = vt.normalize([primary])
        self.assertFalse(records)
        differences = vt.compare_cells([primary, comparison])
        self.assertEqual(differences[0]["comparison_only_times"], ["07:00"])

    def test_decisions_are_fingerprint_bound_and_retain_discarded_alternatives(self):
        fixture = cell("17:00 (od 16.10 do 14.04); 19:45 (od 15.04 do 15.10)")
        records, issues, _ = vt.normalize([fixture])
        selected = issues[0]["candidates"][0]["id"]
        decision = {
            "source_fingerprints": vt.FINGERPRINTS,
            "decisions": [{"issue_id": issues[0]["id"], "action": "select",
                           "selected_record_ids": [selected], "reason": "Fixture selection",
                           "corrections": {selected: {"departure_time": "17:05"}}}],
        }
        vt.apply_decisions(records, issues, decision)
        self.assertEqual(records[0]["departure_time"], "17:05")
        self.assertEqual(records[0]["service_day_seconds"], 61500)
        self.assertEqual(issues[0]["status"], "resolved")
        self.assertEqual(len(issues[0]["resolution"]["discarded_record_ids"]), 1)
        with self.assertRaisesRegex(ValueError, "fingerprints"):
            vt.apply_decisions([], issues, {**decision, "source_fingerprints": {}})
        stale = copy.deepcopy(decision)
        stale["decisions"][0]["issue_id"] = "nonexistent"
        with self.assertRaisesRegex(ValueError, "Stale"):
            vt.apply_decisions([], issues, stale)

    def test_invalid_decisions_fail_instead_of_succeeding_silently(self):
        _, issues, _ = vt.normalize([cell("05:15 (Yumco)", route="sobina")])
        for patch in ({"action": "ignore"}, {"action": "select", "selected_record_ids": ["unknown"]},
                      {"action": "exclude", "selected_record_ids": ["unknown"]}, {"reason": ""}):
            decision = {"issue_id": issues[0]["id"], "action": "exclude", "reason": "Fixture", **patch}
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                vt.apply_decisions([], copy.deepcopy(issues),
                                   {"source_fingerprints": vt.FINGERPRINTS, "decisions": [decision]})


class PersistedSnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.timetable = json.loads((SNAPSHOT / "timetable.json").read_text(encoding="utf-8"))
        cls.review = json.loads((SNAPSHOT / "review.json").read_text(encoding="utf-8"))

    def test_snapshot_schema_provenance_and_report_are_consistent(self):
        vt.validate(self.timetable, self.review)
        self.assertEqual(self.timetable["snapshot_id"], self.review["snapshot_id"])
        self.assertEqual(vt.summarize(self.timetable, self.review), self.review["summary"])
        self.assertEqual(vt.readable_report(self.timetable, self.review), (SNAPSHOT / "report.md").read_bytes())

    def test_all_occurrences_are_accounted_and_comparison_never_usable(self):
        pages = self.review["pages"]
        self.assertEqual([p["diagnostic_occurrences"] for p in pages[:6]], [131, 195, 88, 155, 55, 71])
        self.assertEqual([p["diagnostic_occurrences"] for p in pages[6:]], [64, 58, 137, 184, 153, 87])
        self.assertEqual(sum(p["spatial_occurrences"] for p in pages[6:]), 685)
        self.assertTrue(all(c["disposition"] != "unresolved_content" for c in self.review["cells"]
                            if c["source_id"] == "primary"))
        self.assertTrue(all(p["source_id"] == "primary" for r in self.timetable["departures"] for p in r["provenance"]))

    def test_invalid_references_times_and_unresolved_candidates_fail_validation(self):
        for key, value in (("origin_id", "unknown"), ("route_id", "unknown"),
                           ("pattern_id", "unknown"), ("service_day_seconds", -1)):
            altered = copy.deepcopy(self.timetable)
            altered["departures"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                vt.validate(altered, self.review)
        altered = copy.deepcopy(self.timetable)
        altered["departures"][0]["provenance"][0]["token_id"] = "missing"
        with self.assertRaises(ValueError):
            vt.validate(altered, self.review)
        altered = copy.deepcopy(self.timetable)
        altered["departures"].append(self.review["issues"][0]["candidates"][0])
        with self.assertRaisesRegex(ValueError, "unresolved"):
            vt.validate(altered, self.review)

    def test_failed_validation_preserves_last_good_files(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            vt.write_outputs(output, self.timetable, self.review)
            before = {p.name: p.read_bytes() for p in output.iterdir()}
            altered = copy.deepcopy(self.timetable)
            altered["departures"][0]["origin_id"] = "unknown"
            with self.assertRaises(ValueError):
                vt.write_outputs(output, altered, self.review)
            self.assertEqual(before, {p.name: p.read_bytes() for p in output.iterdir()})

    def test_failed_multi_file_publish_rolls_back_last_good_files(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            before = {name: b"old snapshot" for name in ("timetable.json", "review.json", "report.md")}
            for name, value in before.items():
                (output / name).write_bytes(value)
            real_replace = vt.os.replace
            calls = 0

            def failing_replace(source, destination):
                nonlocal calls
                calls += 1
                if calls == 3:
                    raise OSError("Fixture disk failure")
                return real_replace(source, destination)

            with mock.patch.object(vt.os, "replace", side_effect=failing_replace):
                with self.assertRaisesRegex(OSError, "disk failure"):
                    vt.write_outputs(output, self.timetable, self.review)
            self.assertEqual(before, {p.name: p.read_bytes() for p in output.iterdir()})

    def test_exclusion_decision_reconciles_every_held_occurrence(self):
        fixture = json.loads(json.dumps(self.review))
        fixture["decisions"] = [{"issue_id": i["id"], "action": "exclude", "reason": "Fixture exclusion"}
                                for i in fixture["issues"] if i["status"] == "unresolved"]
        records = copy.deepcopy(self.timetable["departures"])
        issues = copy.deepcopy(self.review["issues"])
        vt.apply_decisions(records, issues, fixture)
        cells = copy.deepcopy(self.review["cells"])
        pages = copy.deepcopy(self.review["pages"])
        vt.account(cells, records, issues, pages)
        self.assertFalse(any(t["disposition"] == "held" for c in cells for t in c["tokens"]))
        self.assertTrue(any(t["disposition"] == "excluded_by_review" for c in cells for t in c["tokens"]))


@unittest.skipUnless(all((SOURCE_DIR / s["filename"]).exists() for s in vt.SOURCES.values()),
                     "Pinned PDF archives are intentionally not redistributed")
class ActualPDFTests(unittest.TestCase):
    def test_actual_snapshots_regenerate_byte_identically_and_keep_direction(self):
        a, b = vt.build(SOURCE_DIR)
        self.assertEqual(vt.encode(a), (SNAPSHOT / "timetable.json").read_bytes())
        self.assertEqual(vt.encode(b), (SNAPSHOT / "review.json").read_bytes())
        a2, b2 = vt.build(SOURCE_DIR, {"source_fingerprints": vt.FINGERPRINTS, "decisions": []})
        self.assertEqual(vt.encode(a), vt.encode(a2))
        self.assertEqual(vt.encode(b), vt.encode(b2))
        cells = {c["id"]: c for c in b["cells"]}
        self.assertIn("17:00", cells["primary-p3-beograd-forward"]["raw"])
        self.assertIn("ekspres", cells["primary-p3-beograd-forward"]["raw"])
        self.assertEqual(len(cells["primary-p2-banja-forward"]["tokens"]), 16)
        self.assertEqual(len(cells["primary-p2-banja-reverse"]["tokens"]), 16)
        self.assertEqual(cells["primary-p2-lepcince-reverse"]["disposition"], "operates_other_days")
        self.assertEqual(cells["primary-p6-tibuzde-forward"]["disposition"], "blank_unknown")
        self.assertTrue(cells["comparison-p3-han-reverse"]["raw"].lstrip().startswith("04:45;"))
        self.assertTrue(any(i["type"] == "malformed_cell" and "comparison-p4-bustranje-reverse" in i["cell_ids"]
                            for i in b["comparison_issues"]))

    def test_actual_review_selection_and_correction_roundtrip(self):
        review = json.loads((SNAPSHOT / "review.json").read_text(encoding="utf-8"))
        target = next(i for i in review["issues"] if i["type"] == "seasonal_alternatives")
        candidate = target["candidates"][0]
        decisions = {"source_fingerprints": vt.FINGERPRINTS, "decisions": [{
            "issue_id": target["id"], "action": "select", "reason": "Fixture selection only",
            "selected_record_ids": [candidate["id"]],
            "corrections": {candidate["id"]: {"departure_time": "17:05"}},
        }]}
        timetable, result = vt.build(SOURCE_DIR, decisions)
        selected = next(r for r in timetable["departures"] if r["id"] == candidate["id"])
        self.assertEqual(selected["departure_time"], "17:05")
        self.assertEqual(result["summary"]["usable_departures"], review["summary"]["usable_departures"] + 1)
        timetable2, result2 = vt.build(SOURCE_DIR, result)
        self.assertEqual(vt.encode(timetable), vt.encode(timetable2))
        self.assertEqual(vt.encode(result), vt.encode(result2))

    def test_changed_fingerprint_cannot_overwrite_existing_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sources = root / "sources"
            sources.mkdir()
            (sources / vt.SOURCES["primary"]["filename"]).write_bytes(b"not the approved PDF")
            output = root / "output"
            output.mkdir()
            (output / "timetable.json").write_bytes(b"last good snapshot")
            error = io.StringIO()
            with contextlib.redirect_stderr(error):
                self.assertEqual(vt.main(["--sources", str(sources), "--output", str(output)]), 1)
            self.assertIn("Unreviewed source fingerprint", error.getvalue())
            self.assertEqual((output / "timetable.json").read_bytes(), b"last good snapshot")
            self.assertFalse((output / "review.json").exists())


if __name__ == "__main__":
    unittest.main()
