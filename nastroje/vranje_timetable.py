"""Offline extraction of the two pinned Vranje timetables (not a GTFS feed)."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unicodedata


VERSION = "1.0.0"
ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "primary": {
        "filename": "station-vranje.pdf",
        "url": "https://kavimjedinstvo.rs/AS-Vranje-Red-voznje.pdf",
        "sha256": "51c228acf97a9159f37d458bd72811c4576d4440e01104cadcc101c906457428",
        "bytes": 209893, "pages": 6, "document_date": None,
        "diagnostic_time_counts": [131, 195, 88, 155, 55, 71],
    },
    "comparison": {
        "filename": "kavim-timetable.pdf",
        "url": "https://kavimjedinstvo.ticketing.rs/red-voznje-all-ok.pdf",
        "sha256": "d5de93c0af8fd9d2cf5c96cb1ef4ede908b5b35dbb31c4548444e0465af0e58e",
        "bytes": 491844, "pages": 6, "document_date": "2023-08-14",
        "diagnostic_time_counts": [64, 58, 137, 184, 153, 87],
    },
}
TIME = re.compile(r"(?<!\d)(\d{1,2}):(\d{2})(?!\d)")
TIME_LIKE = re.compile(r"\d{1,2}:\d{2}")
SEASON = re.compile(r"\b(?:od\s+)?\d{1,2}\.\d{1,2}\.?\s*do\b", re.I)
FINGERPRINTS = {k: v["sha256"] for k, v in SOURCES.items()}


def stable_id(kind, *parts):
    value = json.dumps(parts, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return kind + "-" + hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]


def clock(value):
    match = TIME.fullmatch(value)
    if not match:
        raise ValueError(f"Invalid departure time: {value!r}")
    hour, minute = map(int, match.groups())
    if hour > 23 or minute > 59:
        raise ValueError(f"Invalid departure time: {value!r}")
    return f"{hour:02}:{minute:02}", hour * 3600 + minute * 60


def folded(value):
    return "".join(c for c in unicodedata.normalize("NFD", value.casefold())
                   if not unicodedata.combining(c))


# Route names and layout coordinates are curated against the fingerprinted PDFs.
# They are not a heuristic for a future revision of the operator's documents.
ROUTES = {
    "beograd": ("regional", ["Vranje", "Beograd"]),
    "novi-sad": ("regional", ["Vranje", "Novi Sad"]),
    "kamenica-beograd": ("connecting", ["Kosovska Kamenica", "Beograd"]),
    "kamenica": ("regional", ["Vranje", "Kosovska Kamenica"]),
    "nis": ("regional", ["Vranje", "Niš"]),
    "kragujevac": ("regional", ["Vranje", "Kragujevac"]),
    "bor": ("regional", ["Vranje", "Niš", "Bor"]),
    "radovnica": ("regional", ["Vranje", "Radovnica"]),
    "sajince": ("connecting", ["Radovnica", "Šajince"]),
    "trgoviste-sajince": ("connecting", ["Radovnica", "Trgovište", "Šajince"]),
    "trgoviste": ("connecting", ["Radovnica", "Trgovište"]),
    "bujanovac": ("regional", ["Vranje", "Bujanovac"]),
    "han": ("regional", ["Vranje", "Vladičin Han"]),
    "surdulica": ("regional", ["Vranje", "Vladičin Han", "Surdulica"]),
    "surdulica-express": ("regional", ["Vranje", "Vladičin Han", "Surdulica"]),
    "prohor": ("regional", ["Vranje", "Pautina", "Sveti Prohor Pčinjski"]),
    "spancevac": ("regional", ["Spančevac", "Klenike", "Vranje"]),
    "banja": ("suburban", ["Vranje", "Vranjska Banja"]),
    "banja-bresnica": ("suburban", ["Vranje", "Bresnica", "Vranjska Banja"]),
    "tibuzde": ("suburban", ["Vranje", "Zlatokop", "Tibužde"]),
    "cukovac": ("suburban", ["Gornja Čaršija", "Železnička stanica Vranje", "Ćukovac"]),
    "mijovce": ("suburban", ["Vranje", "Golemo Selo", "Mijovce"]),
    "vrtogos": ("suburban", ["Vranje", "Gornji Vrtogoš"]),
    "feja": ("suburban", ["Vranje", "Kriva Feja"]),
    "zapsko": ("suburban", ["Vranje", "Pavlovac", "Gornje Žapsko"]),
    "trebesinje": ("suburban", ["Vranje", "Tibužde", "Trebešinje", "Nastavce"]),
    "bustranje": ("suburban", ["Vranje", "Ristovac", "Buštranje"]),
    "sobina": ("city", ["Balinovac", "AS Vranje", "Sobina"]),
    "bunusevac": ("city", ["Bunuševac", "Yumco"]),
    "tesoviste": ("suburban", ["Vranje", "Mečkovac", "Tesovište"]),
    "prvonek": ("suburban", ["Vranjska Banja", "Prvonek"]),
    "lepcince": ("suburban", ["Vranje", "Zlatokop", "Lepčince"]),
    "barelic": ("suburban", ["Vranje", "Zlatokop", "Barelić"]),
    "mostanica": ("suburban", ["Vranje", "Bresnica", "Moštanica"]),
    "soderce": ("suburban", ["Vranje", "Soderce"]),
}
ALIASES = {
    "Vladičin Han": ["Vl. Han", "Vl.Han"],
    "Golemo Selo": ["G. Selo"],
    "Gornja Čaršija": ["G.Čaršija", "Gornja Čaršija"],
    "Gornje Žapsko": ["G. Žapsko"],
    "Gornji Vrtogoš": ["Vrtogoš"],
    "Sveti Prohor Pčinjski": ["Sv. Prohor Pčinjski", "Prohor Pčinjski"],
    "Kosovska Kamenica": ["K.Kamenica", "K. Kamenica"],
    "Železnička stanica Vranje": ["Ž. Stanica"],
    "AS Vranje": ["AS"],
    "Klisurica": ["Klisur.", "Klisu", "Klisurice"],
    "Korbevac": ["Korb.", "Kor", "Korbevca"],
    "Tibužde": ["Tib", "Tib."],
}

# (route key, top of route band, top of time cells). None means a status-only band.
LAYOUTS = {
    "primary": [
        ("weekday", (157.75, 373.64), 829, [
            ("beograd", 36, 60), ("novi-sad", 108, 132), ("kamenica-beograd", 156, 180),
            ("kamenica", 204, 228), ("nis", 252, 276), ("kragujevac", 300, 324),
            ("radovnica", 348, 372), ("sajince", 396, 420), ("bujanovac", 444, 468),
            ("han", 540, 564), ("surdulica", 612, 636), ("surdulica-express", 684, 708),
            ("prohor", 732, 756), ("spancevac", 780, 804)]),
        ("weekday", (218.25, 360.74), 830, [
            ("banja", 28.6, 45.3), ("tibuzde", 95.4, 112.1), ("cukovac", 145.5, 162.2),
            ("mijovce", 195.6, 212.3), ("vrtogos", 228.9, 245.6), ("feja", 279, 295.7),
            ("zapsko", 362.5, 379.2), ("trebesinje", 412.6, 429.3),
            ("bustranje", 479.3, 496), ("sobina", 529.4, 546.1),
            ("bunusevac", 612.9, 629.6), ("tesoviste", 646.3, None),
            ("prvonek", 662.9, 679.6), ("lepcince", 696.4, None),
            ("barelic", 713, 729.7), ("mostanica", 746.4, 763.1), ("soderce", 779.8, 796.5)]),
        ("saturday", (198.21, 392.88), 813, [
            ("beograd", 53.4, 78.7), ("kamenica-beograd", 104, 129.4),
            ("novi-sad", 154.7, 180), ("nis", 205.3, 230.6), ("kamenica", 255.9, 281.2),
            ("kragujevac", 306.5, 331.8), ("radovnica", 357.1, 382.4),
            ("trgoviste-sajince", 433, 458.3), ("bujanovac", 483.6, 508.9),
            ("han", 559.5, 584.8), ("surdulica", 610.1, 635.4),
            ("surdulica-express", 660.7, 686), ("prohor", 711.3, 736.7),
            ("spancevac", 761.9, 787.3)]),
        ("saturday", (226.78, 375.22), 829, [
            ("banja", 31.4, 50.9), ("tibuzde", 89.8, 109.2), ("cukovac", 148.1, 167.5),
            ("mijovce", 206.4, 225.9), ("vrtogos", 245.3, 264.8), ("feja", 303.6, 323.1),
            ("zapsko", 400.9, 420.3), ("trebesinje", 459.2, 478.7),
            ("bustranje", 537, 556.5), ("sobina", 575.9, 595.4),
            ("tesoviste", 634.2, 653.7), ("lepcince", 673.2, 692.6),
            ("prvonek", 712.1, None), ("barelic", 731.5, 750.9),
            ("mostanica", 770.4, None), ("soderce", 789.8, 809.3)]),
        ("sunday", (199.09, 394.24), 803, [
            ("beograd", 64, 90.4), ("kamenica-beograd", 116.7, 143.1),
            ("novi-sad", 169.5, 195.8), ("nis", 222.2, 248.6),
            ("kragujevac", 274.9, 301.3), ("radovnica", 327.7, 354),
            ("trgoviste", 406.7, 433.1), ("bujanovac", 459.5, 485.8),
            ("han", 538.6, 564.9), ("surdulica", 617.6, 644),
            ("surdulica-express", 696.7, 723.1), ("prohor", 749.5, 775.9)]),
        ("sunday", (231.90, 405.16), 829, [
            ("banja-bresnica", 35.3, 58.6), ("tibuzde", 105.3, 128.7),
            ("cukovac", 152, 175.3), ("mijovce", 198.7, 222), ("vrtogos", 268.7, 292),
            ("feja", 315.3, 338.7), ("zapsko", 385.4, 408.7),
            ("trebesinje", 432.1, 455.4), ("bustranje", 525.4, 548.8),
            ("sobina", 572.1, 595.4), ("lepcince", 618.7, 642),
            ("tesoviste", 665.4, None), ("prvonek", 688.8, None),
            ("barelic", 712.1, 735.4), ("mostanica", 782, None), ("soderce", 805.5, None)]),
    ],
    "comparison": [
        ("sunday", (233.20, 406.44), 700, [
            ("banja-bresnica", 117, 136), ("tibuzde", 173, 192),
            ("cukovac", 210, 229), ("mijovce", 247, 266), ("vrtogos", 285, 304),
            ("feja", 322, 341), ("zapsko", 387, 406), ("trebesinje", 424, 443),
            ("bustranje", 499, 518), ("sobina", 536, 555), ("lepcince", 573, 592),
            ("tesoviste", 623, None), ("prvonek", 642, None),
            ("barelic", 661, None), ("mostanica", 679, None)]),
        ("sunday", (207.73, 386.40), 700, [
            ("beograd", 117, 136), ("kamenica-beograd", 178, 197),
            ("novi-sad", 215, 234), ("nis", 252, 271), ("kragujevac", 307, 326),
            ("bor", 344, 363), ("radovnica", 381, 400), ("trgoviste", 418, 437),
            ("bujanovac", 456, 475), ("han", 512, 531), ("surdulica", 567, 586),
            ("surdulica-express", 623, 642), ("prohor", 661, 680)]),
        ("weekday", (164.50, 371.74), 705, [
            ("beograd", 117, 133), ("novi-sad", 175, 192),
            ("kamenica-beograd", 204, 221), ("kamenica", 234, 251),
            ("nis", 263, 280), ("bor", 308, 324), ("kragujevac", 337, 354),
            ("radovnica", 367, 384), ("sajince", 414, 431), ("bujanovac", 444, 461),
            ("han", 503, 520), ("surdulica", 547, 564),
            ("surdulica-express", 591, 608), ("prohor", 621, 638), ("spancevac", 650, 667)]),
        ("weekday", (184.50, 387.89), 738, [
            ("banja", 84, 100), ("tibuzde", 138, 155), ("cukovac", 179, 196),
            ("mijovce", 220, 237), ("vrtogos", 248, 265), ("feja", 290, 307),
            ("zapsko", 332, 349), ("trebesinje", 371, 388),
            ("bustranje", 425, 442), ("sobina", 473, 490), ("bunusevac", 550, 567),
            ("tesoviste", 583, None), ("prvonek", 603, 617), ("lepcince", 636, None),
            ("barelic", 662, 679), ("mostanica", 700, 717)]),
        ("saturday", (211.95, 392.03), 760, [
            ("banja", 71, 89), ("tibuzde", 127, 145), ("cukovac", 183, 201),
            ("mijovce", 239, 257), ("vrtogos", 276, 294), ("feja", 332, 350),
            ("zapsko", 388, 406), ("trebesinje", 443, 461),
            ("bustranje", 518, 536), ("sobina", 555, 573),
            ("tesoviste", 611, 629), ("lepcince", 648, 666),
            ("prvonek", 685, None), ("barelic", 704, 722), ("mostanica", 741, None)]),
        ("saturday", (202.72, 389.04), 735, [
            ("beograd", 96, 112), ("kamenica-beograd", 156, 175),
            ("novi-sad", 193, 212), ("nis", 230, 249), ("kamenica", 285, 304),
            ("bor", 322, 341), ("kragujevac", 359, 378), ("radovnica", 397, 416),
            ("trgoviste-sajince", 434, 453), ("bujanovac", 471, 490),
            ("han", 527, 546), ("surdulica", 564, 583),
            ("surdulica-express", 601, 620), ("prohor", 638, 657), ("spancevac", 687, 706)]),
    ],
}


def page_characters(page):
    chars = []
    for block in page.get_text("rawdict")["blocks"]:
        for line in block.get("lines", []):
            for span in line["spans"]:
                word_x = None
                previous = " "
                for char in span["chars"]:
                    if previous.isspace() and not char["c"].isspace():
                        word_x = char["bbox"][0]
                    chars.append({"text": char["c"], "bbox": list(char["bbox"]),
                                  "baseline": char["origin"][1],
                                  "column_x": word_x if word_x is not None else char["bbox"][0]})
                    previous = char["c"]
    return chars


def spatial_text(chars):
    """Reconstruct wrapped cells by baseline, not PDF object or reading order."""
    lines = []
    for char in sorted(chars, key=lambda c: (c["baseline"], c["bbox"][0])):
        if not lines or abs(lines[-1][0] - char["baseline"]) > 1:
            lines.append((char["baseline"], []))
        lines[-1][1].append(char)
    text = ""
    positions = []
    for _, line in lines:
        if text:
            text += "\n"
            positions.append(None)
        previous = None
        for char in sorted(line, key=lambda c: c["bbox"][0]):
            if previous and char["bbox"][0] - previous["bbox"][2] > 1.1:
                text += " "
                positions.append(None)
            text += char["text"]
            positions.extend([char["bbox"]] * len(char["text"]))
            previous = char
    return text, positions


def bbox_union(boxes):
    boxes = [b for b in boxes if b is not None]
    return [round(min(b[0] for b in boxes), 3), round(min(b[1] for b in boxes), 3),
            round(max(b[2] for b in boxes), 3), round(max(b[3] for b in boxes), 3)]


def extract_cells(source_dir):
    import pymupdf

    cells, manifests, pages = [], [], []
    for source, spec in SOURCES.items():
        path = source_dir / spec["filename"]
        data = path.read_bytes()
        if len(data) != spec["bytes"] or hashlib.sha256(data).hexdigest() != spec["sha256"]:
            raise ValueError(f"Unreviewed source fingerprint: {path}")
        manifests.append({"id": source, **spec, "acquired_at": None,
                          "acquisition": "Previously saved local snapshot; download time unknown",
                          "effective_date": None})
        with pymupdf.open(path) as document:
            if len(document) != spec["pages"]:
                raise ValueError(f"Unexpected page count: {path}")
            for page_index, (page, layout) in enumerate(zip(document, LAYOUTS[source]), 1):
                day, (left, split), bottom, rows = layout
                chars = page_characters(page)
                diagnostic = len(TIME.findall(page.get_text()))
                if diagnostic != spec["diagnostic_time_counts"][page_index - 1]:
                    raise ValueError(f"Time-token audit changed: {source} page {page_index}")
                accounted = []
                for row_index, (route, top, body) in enumerate(rows):
                    end = rows[row_index + 1][1] if row_index + 1 < len(rows) else bottom
                    in_row = [c for c in chars if top <= (c["bbox"][1] + c["bbox"][3]) / 2 < end]
                    label, _ = spatial_text([c for c in in_row if c["column_x"] < left])
                    shared, _ = spatial_text([
                        c for c in in_row if c["column_x"] >= left
                        and (body is None or (c["bbox"][1] + c["bbox"][3]) / 2 >= body)])
                    shared_folded = " ".join(folded(shared).split())
                    shared_status = not TIME_LIKE.search(shared) and (
                        "ne saobraca" in shared_folded or "saobraca subotom" in shared_folded)
                    for direction in ("forward", "reverse"):
                        x0, x1 = (left, split) if direction == "forward" else (split, page.rect.width)
                        column = [c for c in in_row if x0 <= c["column_x"] < x1]
                        header = [c for c in column if body is not None and
                                  (c["bbox"][1] + c["bbox"][3]) / 2 < body]
                        content = [c for c in column if c not in header]
                        raw, positions = spatial_text(content)
                        if shared_status:
                            raw = shared
                        heading, _ = spatial_text(header)
                        cell_id = f"{source}-p{page_index}-{route}-{direction}"
                        tokens = []
                        for index, match in enumerate(TIME_LIKE.finditer(raw)):
                            tokens.append({"id": f"{cell_id}-t{index + 1}",
                                           "raw": match.group(), "offset": match.start(),
                                           "bbox": bbox_union(positions[match.start():match.end()])})
                        accounted.extend(t["id"] for t in tokens)
                        cells.append({
                            "id": cell_id, "source_id": source, "page": page_index,
                            "route_id": route, "service_id": day, "direction": direction,
                            "bbox": [round(x0, 3), top, round(x1, 3), end],
                            "source_route_label": label, "source_endpoint_header": heading,
                            "raw": raw, "tokens": tokens,
                            "shared_status_cell": bool(shared_status),
                        })
                # Check the whole page independently, including labels, headers and margins.
                whole, _ = spatial_text(chars)
                spatial_count = len(TIME_LIKE.findall(whole))
                if len(accounted) != spatial_count:
                    raise ValueError(f"Unassigned time-like content: {source} page {page_index}: "
                                     f"{len(accounted)} assigned / {spatial_count} spatial occurrences")
                pages.append({"source_id": source, "page": page_index, "service_id": day,
                              "diagnostic_occurrences": diagnostic,
                              "spatial_occurrences": spatial_count,
                              "assigned_occurrences": len(accounted),
                              "diagnostic_difference": spatial_count - diagnostic})
    return cells, manifests, pages, pymupdf.VersionBind


def parse_cell(raw):
    """Return one event per printed time, or hold the entire malformed time cell."""
    matches = list(TIME_LIKE.finditer(raw))
    if not matches:
        if ":" in raw or any(c.isdigit() for c in raw):
            return [], "malformed_cell"
        return [], None
    residue = TIME_LIKE.sub("", raw)
    # Dates in notes are allowed; digits/colons outside parentheses are not.
    outside = re.sub(r"\([^)]*\)", "", residue)
    if re.sub(r"[\s;,./]", "", outside) or raw.count("(") != raw.count(")"):
        return [], "malformed_cell"
    events = []
    for i, match in enumerate(matches):
        try:
            time, seconds = clock(match.group())
        except ValueError:
            return [], "malformed_cell"
        tail = raw[match.end():matches[i + 1].start() if i + 1 < len(matches) else len(raw)]
        notes = re.findall(r"\(([^)]*)\)", tail)
        # A time printed inside parentheses, e.g. (22:30 Yumco), is still evidence.
        open_at = raw.rfind("(", 0, match.start())
        close_at = raw.rfind(")", 0, match.start())
        if open_at > close_at:
            end = raw.find(")", match.end())
            notes.append(raw[match.end():end].strip())
        events.append({"departure_time": time, "service_day_seconds": seconds,
                       "raw_note": " ".join(notes).strip(), "token_index": i})
    return events, None


def place_id(name):
    return stable_id("place", name)


MAIN = "station-vranje-main"
SUBURBAN = "station-vranje-beogradska"


def endpoints(route_key, direction):
    category, names = ROUTES[route_key]
    start, end = names[0], names[-1]
    if route_key == "trebesinje":
        end = "Trebešinje"  # The direction heading, not an invented Nastavce departure.
    if direction == "reverse":
        start, end = end, start
    ids = []
    policies = []
    for name in (start, end):
        if name == "Vranje":
            ids.append(SUBURBAN if category == "suburban" else MAIN)
            policies.append("user_confirmed_category_default")
        else:
            ids.append(place_id(name))
            policies.append("pdf_named_endpoint")
    return ids, policies


def geographic_variant(record):
    note = " ".join(folded(record["raw_note"]).split())
    route = record["route_id"]
    direction = record["direction"]
    changes = {}
    if route == "trgoviste-sajince" and direction == "forward":
        record["candidate_destination_ids"] = [place_id("Trgovište"), place_id("Šajince")]
        return changes, "geographic_interpretation"
    if route in ("sajince", "trgoviste-sajince") and any(x in note for x in ("yumco", "simpo")):
        return changes, None
    if "veza" in note or (route == "sobina" and any(x in note for x in ("yumco", "mec"))):
        return changes, "geographic_interpretation"
    if route == "radovnica" and "zbevac" in note:
        return changes, "geographic_interpretation"
    target = None
    for fragment, name in (("klis", "Klisurica"), ("korb", "Korbevac"),
                           ("iz kor", "Korbevac"), ("tib", "Tibužde"),
                           ("klenik", "Klenike"), ("surdulic", "Surdulica")):
        if fragment in note:
            target = place_id(name)
            break
    if route == "trgoviste-sajince" and direction == "reverse":
        if "trgoviste" in note:
            target = place_id("Trgovište")
        elif "sajince" in note:
            target = place_id("Šajince")
        else:
            return changes, "geographic_interpretation"
    if route == "surdulica" and direction == "reverse" and "vl. han" in note:
        target = place_id("Vladičin Han")
    if target:
        field = "destination_id" if direction == "forward" else "origin_id"
        changes[field] = target
    if "samo sa as" in note:
        changes["origin_id"] = MAIN
    return changes, None


def issue(kind, cells, candidates, reason):
    references = sorted({c["id"] for c in cells})
    candidate_ids = sorted(c["id"] for c in candidates)
    return {"id": stable_id("issue", kind, references, candidate_ids), "type": kind,
            "status": "unresolved", "cell_ids": references, "candidates": candidates,
            "affected_record_ids": candidate_ids, "reason": reason,
            "candidate_interpretations": (
                ["Select the applicable printed seasonal alternative; exclude other times"]
                if kind == "seasonal_alternatives" else
                ["One physical bus listed more than once", "Separate physical buses"]
                if kind == "suspected_overlap" else
                ["Correct the source transcription or geographic endpoints", "Exclude this evidence"]),
            "resolution": None}


def deduplicate(records):
    unique = {}
    merged = 0
    for record in records:
        key = tuple(record[k] for k in ("route_id", "direction", "service_id", "origin_id",
                                        "destination_id", "departure_time"))
        key += (" ".join(folded(record["raw_note"]).split()),)
        if key in unique:
            unique[key]["provenance"].extend(record["provenance"])
            merged += 1
        else:
            unique[key] = record
    return list(unique.values()), merged


CORRIDORS = [
    {"beograd", "novi-sad", "nis", "kragujevac"},
    {"han", "surdulica", "surdulica-express"},
    {"tibuzde", "trebesinje"},
]


def overlap_groups(records):
    groups = []
    for corridor in CORRIDORS:
        buckets = defaultdict(list)
        for record in records:
            if record["route_id"] in corridor:
                buckets[(record["service_id"], record["origin_id"],
                         record["departure_time"])].append(record)
        groups.extend(group for group in buckets.values()
                      if len({r["route_id"] for r in group}) > 1)
    return groups


def normalize(cells):
    records, issues = [], []
    for cell in cells:
        events, error = parse_cell(cell["raw"])
        cell["disposition"] = "blank_unknown"
        if error:
            cell["disposition"] = "unresolved_content"
            issues.append(issue(error, [cell], [], "Corrupted or unclassified time-like content; no repair by guessing"))
            continue
        if not events:
            raw = " ".join(folded(cell["raw"]).split())
            if "ne saobraca" in raw or raw == "/":
                cell["disposition"] = "explicit_non_operation"
            elif "saobraca subotom" in raw:
                cell["disposition"] = "operates_other_days"
            elif raw:
                cell["disposition"] = "unresolved_content"
                issues.append(issue("unclassified_content", [cell], [], "Non-empty time cell is not a recognized status"))
            continue
        cell["disposition"] = "time_evidence"
        seasonal = []
        for event in events:
            origin_dest, policies = endpoints(cell["route_id"], cell["direction"])
            token = cell["tokens"][event.pop("token_index")]
            record = {
                "id": stable_id("departure", token["id"]),
                "route_id": cell["route_id"], "direction": cell["direction"],
                "pattern_id": stable_id("pattern", cell["route_id"], cell["service_id"], cell["direction"]),
                "service_id": cell["service_id"], "origin_id": origin_dest[0],
                "destination_id": origin_dest[1], "endpoint_provenance": policies,
                **event, "arrival_time": None, "physical_trip_id": None,
                "simplifications": [], "geographic_overrides": {},
                "provenance": [{"cell_id": cell["id"], "token_id": token["id"],
                                "source_id": cell["source_id"], "page": cell["page"],
                                "direction_column": cell["direction"], "bbox": token["bbox"],
                                "original_text": cell["raw"]}],
            }
            note = " ".join(folded(record["raw_note"]).split())
            record["geographic_condition"] = "on_request" if "po potrebi" in note else None
            changes, geographic_error = geographic_variant(record)
            record.update(changes)
            record["geographic_overrides"] = changes
            if changes:
                record["endpoint_provenance"] = ["pdf_geographic_variant" if key in changes else policy
                                                 for key, policy in zip(
                                                     ("origin_id", "destination_id"), policies)]
            label = " ".join(folded(cell["source_route_label"]).split())
            if "sk" in note or "saobraca kad radi" in label:
                record["simplifications"].append("Operating restriction relaxed within this day pattern")
            if cell["route_id"] in ("sajince", "trgoviste-sajince") and any(x in note for x in ("yumco", "simpo")):
                record["simplifications"].append("Factory work calendar relaxed within this day pattern")
            if SEASON.search(record["raw_note"]):
                seasonal.append(record)
            elif geographic_error:
                issues.append(issue(geographic_error, [cell], [record],
                                    "Connection, factory extension, bare place note or composite terminal heading does not unambiguously specify endpoints"))
            else:
                records.append(record)
        if len({r["departure_time"] for r in seasonal}) > 1:
            issues.append(issue("seasonal_alternatives", [cell], seasonal,
                                "Distinct seasonal times require manual selection"))
        else:
            for record in seasonal:
                record["simplifications"].append("Seasonal restriction relaxed within this day pattern")
            records.extend(seasonal)
    records, merged = deduplicate(records)
    if cells and cells[0]["source_id"] == "primary":
        held_ids = set()
        by_cell = {c["id"]: c for c in cells}
        for group in overlap_groups(records):
            refs = [by_cell[p["cell_id"]] for r in group for p in r["provenance"]]
            issues.append(issue("suspected_overlap", refs, group,
                                "Shared departure time on a named corridor; physical trip identity unknown"))
            held_ids.update(r["id"] for r in group)
        records = [r for r in records if r["id"] not in held_ids]
    return records, issues, merged


def apply_decisions(records, issues, decisions):
    if decisions is None:
        return
    if decisions.get("source_fingerprints") != FINGERPRINTS:
        raise ValueError("Review decisions have different source fingerprints")
    by_id = {i["id"]: i for i in issues}
    seen = set()
    for decision in decisions.get("decisions", []):
        ident = decision["issue_id"]
        if ident not in by_id or ident in seen:
            raise ValueError(f"Stale, unknown or duplicate review decision: {ident}")
        seen.add(ident)
        target = by_id[ident]
        if not decision.get("reason", "").strip():
            raise ValueError(f"Review decision requires a reason: {ident}")
        action = decision.get("action")
        if action not in ("select", "exclude"):
            raise ValueError(f"Invalid review action: {action}")
        selected = decision.get("selected_record_ids", [])
        candidates = {c["id"]: c for c in target["candidates"]}
        if (len(selected) != len(set(selected)) or set(selected) - candidates.keys()
                or (action == "exclude" and selected) or (action == "select" and not selected)):
            raise ValueError(f"Invalid selected candidates: {ident}")
        corrections = decision.get("corrections", {})
        if set(corrections) - set(selected):
            raise ValueError(f"Corrections must target selected candidates: {ident}")
        for selected_id in selected:
            record = json.loads(json.dumps(candidates[selected_id]))
            patch = corrections.get(selected_id, {})
            if set(patch) - {"departure_time", "origin_id", "destination_id"}:
                raise ValueError(f"Unsupported correction fields: {ident}")
            record.update(patch)
            record["departure_time"], record["service_day_seconds"] = clock(record["departure_time"])
            record["review_resolution_id"] = ident
            record["manual_corrections"] = patch
            records.append(record)
        target["status"] = "resolved"
        target["resolution"] = {**decision, "discarded_record_ids": sorted(set(candidates) - set(selected))}


def compare_cells(cells):
    indexed = defaultdict(dict)
    for cell in cells:
        indexed[(cell["route_id"], cell["service_id"], cell["direction"])][cell["source_id"]] = cell
    differences = []
    for (route, day, direction), pair in sorted(indexed.items()):
        primary, older = pair.get("primary"), pair.get("comparison")
        if primary and older and primary["raw"] == older["raw"] and primary["source_route_label"] == older["source_route_label"]:
            continue
        counters = []
        for cell in (primary, older):
            counter = Counter()
            for token in cell["tokens"] if cell else []:
                try:
                    counter[clock(token["raw"])[0]] += 1
                except ValueError:
                    continue  # Malformed cells are separately held with all original evidence.
            counters.append(counter)
        a, b = counters
        if primary is None:
            kind = "comparison_only_route"
        elif older is None:
            kind = "primary_only_route"
        elif a != b:
            kind = "changed_times"
        elif primary["raw"] != older["raw"]:
            kind = "changed_notes_or_formatting"
        else:
            kind = "changed_route_label"
        differences.append({
            "id": stable_id("difference", route, day, direction), "type": kind,
            "route_id": route, "service_id": day, "direction": direction,
            "primary_cell_id": primary["id"] if primary else None,
            "comparison_cell_id": older["id"] if older else None,
            "primary_only_times": list((a - b).elements()), "comparison_only_times": list((b - a).elements()),
            "policy": "Primary authoritative; comparison never adds departures",
            "primary_text": primary["raw"] if primary else None,
            "comparison_text": older["raw"] if older else None,
            "primary_route_label": primary["source_route_label"] if primary else None,
            "comparison_route_label": older["source_route_label"] if older else None,
        })
    return differences


def catalogs(cells):
    names = {name for _, route in ROUTES.values() for name in route}
    names.update(["Klisurica", "Korbevac", "Žbevac"])
    places = [{"id": place_id(name), "name": name, "original_name": name,
               "kind": "station" if name in ("AS Vranje", "Železnička stanica Vranje") else "named_place",
               "aliases": ALIASES.get(name, []), "coordinates": None} for name in sorted(names)]
    places = [p for p in places if p["id"] != place_id("AS Vranje")]
    places.extend([
        {"id": MAIN, "name": "Vranje — glavna autobuska stanica", "kind": "station",
         "settlement_id": place_id("Vranje"), "aliases": ["AS", "AS Vranje"], "coordinates": None,
         "provenance": "User confirmed generic intercity Vranje means the main bus station"},
        {"id": SUBURBAN, "name": "Vranje — stanica u Beogradskoj ulici", "kind": "station",
         "settlement_id": place_id("Vranje"), "aliases": [], "coordinates": None,
         "provenance": "User confirmed generic suburban Vranje means Beogradska Street station beside the parking lot"},
    ])
    routes = []
    for key in sorted({c["route_id"] for c in cells}):
        category, stops = ROUTES[key]
        refs = [c for c in cells if c["route_id"] == key]
        routes.append({
            "id": key, "category": category, "name": " — ".join(stops),
            "source_names": sorted({c["source_route_label"] for c in refs}),
            "source_ids": sorted({c["source_id"] for c in refs}),
            "ordered_named_places": [MAIN if n == "AS Vranje" else place_id(n) for n in stops],
            "waypoint_times": None, "parent_route_id": key,
            "variant": ("express" if key.endswith("express") else "old_road" if key == "han"
                        else "II" if key == "tibuzde" else None),
            "cell_ids": [c["id"] for c in refs],
        })
    return sorted(places, key=lambda p: p["id"]), routes


def patterns_for(cells, records, issues):
    candidates = records + [r for issue in issues for r in issue["candidates"]]
    patterns = []
    for cell in cells:
        nominal_endpoints, endpoint_policies = endpoints(cell["route_id"], cell["direction"])
        group = [r for r in candidates if r["pattern_id"] == stable_id(
            "pattern", cell["route_id"], cell["service_id"], cell["direction"])]
        patterns.append({
            "id": stable_id("pattern", cell["route_id"], cell["service_id"], cell["direction"]),
            "route_id": cell["route_id"], "service_id": cell["service_id"],
            "direction": cell["direction"], "source_cell_id": cell["id"],
            "source_id": cell["source_id"],
            "nominal_origin_id": nominal_endpoints[0], "nominal_destination_id": nominal_endpoints[1],
            "endpoint_provenance": endpoint_policies,
            "source_endpoint_header": cell["source_endpoint_header"],
            "source_disposition": cell["disposition"],
            "raw_status": cell["raw"] if not cell["tokens"] else None,
            "raw_restrictions_and_notes": sorted({r["raw_note"] for r in group if r["raw_note"]}),
            "simplifications": sorted({s for r in group for s in r["simplifications"]}),
            "usable_departure_ids": [r["id"] for r in records if r["pattern_id"] == stable_id(
                "pattern", cell["route_id"], cell["service_id"], cell["direction"])],
        })
    return patterns


def validate(timetable, review):
    cells = {c["id"]: c for c in review["cells"]}
    tokens = {t["id"]: (c, t) for c in cells.values() for t in c["tokens"]}
    places = {p["id"] for p in timetable["places"]}
    routes = {r["id"] for r in timetable["routes"]}
    services = {s["id"] for s in timetable["services"]}
    patterns = {p["id"]: p for p in timetable["patterns"]}
    if len(cells) != len(review["cells"]) or len(tokens) != sum(len(c["tokens"]) for c in cells.values()):
        raise ValueError("Duplicate evidence IDs")
    issues = {i["id"]: i for i in review["issues"]}
    if len(issues) != len(review["issues"]):
        raise ValueError("Duplicate issue IDs")
    for item in list(issues.values()) + review["comparison_issues"]:
        if any(cid not in cells for cid in item["cell_ids"]):
            raise ValueError("Invalid issue evidence reference")
        for candidate in item["candidates"]:
            if candidate["route_id"] not in routes or candidate["service_id"] not in services:
                raise ValueError("Invalid candidate route/service")
            for ref in candidate["provenance"]:
                if ref["token_id"] not in tokens or ref["cell_id"] not in item["cell_ids"]:
                    raise ValueError("Invalid candidate evidence")
    unresolved = {c["id"] for i in issues.values() if i["status"] == "unresolved" for c in i["candidates"]}
    ids = set()
    for record in timetable["departures"]:
        if record["id"] in ids or record["id"] in unresolved:
            raise ValueError("Duplicate or unresolved departure leaked into usable data")
        ids.add(record["id"])
        if record["route_id"] not in routes or record["service_id"] not in services:
            raise ValueError("Invalid route/service reference")
        pattern = patterns.get(record["pattern_id"])
        if not pattern or any(record[key] != pattern[key] for key in ("route_id", "service_id", "direction")):
            raise ValueError("Invalid departure pattern reference")
        if record["origin_id"] not in places or record["destination_id"] not in places:
            raise ValueError("Invalid place/station reference")
        if clock(record["departure_time"]) != (record["departure_time"], record["service_day_seconds"]):
            raise ValueError("Inconsistent normalized clock")
        if not record["provenance"]:
            raise ValueError("Missing departure provenance")
        for ref in record["provenance"]:
            if ref["token_id"] not in tokens:
                raise ValueError("Invalid token reference")
            cell, token = tokens[ref["token_id"]]
            if (ref["cell_id"] != cell["id"] or cell["source_id"] != "primary"
                    or ref["source_id"] != cell["source_id"] or ref["page"] != cell["page"]
                    or ref["direction_column"] != cell["direction"] or ref["bbox"] != token["bbox"]
                    or ref["original_text"] != cell["raw"]
                    or record["route_id"] != cell["route_id"] or record["service_id"] != cell["service_id"]
                    or record["direction"] != cell["direction"]):
                raise ValueError("Invalid departure provenance")
            if "departure_time" not in record.get("manual_corrections", {}) and clock(token["raw"])[0] != record["departure_time"]:
                raise ValueError("Departure clock does not match evidence")
    for route in timetable["routes"]:
        if any(p not in places for p in route["ordered_named_places"]):
            raise ValueError("Invalid waypoint reference")
        if any(cid not in cells for cid in route["cell_ids"]):
            raise ValueError("Invalid route evidence reference")
    for pattern in patterns.values():
        if (pattern["source_cell_id"] not in cells or pattern["route_id"] not in routes
                or pattern["service_id"] not in services
                or pattern["nominal_origin_id"] not in places or pattern["nominal_destination_id"] not in places
                or any(ident not in ids for ident in pattern["usable_departure_ids"])):
            raise ValueError("Invalid pattern references")
    for cell in cells.values():
        for token in cell["tokens"]:
            if token.get("disposition") not in {"usable", "merged_duplicate", "held", "comparison_only", "excluded_by_review"}:
                raise ValueError(f"Unaccounted token: {token['id']}")
    for page in review["pages"]:
        actual = sum(len(c["tokens"]) for c in cells.values()
                     if c["source_id"] == page["source_id"] and c["page"] == page["page"])
        if actual != page["spatial_occurrences"] or sum(page["dispositions"].values()) != actual:
            raise ValueError("Page accounting mismatch")


def account(cells, records, issues, pages):
    usable = {}
    for record in records:
        for index, ref in enumerate(record["provenance"]):
            usable[ref["token_id"]] = ("usable" if index == 0 else "merged_duplicate", record["id"])
    held_cells = {cid for i in issues if i["status"] == "unresolved" for cid in i["cell_ids"]
                  if not i["candidates"]}
    held = {p["token_id"] for i in issues if i["status"] == "unresolved"
            for c in i["candidates"] for p in c["provenance"]}
    excluded = {p["token_id"] for i in issues if i["status"] == "resolved"
                for c in i["candidates"] for p in c["provenance"] if p["token_id"] not in usable}
    for cell in cells:
        for token in cell["tokens"]:
            if cell["source_id"] == "comparison":
                token["disposition"] = "comparison_only"
            elif token["id"] in usable:
                token["disposition"], token["departure_id"] = usable[token["id"]]
            elif token["id"] in held or cell["id"] in held_cells:
                token["disposition"] = "held"
            elif token["id"] in excluded:
                token["disposition"] = "excluded_by_review"
            else:
                raise ValueError(f"Lost primary occurrence: {token['id']}")
        if cell["tokens"]:
            cell["token_dispositions"] = dict(sorted(Counter(t["disposition"] for t in cell["tokens"]).items()))
    for page in pages:
        page["dispositions"] = dict(sorted(Counter(
            t["disposition"] for c in cells if c["source_id"] == page["source_id"] and c["page"] == page["page"]
            for t in c["tokens"]).items()))


def summarize(timetable, review):
    records = timetable["departures"]
    categories = {r["id"]: r["category"] for r in timetable["routes"]}
    counts = {}
    for category in ("regional", "suburban", "city", "connecting"):
        group = [r for r in records if categories[r["route_id"]] == category]
        counts[category] = {"usable_routes": len({r["route_id"] for r in group}),
                            "departures": len(group),
                            "destinations": len({r["destination_id"] for r in group})}
    return {
        "catalog_routes": len(timetable["routes"]),
        "primary_catalog_routes": sum("primary" in r["source_ids"] for r in timetable["routes"]),
        "usable_routes": len({r["route_id"] for r in records}), "usable_departures": len(records),
        "distinct_destinations": len({r["destination_id"] for r in records}),
        "by_category": counts,
        "by_service": dict(sorted(Counter(r["service_id"] for r in records).items())),
        "by_direction": dict(sorted(Counter(r["direction"] for r in records).items())),
        "simplified_departures": sum(bool(r["simplifications"]) for r in records),
        "unresolved_primary_issues": dict(sorted(Counter(i["type"] for i in review["issues"]
                                                   if i["status"] == "unresolved").items())),
        "held_primary_occurrences": sum(t["disposition"] == "held" for c in review["cells"] for t in c["tokens"]),
        "comparison_issues": len(review["comparison_issues"]),
        "source_differences": len(review["source_differences"]),
    }


def build(source_dir, decisions=None):
    cells, manifests, pages, parser_version = extract_cells(source_dir)
    primary = [c for c in cells if c["source_id"] == "primary"]
    older = [c for c in cells if c["source_id"] == "comparison"]
    records, issues, merged = normalize(primary)
    _, older_issues, _ = normalize(older)
    apply_decisions(records, issues, decisions)
    records.sort(key=lambda r: (r["route_id"], r["service_id"], r["direction"], r["departure_time"], r["id"]))
    places, routes = catalogs(cells)
    primary_keys = {(c["route_id"], c["service_id"], c["direction"]) for c in primary}
    catalog_cells = primary + [c for c in older if (
        c["route_id"], c["service_id"], c["direction"]) not in primary_keys]
    timetable = {
        "schema_version": 1, "extractor_version": VERSION, "pdf_parser": {"name": "PyMuPDF", "version": parser_version},
        "timezone": "Europe/Belgrade", "status": "approximate_partial_review_required",
        "effective_date": None, "sources": manifests,
        "policy": {
            "primary_source": "primary", "comparison_additions": False,
            "calendar": "weekday / Saturday / Sunday only; uncertain work/school/season conditions relaxed, except conflicting seasonal times",
            "unresolved_departures": "Held in review.json, never usable until explicit selection/correction",
            "arrivals_coordinates_geometry": "Unknown; not inferred",
            "physical_trips": "Route listings are not physical bus identities; suspected corridor overlaps held",
        },
        "places": places, "routes": routes, "patterns": patterns_for(catalog_cells, records, issues),
        "services": [
            {"id": "weekday", "days": ["monday", "tuesday", "wednesday", "thursday", "friday"], "valid_from": None, "valid_until": None},
            {"id": "saturday", "days": ["saturday"], "valid_from": None, "valid_until": None},
            {"id": "sunday", "days": ["sunday"], "valid_from": None, "valid_until": None},
        ],
        "departures": records,
    }
    review = {
        "schema_version": 1, "extractor_version": VERSION, "source_fingerprints": FINGERPRINTS,
        "decisions": decisions.get("decisions", []) if decisions else [],
        "issues": sorted(issues, key=lambda i: i["id"]),
        "comparison_issues": sorted(older_issues, key=lambda i: i["id"]),
        "source_differences": compare_cells(cells), "exact_duplicates_merged": merged,
        "cells": cells, "pages": pages,
    }
    account(cells, records, issues, pages)
    validate(timetable, review)
    review["summary"] = summarize(timetable, review)
    generation = stable_id("snapshot", timetable, review)
    timetable["snapshot_id"] = review["snapshot_id"] = generation
    return timetable, review


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def readable_report(timetable, review):
    def text(value):
        return " ".join(str(value or "—").split()).replace("|", "&#124;")

    summary = review["summary"]
    lines = [
        "# Vranje — extraction report", "",
        f"Snapshot `{timetable['snapshot_id']}`; extractor {VERSION}; PyMuPDF {timetable['pdf_parser']['version']}.",
        "",
        "**Partial, simplified timetable, not a current passenger travel guide or a GTFS feed.**",
        "Primary effective/publication date unknown. Comparison printed 14 August 2023.",
        "All counts refer to route listings per service-day pattern, not unique physical buses.", "",
        f"Usable: **{summary['usable_departures']} departures**, **{summary['usable_routes']} routes**, "
        f"**{summary['distinct_destinations']} destination IDs** (stations and settlements are distinct).",
        f"Catalog: {summary['catalog_routes']} routes, {summary['primary_catalog_routes']} in primary. "
        f"Held primary occurrences: {summary['held_primary_occurrences']}.", "",
        "| Category | Usable routes | Departures | Destination IDs |",
        "|---|---:|---:|---:|",
    ]
    for category, counts in summary["by_category"].items():
        lines.append(f"| {category} | {counts['usable_routes']} | {counts['departures']} | {counts['destinations']} |")
    lines += ["", f"By service: `{json.dumps(summary['by_service'], sort_keys=True)}`.",
              f"By direction: `{json.dumps(summary['by_direction'], sort_keys=True)}`.",
              f"Simplified usable departures: {summary['simplified_departures']}.", "",
              "## Occurrence accounting", "",
              "| Source/page | Initial bounded tokens | Spatial substrings | Usable | Duplicate evidence | Held | Excluded by review | Comparison only |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for page in review["pages"]:
        c = page["dispositions"]
        lines.append(f"| {page['source_id']}/{page['page']} | {page['diagnostic_occurrences']} | "
                     f"{page['spatial_occurrences']} | {c.get('usable', 0)} | {c.get('merged_duplicate', 0)} | "
                     f"{c.get('held', 0)} | {c.get('excluded_by_review', 0)} | {c.get('comparison_only', 0)} |")
    lines += [
        "", "The primary's 695 occurrences are fully assigned. Repeated Sunday Radovnica 11:30 "
        "is one departure with two references. The older PDF has 683 bounded time tokens, but 685 "
        "time-like substrings: two extra partial matches in its corrupted weekday Buštranje cell. "
        "They are accounted for as comparison-only evidence, never repaired into departures.",
        "", "## Primary review queue", "",
        "All unresolved candidates below are excluded from timetable.json. Evidence IDs resolve "
        "to raw text and page/column bounding boxes in review.json. Resolved decisions retain discarded alternatives.", "",
        "| Issue ID | Type/status | Source cells | Candidate time and note | Resolution |",
        "|---|---|---|---|---|",
    ]
    for item in review["issues"]:
        candidates = "; ".join(f"{r['route_id']} {r['departure_time']} ({r['raw_note']})" for r in item["candidates"])
        resolution = json.dumps(item["resolution"], ensure_ascii=False, sort_keys=True) if item["resolution"] else None
        lines.append(f"| {item['id']} | {item['type']} / {item['status']} | "
                     f"{text(', '.join(item['cell_ids']))} | {text(candidates or item['reason'])} | {text(resolution)} |")
    lines += ["", "## Comparison extraction issues (never usable)", "",
              "| Issue ID | Type | Source cells |",
              "|---|---|---|"]
    for item in review["comparison_issues"]:
        lines.append(f"| {item['id']} | {item['type']} | {text(', '.join(item['cell_ids']))} |")
    lines += ["", "## Source differences", "",
              "Aligned by route, day and direction, not page order. Differences in notes/formatting "
              "and route labels are retained even where clock sets agree. Primary always wins; "
              "comparison-only Bor remains a catalog entry, never an added departure.", "",
              "| Route / day / column | Difference | Primary text | Older text |",
              "|---|---|---|---|"]
    for diff in review["source_differences"]:
        lines.append(f"| {diff['route_id']} / {diff['service_id']} / {diff['direction']} | "
                     f"{diff['type']} | {text(diff['primary_text'])} | {text(diff['comparison_text'])} |")
    lines += ["", "## Empty and non-operating cells", "",
              "A blank is unknown, not an assertion of no operation. Shared status cells are repeated "
              "for both direction patterns without duplicating time occurrences.", "",
              "| Source cell | Disposition | Original status |",
              "|---|---|---|"]
    for cell in review["cells"]:
        if not cell["tokens"]:
            lines.append(f"| {cell['id']} | {cell['disposition']} | {text(cell['raw'])} |")
    return ("\n".join(lines) + "\n").encode("utf-8")


def write_outputs(output_dir, timetable, review):
    """Validate and stage both files before replacing either; roll back I/O failures."""
    validate(timetable, review)
    output_dir.mkdir(parents=True, exist_ok=True)
    staged, previous, replaced = {}, {}, []
    try:
        outputs = {"timetable.json": encode(timetable), "review.json": encode(review),
                   "report.md": readable_report(timetable, review)}
        for name, value in outputs.items():
            path = output_dir / name
            previous[path] = path.read_bytes() if path.exists() else None
            with tempfile.NamedTemporaryFile(dir=output_dir, prefix=".vranje-", delete=False) as handle:
                staged[path] = Path(handle.name)
                handle.write(value)
                handle.flush()
                os.fsync(handle.fileno())
        for path, temporary in staged.items():
            os.replace(temporary, path)
            replaced.append(path)
    except OSError:
        for path in reversed(replaced):
            if previous[path] is None:
                path.unlink()
            else:
                # Keep the original in a recovery file even if rollback itself fails.
                with tempfile.NamedTemporaryFile(dir=output_dir, prefix=".vranje-recovery-", delete=False) as handle:
                    handle.write(previous[path])
                    recovery = Path(handle.name)
                os.replace(recovery, path)
        raise
    finally:
        for temporary in staged.values():
            temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, default=ROOT / "build" / "vranje-timetable" / "sources")
    parser.add_argument("--output", type=Path, default=ROOT / "timetables" / "vranje")
    parser.add_argument("--decisions", type=Path, help="Existing review.json with explicit decisions")
    args = parser.parse_args(argv)
    try:
        decisions = json.loads(args.decisions.read_text(encoding="utf-8")) if args.decisions else None
        timetable, review = build(args.sources, decisions)
        write_outputs(args.output, timetable, review)
    except (OSError, ValueError, KeyError, ImportError) as error:
        print(f"Vranje extraction failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(review["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
