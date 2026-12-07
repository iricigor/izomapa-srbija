# Vranje — extraction report

Snapshot `snapshot-1133700e45f971e6`; extractor 1.0.0; PyMuPDF 2.2.

**Partial, simplified timetable, not a current passenger travel guide or a GTFS feed.**
Primary effective/publication date unknown. Comparison printed 14 August 2023.
All counts refer to route listings per service-day pattern, not unique physical buses.

Usable: **614 departures**, **31 routes**, **33 destination IDs** (stations and settlements are distinct).
Catalog: 35 routes, 34 in primary. Held primary occurrences: 80.

| Category | Usable routes | Departures | Destination IDs |
|---|---:|---:|---:|
| regional | 12 | 213 | 11 |
| suburban | 14 | 351 | 17 |
| city | 2 | 40 | 4 |
| connecting | 3 | 10 | 4 |

By service: `{"saturday": 219, "sunday": 101, "weekday": 294}`.
By direction: `{"forward": 285, "reverse": 329}`.
Simplified usable departures: 6.

## Occurrence accounting

| Source/page | Initial bounded tokens | Spatial substrings | Usable | Duplicate evidence | Held | Excluded by review | Comparison only |
|---|---:|---:|---:|---:|---:|---:|---:|
| primary/1 | 131 | 131 | 110 | 0 | 21 | 0 | 0 |
| primary/2 | 195 | 195 | 184 | 0 | 11 | 0 | 0 |
| primary/3 | 88 | 88 | 72 | 0 | 16 | 0 | 0 |
| primary/4 | 155 | 155 | 147 | 0 | 8 | 0 | 0 |
| primary/5 | 55 | 55 | 41 | 1 | 13 | 0 | 0 |
| primary/6 | 71 | 71 | 60 | 0 | 11 | 0 | 0 |
| comparison/1 | 64 | 64 | 0 | 0 | 0 | 0 | 64 |
| comparison/2 | 58 | 58 | 0 | 0 | 0 | 0 | 58 |
| comparison/3 | 137 | 137 | 0 | 0 | 0 | 0 | 137 |
| comparison/4 | 184 | 186 | 0 | 0 | 0 | 0 | 186 |
| comparison/5 | 153 | 153 | 0 | 0 | 0 | 0 | 153 |
| comparison/6 | 87 | 87 | 0 | 0 | 0 | 0 | 87 |

The primary's 695 occurrences are fully assigned. Repeated Sunday Radovnica 11:30 is one departure with two references. The older PDF has 683 bounded time tokens, but 685 time-like substrings: two extra partial matches in its corrupted weekday Buštranje cell. They are accounted for as comparison-only evidence, never repaired into departures.

## Primary review queue

All unresolved candidates below are excluded from timetable.json. Evidence IDs resolve to raw text and page/column bounding boxes in review.json. Resolved decisions retain discarded alternatives.

| Issue ID | Type/status | Source cells | Candidate time and note | Resolution |
|---|---|---|---|---|
| issue-065bc6dfedcbec22 | seasonal_alternatives / unresolved | primary-p3-radovnica-reverse | radovnica 17:00 (od 16.10 do 14.04); radovnica 19:45 (od 15.04 do 15.10) | — |
| issue-0a79dc6de11caabd | suspected_overlap / unresolved | primary-p2-tibuzde-forward, primary-p2-trebesinje-forward | tibuzde 09:00 (); trebesinje 09:00 () | — |
| issue-0eff15c2dc399497 | seasonal_alternatives / unresolved | primary-p2-feja-reverse | feja 16:30 (od 16.10 do 14.04.); feja 18:00 (od 15.04. do 15.10) | — |
| issue-15ad01e063e3ca66 | suspected_overlap / unresolved | primary-p5-beograd-forward, primary-p5-nis-forward | beograd 09:15 (); nis 09:15 () | — |
| issue-15e58958e3fd9b89 | suspected_overlap / unresolved | primary-p5-beograd-forward, primary-p5-nis-forward | beograd 06:15 (); nis 06:15 () | — |
| issue-1cd80c95b173c279 | suspected_overlap / unresolved | primary-p3-beograd-forward, primary-p3-nis-forward | beograd 06:15 (); nis 06:15 () | — |
| issue-2ca3abf1e2de3473 | geographic_interpretation / unresolved | primary-p2-sobina-reverse | sobina 22:15 (Yumco) | — |
| issue-3472f555a7afc84c | seasonal_alternatives / unresolved | primary-p6-feja-reverse | feja 16:30 (od 16.10. do 14.04.); feja 18:00 (15.04. do 15.10.) | — |
| issue-373af2972e8bfe9b | suspected_overlap / unresolved | primary-p2-tibuzde-forward, primary-p2-trebesinje-forward | tibuzde 14:30 (); trebesinje 14:30 () | — |
| issue-3bcd22f8df48efdd | suspected_overlap / unresolved | primary-p4-tibuzde-forward, primary-p4-trebesinje-forward | tibuzde 14:30 (); trebesinje 14:30 () | — |
| issue-435aedd258601efa | suspected_overlap / unresolved | primary-p1-han-forward, primary-p1-surdulica-forward | han 06:05 (); surdulica 06:05 () | — |
| issue-4c1a04cb41be4470 | suspected_overlap / unresolved | primary-p1-han-forward, primary-p1-surdulica-forward | han 19:30 (); surdulica 19:30 () | — |
| issue-4dacfb08440ef868 | geographic_interpretation / unresolved | primary-p2-bustranje-forward | bustranje 22:20 (Veza Radovnica) | — |
| issue-505d6c701b8f03ba | suspected_overlap / unresolved | primary-p4-tibuzde-forward, primary-p4-trebesinje-forward | tibuzde 15:35 (); trebesinje 15:35 () | — |
| issue-5639304d01fea90e | geographic_interpretation / unresolved | primary-p1-radovnica-forward | radovnica 22:20 (Žbevac) | — |
| issue-56f098ccc86df9d7 | suspected_overlap / unresolved | primary-p1-han-forward, primary-p1-surdulica-forward | han 14:20 (); surdulica 14:20 () | — |
| issue-5be7ccc3663e16f0 | suspected_overlap / unresolved | primary-p4-tibuzde-forward, primary-p4-trebesinje-forward | tibuzde 09:00 (); trebesinje 09:00 (Tibužde) | — |
| issue-62b6562f33c5d412 | seasonal_alternatives / unresolved | primary-p5-radovnica-reverse | radovnica 17:00 (od 15.10. do 15.04.); radovnica 19:45 (od 15.04. do 15.10.) | — |
| issue-6db29112f6728b0b | geographic_interpretation / unresolved | primary-p2-sobina-forward | sobina 22:15 (Yumco) | — |
| issue-6fb0814e4f3b6503 | seasonal_alternatives / unresolved | primary-p6-mijovce-reverse | mijovce 17:00 (od 15.10 do 25.03.); mijovce 20:00 (od 26.03. do 14.10.) | — |
| issue-6fd4e82db88ca15d | seasonal_alternatives / unresolved | primary-p6-barelic-forward | barelic 19:20 (od 15.04 do 15.10); barelic 16:15 (od 16.10. do 14.04.) | — |
| issue-73b0f0278af7fd3d | suspected_overlap / unresolved | primary-p3-beograd-forward, primary-p3-nis-forward, primary-p3-novi-sad-forward | beograd 23:00 (); novi-sad 23:00 (); nis 23:00 () | — |
| issue-77d4c2374a4db2bb | geographic_interpretation / unresolved | primary-p2-sobina-reverse | sobina 05:15 (Yumco) | — |
| issue-798daeb65f6b8042 | suspected_overlap / unresolved | primary-p1-surdulica-express-reverse, primary-p1-surdulica-reverse | surdulica 06:25 (); surdulica-express 06:25 () | — |
| issue-7b7cd5984df8d18a | suspected_overlap / unresolved | primary-p3-beograd-forward, primary-p3-nis-forward | beograd 09:15 (); nis 09:15 () | — |
| issue-7c32a7650491ca1c | seasonal_alternatives / unresolved | primary-p6-barelic-reverse | barelic 20:00 (od 15.04 do 15.10); barelic 17:00 (od 16.10. do 14.04.) | — |
| issue-7fb36a406c48529e | seasonal_alternatives / unresolved | primary-p4-feja-reverse | feja 16:30 (od 16.10. do 14.04); feja 18:00 (od 15.04. do 15.10) | — |
| issue-83630805252bd2f0 | seasonal_alternatives / unresolved | primary-p6-lepcince-reverse | lepcince 17:00 (od 16.10. do 14.04.); lepcince 19:00 (15.04. do 15.10.) | — |
| issue-85f87597a3e70399 | suspected_overlap / unresolved | primary-p5-beograd-forward, primary-p5-nis-forward | beograd 14:20 (); nis 14:20 () | — |
| issue-8743de5c1d672909 | geographic_interpretation / unresolved | primary-p3-spancevac-reverse | spancevac 14:30 (Veza za Spančevac) | — |
| issue-9b677db248d20dc6 | suspected_overlap / unresolved | primary-p5-beograd-forward, primary-p5-nis-forward, primary-p5-novi-sad-forward | beograd 23:00 (); novi-sad 23:00 (); nis 23:00 () | — |
| issue-9d2ac2f82440422a | geographic_interpretation / unresolved | primary-p2-sobina-forward | sobina 04:55 (Meč) | — |
| issue-a2b7b14540313bb7 | geographic_interpretation / unresolved | primary-p1-radovnica-reverse | radovnica 19:45 (Žbevac) | — |
| issue-a3bdffcc2d4a6ba5 | suspected_overlap / unresolved | primary-p1-beograd-forward, primary-p1-nis-forward, primary-p1-novi-sad-forward | beograd 23:00 (); novi-sad 23:00 (); nis 23:00 () | — |
| issue-a4d9d466b8bdd7d2 | suspected_overlap / unresolved | primary-p1-beograd-forward, primary-p1-nis-forward | beograd 09:15 (); nis 09:15 () | — |
| issue-a56b601a38dca209 | geographic_interpretation / unresolved | primary-p6-feja-forward | feja 14:15 (Veza Vr. Banja) | — |
| issue-aad147776455ec57 | suspected_overlap / unresolved | primary-p3-beograd-forward, primary-p3-nis-forward | beograd 14:20 (); nis 14:20 () | — |
| issue-b8144079f11a8679 | suspected_overlap / unresolved | primary-p5-kragujevac-forward, primary-p5-nis-forward | nis 05:30 (); kragujevac 05:30 () | — |
| issue-c17a3614f9764ba2 | suspected_overlap / unresolved | primary-p1-beograd-forward, primary-p1-nis-forward | beograd 14:20 (); nis 14:20 () | — |
| issue-d45282ebfe39bdc7 | suspected_overlap / unresolved | primary-p1-beograd-forward, primary-p1-nis-forward | beograd 06:15 (); nis 06:15 () | — |
| issue-df7049760b881d5c | geographic_interpretation / unresolved | primary-p3-trgoviste-sajince-forward | trgoviste-sajince 14:15 () | — |
| issue-e251d4412048b2c7 | suspected_overlap / unresolved | primary-p1-kragujevac-forward, primary-p1-nis-forward | nis 05:30 (); kragujevac 05:30 () | — |
| issue-e4aa2204fdf19bc9 | suspected_overlap / unresolved | primary-p3-kragujevac-forward, primary-p3-nis-forward | nis 05:30 (); kragujevac 05:30 () | — |
| issue-ecb1249b10eae654 | geographic_interpretation / unresolved | primary-p3-trgoviste-sajince-forward | trgoviste-sajince 04:45 () | — |

## Comparison extraction issues (never usable)

| Issue ID | Type | Source cells |
|---|---|---|
| issue-090275b0c6045022 | geographic_interpretation | comparison-p4-sobina-forward |
| issue-126c0c8d5817344c | geographic_interpretation | comparison-p3-radovnica-forward |
| issue-1491e82e2ef52df2 | geographic_interpretation | comparison-p6-trgoviste-sajince-forward |
| issue-2d89826505e7e68b | malformed_cell | comparison-p2-bujanovac-reverse |
| issue-347b7bd80e5bcf8c | geographic_interpretation | comparison-p1-feja-forward |
| issue-34bac9153fea57ed | geographic_interpretation | comparison-p4-sobina-reverse |
| issue-3e13a4a22db99542 | geographic_interpretation | comparison-p4-bustranje-forward |
| issue-5e9eabd62ca5270a | geographic_interpretation | comparison-p3-radovnica-reverse |
| issue-5f1b6628127e1197 | geographic_interpretation | comparison-p6-trgoviste-sajince-forward |
| issue-788266b80bf97860 | geographic_interpretation | comparison-p4-sobina-reverse |
| issue-85642e987676468a | seasonal_alternatives | comparison-p1-feja-reverse |
| issue-89087a4175421222 | malformed_cell | comparison-p4-bustranje-reverse |
| issue-ab4d3263906002b5 | seasonal_alternatives | comparison-p1-lepcince-reverse |
| issue-d72e82e6592cf8fb | geographic_interpretation | comparison-p4-sobina-forward |
| issue-efa334e438c16373 | geographic_interpretation | comparison-p4-sobina-reverse |
| issue-fbe55e7ec58daa1d | geographic_interpretation | comparison-p6-spancevac-reverse |

## Source differences

Aligned by route, day and direction, not page order. Differences in notes/formatting and route labels are retained even where clock sets agree. Primary always wins; comparison-only Bor remains a catalog entry, never an added departure.

| Route / day / column | Difference | Primary text | Older text |
|---|---|---|---|
| banja / saturday / forward | changed_times | 05:50; 07:20; 10:20; 12:30; 13:25; 14:15; 15:15; 19:00; 21:15; 22:15 | 05:50; 07:20; 10:20; 12:40; 13:25; 14:15; 15:15; 19:00; 21:15; 22:15 |
| banja / saturday / reverse | changed_notes_or_formatting | 05:00; 06:20; 09:00; 11:50; 13:05; 14:05; 14:45; 18:00; 21:15; 22:00 | 05:00; 06:20; 09:00; 11:50; 13:05; 14:05; 14:45; 18:00; 21:15; 22:00 |
| banja / weekday / forward | changed_times | 05:15; 05:50; 06:20; 07:20; 09:00; 10:20; 11:50 12:30; 13:25; 14:15; 15:15; 17:20; 19:00; 19:40 21:15; 22:15 | 05:15; 05:50; 06:20; 07:20; 10:20; 11:50 12:40; 13:25; 14:15; 15:15; 17:20; 19:00; 19:4011:50; 21:15; 22:15 |
| banja / weekday / reverse | changed_times | 05:00; 05:45; 06:20; 07:05; 09:00; 10:20 11:50; 12:30; 13:05; 14:05; 14:45; 16:30; 18:00; 20:30; 21:15; 22:00 | 05:00; 05:45; 06:20; 07:05; 09:00; 10:20 12:30; 13:05; 14:05; 14:45; 16:45; 18:00; 20:30; 21:15; 22:00 |
| banja-bresnica / sunday / forward | changed_times | 05:50; 07:20; 10:20; 12:30; 13:25; 14:15 15:15; 17:20; 19:00; 22:25 | 05:50; 07:20; 10:20; 12:40; 13:25; 14:15 15:15; 17:20; 19:00; 22:15 |
| banja-bresnica / sunday / reverse | changed_notes_or_formatting | 05:00; 06:20; 09:00; 11:50; 13:05; 14:05; 14:45;16:30; 18:00; 21:15 | 05:00; 06:20; 09:00; 11:50; 13:05; 14:05; 14:45;16:30; 18:00; 21:15 |
| barelic / saturday / forward | changed_route_label | 07:15 ; 12:30 | 07:15 ; 12:30 |
| barelic / saturday / reverse | changed_route_label | 08:15; 13:20 | 08:15; 13:20 |
| barelic / sunday / forward | changed_times | 07:15; 19:20 ( od 15.04 do 15.10 ) 16:15 ( od 16.10. do 14.04.) | Ne saobraća |
| barelic / sunday / reverse | changed_times | 08:15; 20:00 ( od 15.04 do 15.10 ) 17:00 ( od 16.10. do 14.04.) | Ne saobraća |
| barelic / weekday / forward | changed_notes_or_formatting | 07:15; 12:30 | 07:15; 12:30 |
| barelic / weekday / reverse | changed_times | 08:15; 13:20 | 08:00, 13:30 |
| beograd / saturday / forward | changed_notes_or_formatting | 06:15 ; 09:15; 13:00 (ekspres);17:00 ( ekspres ); 14:20; 23:00 | 06:15 ; 09:15; 13:00 (ekspres); 17:00 ( ekspres ); 14:20; 23:00 |
| beograd / saturday / reverse | changed_notes_or_formatting | 06:30; 13:00 (ekspres); 14:30; 14:45; 17:30 (ekspres); 18:20; | 06:30; 13:00 (ekspres); 14:30; 14:45; 17:30 (ekspres); 18:20; |
| beograd / weekday / forward | changed_notes_or_formatting | 05:00 (poslovni); 06:15 ; 09:15; 13:00 (ekspres); 14:20; 17:00 (ekspres) , 23:00 | 05:00 (poslovni); 06:15 ; 09:15; 13:00 (ekspres); 14:20; 17:00 ( ekspres ); 23:00 |
| beograd / weekday / reverse | changed_notes_or_formatting | 06:30; 13:00 (ekspres); 14:30; 14:45; 16:30 ( poslovni ) ; 17:30 (ekspres); 18:20; | 06:30; 13:00 (ekspres); 14:30; 14:45; 16:30 ( poslovni ) ; 17:30 (ekspres); 18:20; |
| bor / saturday / forward | comparison_only_route | — | Ne saobraća |
| bor / saturday / reverse | comparison_only_route | — | Ne saobraća |
| bor / sunday / forward | comparison_only_route | — | 06:30 |
| bor / sunday / reverse | comparison_only_route | — | 16:30 |
| bor / weekday / forward | comparison_only_route | — | 6:30 ( Pet i Ned ) |
| bor / weekday / reverse | comparison_only_route | — | 16:30 (Pet i Ned) |
| bujanovac / saturday / forward | changed_times | 05:00, 06:10, 07:00 ,08:15, 10:00,10:40 12:50,14:20 ,16:20, 19:40 ; 22:20, | 05:00, 06:10, 07:00 ,08:00, 10:00, 10:40 12:50,14:20 ,16:20, 19:40 ; 22:15 |
| bujanovac / saturday / reverse | changed_notes_or_formatting | 05:00, 06:10,07:00, 08:20; 10:40; 11:50 12:50,14:20 ,15:10; 18:40; 21:10 | 05:00, 06:10,07:00, 08:20; 10:40; 11:50 12:50,14:20 ,15:10; 18:40; 21:10 |
| bujanovac / sunday / forward | changed_times | 07:00; 10:00; 15:15; 17:45; | 07:00; 10:00; (12:30 Neradovac); 15:10; 17:45; |
| bujanovac / sunday / reverse | changed_times | 06:10; 10:40; 14:20; 16:00; | 06:10; 10:40; (13:40 Od A0S); 14:2 16:00; |
| bujanovac / weekday / forward | changed_times | 05:00; 06:10; 07:00; 08:15; 10:00; 10:40; 12:50; 14:20; 15:15; 16:20; 17:45; 19:40; 22:20; | 05:00; 06:10; 07:00; 08:00; 10:00; 10:40; 12:05 12:50; 14:20; 15:15; 16:20; 17:45; 18:40; 19:40; 22:15; |
| bujanovac / weekday / reverse | changed_times | 04:30; 05:00; 06:10; 07:00; 08:20; 10:40; 11:50; 12:50; 14:20; 15:10; 16:00; 18:40; 19:40; 21:10; | 04:30; 05:00; 06:10; 07:00; 08:20; 10:40; 11:50; 12:50; 14:20; 15:10; 16:00; 17:10; 18:40; 19:40; 21:10; |
| bunusevac / weekday / reverse | changed_notes_or_formatting | 22:15, | 22:15, |
| bustranje / saturday / forward | changed_times | 06:10; 12:00; 14:30; | 06:10; 12:00; 14:30; (22:30 Yumco) |
| bustranje / weekday / forward | changed_notes_or_formatting | 06:10; 12:00; 14:30 ; 20:00; 22:20 ( Veza Radovnica ) | 06:10; 12:00; 14:30 ; 20:00 (šk) 22:20 ( Veza Radovnica ) |
| bustranje / weekday / reverse | changed_times | 04:50; 07:00; 12:50; 20:35; 23:10 | 04:50; 07:00;) 1 ;2 2:35:01;0 2 0:35 (šk |
| cukovac / saturday / forward | changed_times | 04:25; 05:25; 06:25; 08:30; 11:00; 12:20; 14:15; 15:30; | 04:25; 05:25; 06:25; 08:30; 11:00; 12:10; 14:15; 15:30; |
| cukovac / saturday / reverse | changed_notes_or_formatting | 04:55; 05:55; 07:05; 09:00; 11:35; 13:00; 15:00; 17:20; | 04:55; 05:55; 07:05; 09:00; 11:35; 13:00; 15:00; 17:20; |
| cukovac / weekday / forward | changed_notes_or_formatting | 04:25; 05:25; 06:25; 08:30; 11:00; 12:20; 14:15; 15:30 ( Do Korbevac) ; 18:30; 20:30 | 04:25; 05:25; 06:25; 08:30; 11:00; 12:20; 14:15; 15:30; 18:30; 20:30 |
| cukovac / weekday / reverse | changed_notes_or_formatting | 04:55; 05:55; 07:05; 09:00; 11:35; 13:00; 15:00; 17:20; 19:00; 21:00 | 04:55; 05:55; 07:05; 09:00; 11:35; 13:00; 15:00; 17:20; 19:00; 21:00 |
| feja / saturday / forward | changed_notes_or_formatting | 06:15; 14:30 ; 19:40 ( Do Klisurice) 22:15 ( Do Klisurice) | 06:15; 14:30 ; 19:40 ( Do Klisurice) 22:15 ( Do Klisurice) |
| feja / saturday / reverse | changed_times | 04:30 (Iz Klisur.),05:45 (iz Korb.);12:10 16:30 (od 16.10. do 14.04) 18:00 ( od 15.04. do 15.10 ) 20:45 ( Iz Klisurice) | 04:30 (Iz Klisur.),05:45 (iz Korb.);12:10 18:00 ; 20:45 ( Iz Klisurice) |
| feja / weekday / forward | changed_notes_or_formatting | 04:40; 06:15; 14:30; 19:40 ( Do Klisurice) 22:15 ( Do Korbevca); | 04:40; 06:15; 14:30; 19:40 ( Do Klisurice) 22:15 ( Do Korbevca); |
| feja / weekday / reverse | changed_times | 04:30 ( Iz Klisur.); 05:45 ( Iz Korb.); 06:10 07:00 (Iz Kor) 12:10; 16:30 ( od 16.10 do 14.04.) 18:00 ( od 15.04. do 15.10 ); 20:45 (Klisu) | 04:30 ( Iz Klisur.); 05:45 ( Iz Korb.); 06:10 07:00 (Iz Kor) 12:10; 18:00; 20:45 (Klisur.) |
| han / saturday / forward | changed_times | 06:05 ; 12:45; 15:15; 19:30 | 06:05 ; 12:45,15:30,19:30 |
| han / saturday / reverse | changed_notes_or_formatting | 07:00; 14:15; 17:35; 20:45 | 07:00;14:15,17:35; 20:45 |
| han / sunday / forward | changed_notes_or_formatting | 14:20 (Do Surdulicu); 19:30 (Do Surdulicu) | 14:20 (Do Surdulicu); 19:30 (Do Surdulicu) |
| han / weekday / forward | changed_times | 04:45; 06:05; 07:00; 08:30; 10:55; 12:45; 14:20; 15:15; 17:45; 19:30; 22:15 (samo sa AS ) | 04:45; 07:00; 08:30; 10:55; 12:45; 14:20; 15:30; 17:45; 19:30; 22:15 (samo sa AS ) |
| han / weekday / reverse | changed_notes_or_formatting | 04:45; 06:00; 07:00 ; 08:30; 12:45; 14:15; 15:35; 17:35; 19:30; 20:45 | 04:45; 06:00; 07:00 ; 08:30; 12:45; 14:15; 15:35; 17:35; 19:30; 20:45 |
| kamenica / saturday / reverse | changed_notes_or_formatting | 04:30, | 04:30, |
| kamenica-beograd / saturday / forward | changed_notes_or_formatting | 4:30 | 04:30 |
| kamenica-beograd / sunday / forward | changed_notes_or_formatting | 4:30 | 04:30 |
| kamenica-beograd / weekday / forward | changed_notes_or_formatting | 4:30 | 04:30 |
| kragujevac / saturday / forward | changed_notes_or_formatting | 5:30 | 05:30 |
| kragujevac / sunday / forward | changed_notes_or_formatting | 5:30 | 05:30 |
| kragujevac / weekday / forward | changed_notes_or_formatting | 5:30 | 05:30 |
| lepcince / sunday / reverse | changed_notes_or_formatting | 08:30; 17:00 ( od 16.10. do 14.04. ) 19:00 ( 15.04. do 15.10. ) | 08:30; 17:00 ( od 16.10. do 14.04.) 19:00 ( 15.04. do 15.10. ) |
| mijovce / sunday / forward | changed_notes_or_formatting | 7:00 | 07:00 |
| mijovce / sunday / reverse | changed_times | 17:00 (od 15.10 do 25.03.) 20:00 ( od 26.03. do 14.10.) | 20:00 |
| mijovce / weekday / reverse | changed_notes_or_formatting | 06:45; 12:15; 17:00; | 06:45; 12:15; 17:00; |
| nis / saturday / forward | changed_notes_or_formatting | 05:30; 06:15; 09:15; 14:20; 17:30; 23:00 | 05:30; 06:15; 09:15; 14:20; 17:30; 23:00 |
| nis / sunday / forward | changed_times | 05:30; 06:15; 09:15; 14:20; 17:30; 23:00 | 05:30; 06:15; 06:30; 09:15; 14:20; 17:30; 23:00 |
| nis / sunday / reverse | changed_times | 10:10; 14:30; 16:55; 18:10; 22:00 | 10:10; 14:30; 16:55; 18:10; 19:25; 22:00 |
| nis / weekday / forward | changed_times | 05:30; 06:15; 09:15; 14:20; 17:30; 23:00; | 05:30; 06:15; 06:30 (Pet i Ned); 09:15; 14:20; 17:30; 23:00; |
| nis / weekday / reverse | changed_times | 10:10; 14:30; 16:55; 18:10; ; 22:00; | 10:10; 14:30; 16:55; 18:10; 19:25 (Pet i Ned); 22:00; |
| prohor / saturday / forward | changed_route_label | 07:00; 15:15 (Po potrebi do Klenike); 19:00 | 07:00; 15:15 (Po potrebi do Klenike); 19:00 |
| prohor / saturday / reverse | changed_route_label | 06:00 (Po potrebi iz Klenike) ; 08:05 ; 20:05 | 06:00 (Po potrebi iz Klenike) ; 08:05 ; 20:05 |
| prohor / sunday / forward | changed_route_label | 07:00; 19:00 | 07:00; 19:00 |
| prohor / sunday / reverse | changed_route_label | 08:05; 20:05 | 08:05; 20:05 |
| prohor / weekday / forward | changed_route_label | 07:00; 15:15 (Do Klenike); 19:00 | 07:00; 15:15 (Do Klenike); 19:00 |
| prohor / weekday / reverse | changed_route_label | 06:00 (Iz Klenike) ; 08:15 ; 20:15 | 06:00 (Iz Klenike) ; 08:15 ; 20:15 |
| radovnica / saturday / forward | changed_times | 06:15 ; 11:50; 14:50; | 06:10 ; 11:50; 14:50; |
| radovnica / saturday / reverse | changed_times | 06:30, 11:40; 17:00 (od 16.10 do 14.04) 19:45 (od 15.04 do 15.10) | 06:30, 11:40; 19:45 |
| radovnica / sunday / forward | changed_notes_or_formatting | 6:10; 14:50; | 6:10; 14:50; |
| radovnica / sunday / reverse | changed_times | 11:30; 17:00 (od 15.10. do 15.04.) 11:30; 19:45 (od 15.04. do 15.10.) | 11:30; 19:45 |
| radovnica / weekday / forward | changed_times | 06:15; 11:50; 14:50; 17:30; 22:20 (Žbevac) | 05:50; 11:50; 14:50; 17:30; 22:20 (Žbevac) |
| radovnica / weekday / reverse | changed_times | 03:50; 06:30; 11:30; 14:15; 19:45 (Žbevac) | 03:50; 06:30; 11:40; 14:15; 19:45 (Žbevac) |
| sobina / saturday / forward | changed_notes_or_formatting | 06:00; 07:00; 08:00; 09:00; 11:00; 12:00 13:00; 14:00; 16:00; 19:00 | 06:00; 07:00; 08:00; 09:00; 11:00; 12:00 13:00; 14:00; 16:00; 19:00 |
| sobina / saturday / reverse | changed_notes_or_formatting | 06:00; 07:00; 08:00; 10:00; 12:00, 13:00; 14:00; 15:00; 18:00; | 06:00; 07:00; 08:00; 10:00; 12:00, 13:00; 14:00; 15:00; 18:00; |
| sobina / weekday / forward | changed_times | 04:55(Meč); 06:00; 07:00; 08:00; 09:00; 11:00; 12:00; 13:00; 14:00; 16:00; 19:00; 22:15 (Yumco) | 05:00; 06:00; 07:00; 08:00; 09:00; 11:00; 12:00; 13:00; 14:00; 16:00; 19:00; 21:00 (Yumco); 22:15 (Yumco) |
| sobina / weekday / reverse | changed_times | 05:15 (Yumco) ; 06:00; 07:00; 08:00; 10:00; 12:00; 13:00; 14:00; 15:00; 18:00; 22:15 (Yumco) | 05:15 (Yumco) ; 06:00; 07:00; 08:00; 10:00; 12:00; 13:00; 14:00; 15:00; 18:00; 21:00 (Yumco) ; 22:15 (Yumco) |
| soderce / saturday / forward | primary_only_route | 07:05; 14:25; | — |
| soderce / saturday / reverse | primary_only_route | 07:25; 14:45 | — |
| soderce / sunday / forward | primary_only_route | Ne saobraća | — |
| soderce / sunday / reverse | primary_only_route | Ne saobraća | — |
| soderce / weekday / forward | primary_only_route | 05:00; 07:05; 13:10; 14:25; 22:15 | — |
| soderce / weekday / reverse | primary_only_route | 05:35; 07:25; 13:25; 14:45; 22:35 | — |
| spancevac / saturday / forward | changed_times | 04:40 ( Spančevac) | 04:30 ( Spančevac) |
| spancevac / saturday / reverse | changed_route_label | 14:30 (Veza za Spančevac) | 14:30 (Veza za Spančevac) |
| spancevac / weekday / forward | changed_times | 04:40 ; 06:50; 12:40; 18:00 | 04:30 ; 06:50; 12:30; 18:00 |
| spancevac / weekday / reverse | changed_times | 06:05; 11:00; 14:30; 19:40 | 06:05; 07:00; 11:00; 14:30; 19:40 |
| surdulica / sunday / reverse | changed_notes_or_formatting | 12:15 (Starim putem); 20:30 (Starim putem) | 12:15 (Starim putem); 20:30 (Starim putem) |
| surdulica / weekday / forward | changed_notes_or_formatting | 04:35; 06:05; 06:55; 10:00; 12:35; 14:20; 15:30; 18:30; 19:30; 22:20 | 04:35; 06:05; 06:55; 10:00; 12:35; 14:20; 15:30; 18:30; 19:30; 22:20 |
| surdulica / weekday / reverse | changed_times | 04:20; 05:45; 06:25; 06:55 ( Vl. Han ); 08:00; 09:30; 12:15; 14:10; 15:10; 18:20; 19:05; 20:10 | 04:20; 05:45; 06:25; 08:00; 09:30; 12:15; 14:10; 15:10; 18:20; 19:05; 20:10 |
| surdulica-express / saturday / forward | changed_route_label | / | / |
| surdulica-express / saturday / reverse | changed_route_label | / | / |
| surdulica-express / sunday / forward | changed_route_label | / | / |
| surdulica-express / sunday / reverse | changed_route_label | / | / |
| surdulica-express / weekday / forward | changed_route_label | 15:35; | 15:35; |
| surdulica-express / weekday / reverse | changed_notes_or_formatting | 6:25; | 6:25; |
| tibuzde / saturday / forward | changed_times | 05:50; 06:50; 09:00; 11:30; 12:35; 14:30; 15:35 | 05:50; 06:50; 09:00; 11:30; 12:35; 14:30; 15:30 |
| tibuzde / saturday / reverse | changed_times | 04:55; 06:15; 07:20; 09:30; 12:05; 13:00; 15:00 | 04:55; 06:15; 07:20; 09:30; 12:10; 13:00; 15:00 |
| tibuzde / weekday / forward | changed_notes_or_formatting | 05:50; 06:50; 09:00; 11:30; 12:35; 14:30; 15:30 | 05:50; 06:50; 09:00; 11:30; 12:35; 14:30; 15:30 |
| tibuzde / weekday / reverse | changed_notes_or_formatting | 04:55; 06:15; 07:20; 09:30; 12:05; 13:00 15:00; | 04:55; 06:15; 07:20; 09:30; 12:05; 13:00 15:00; |
| trebesinje / saturday / forward | changed_notes_or_formatting | 05:30; 06:25; 09:00 ( Tibužde), 12:15 (Tibužde); 14:30; 15:35;17:30(Tib) 19:30 (Tib.); 22:30 (Tib.) | 05:30; 06:25; 09:00 ( Tibužde), 12:15 (Tibužde); 14:30; 15:35;17:30 (Tib) 19:30 (Tib.); 22:30 (Tib.) |
| trebesinje / saturday / reverse | changed_route_label | 05:00; 05:55; 06:50 (Tib.) 09:45 (Tib.); 12:55; 15:05; 16:10 ( Tib.) 18:15 (Tib.); 21:15 (Tib.) | 05:00; 05:55; 06:50 (Tib.) 09:45 (Tib.); 12:55; 15:05; 16:10 ( Tib.) 18:15 (Tib.); 21:15 (Tib.) |
| trebesinje / sunday / forward | changed_route_label | 06:25( Tibužde),09:00; 14:30 (Tibužde) 19:30 (Tibužde); 20:40 | 06:25( Tibužde),09:00; 14:30 (Tibužde) 19:30 (Tibužde); 20:40 |
| trebesinje / sunday / reverse | changed_route_label | 05:55(Tibužde); 09:45; 12:45 18:15 (Tibužde); 20:10 | 05:55(Tibužde); 09:45; 12:45 18:15 (Tibužde); 20:10 |
| trebesinje / weekday / forward | changed_route_label | 05:30; 06:25; 09:00; 11:15; 12:15 (Tib); 13:35 14:30; 15:35; 17:30 (Tib. šk); 19:30 (Tib.); 20:40 (Tib.); 22:30 (Tib.) | 05:30; 06:25; 09:00; 11:15; 12:15 (Tib); 13:35 14:30; 15:35; 17:30 (Tib. šk); 19:30 (Tib.); 20:40 (Tib.); 22:30 (Tib.) |
| trebesinje / weekday / reverse | changed_notes_or_formatting | 05:00; 05:55; 06:50 (Tib.); 09:45; 11:35 12:55; 14:05; 15:05; 16:10 (Tib - šk); 18:15 (Tib); 20:10; 21:15 (Tib.) | 05:00; 05:55; 06:50 (Tib.); 09:45; 11:35 12:55; 14:05; 15:05; 16:10 (Tib - šk); 18:15 (Tib); 20:10; 21:15 (Tib.) |
| vrtogos / saturday / forward | changed_times | 05:05; 06:25; 10:00; 12:10; 14:15; 15:40; 20:10; 22:15 | 05:05; 06:20; 07:45; 10:00; 12:00; 14:30; 15:40; 20:10; 22:30 |
| vrtogos / saturday / reverse | changed_times | 05:00; 05:45; 07:00; 11:15; 13:00; 15:00; 16:30; 20:50 | 04:50; 05:45; 07:00; 08:25; 11:15 ; 12:50; 15:10; 16:30; 20:50 |
| vrtogos / sunday / forward | changed_times | 06:25; 12:15; 14:15; 20:00 | 06:25; 12:00; 14:30; 20:00 |
| vrtogos / sunday / reverse | changed_times | 07:00; 13:00; 15:10; 20:35 ; | 07:00; 12:50; 15:10; 20:35 ; |
| vrtogos / weekday / forward | changed_times | 05:05; 06:25; 10:00; 12:10; 14:15; 15:40; 18:20; 20:10; 22:15; | 05:05; 06:25; 07:00; 10:00; 12:00; 14:30; 15:40; 18:20; 20:10; 22:30; |
| vrtogos / weekday / reverse | changed_times | 05:00; 05:45; 07:00; 11:15; 13:00; 15:00; 16:30; 19:00; 20:50; | 04:50; 05:45; 07:00; 08:25; 11:15; 12:50; 15:10; 16:30; 19:00; 20:50; |
| zapsko / saturday / reverse | changed_notes_or_formatting | 04:45; 05:40; 06:45; 11:15; 12:45; 15:05; 19:05; 20:55 | 04:45; 05:40; 06:45; 11:15; 12:45; 15:05; 19:05; 20:55 |
| zapsko / sunday / reverse | changed_times | 06:45; 12:45; 15:05; 20:50 | 06:45; 12:45; 15:05; 20:55 |
| zapsko / weekday / forward | changed_notes_or_formatting | 05:00; 06:10; 10:20; 12:10; 14:30; 15:50; 18:15 20:10; 22:30 | 05:00; 06:10; 10:20; 12:10; 14:30; 15:50; 18:15 20:10; 22:30 |
| zapsko / weekday / reverse | changed_times | 04:45; 05:40; 06:45; 11:10; 12:45; 15:05; 16:45; 19:05; 20:55; | 04:45; 05:40; 06:45; 11:15; 12:45; 15:05; 16:45; 19:05; 20:55; |

## Empty and non-operating cells

A blank is unknown, not an assertion of no operation. Shared status cells are repeated for both direction patterns without duplicating time occurrences.

| Source cell | Disposition | Original status |
|---|---|---|
| primary-p2-tesoviste-forward | operates_other_days | Saobraća Subotom |
| primary-p2-tesoviste-reverse | operates_other_days | Saobraća Subotom |
| primary-p2-prvonek-forward | explicit_non_operation | Ne saobraća |
| primary-p2-prvonek-reverse | explicit_non_operation | Ne saobraća |
| primary-p2-lepcince-forward | operates_other_days | Saobraća Subotom i Nedeljom |
| primary-p2-lepcince-reverse | operates_other_days | Saobraća Subotom i Nedeljom |
| primary-p2-mostanica-forward | explicit_non_operation | Ne saobraća |
| primary-p2-mostanica-reverse | explicit_non_operation | Ne saobraća |
| primary-p3-surdulica-express-forward | explicit_non_operation | / |
| primary-p3-surdulica-express-reverse | explicit_non_operation | / |
| primary-p4-prvonek-forward | explicit_non_operation | Ne saobraća |
| primary-p4-prvonek-reverse | explicit_non_operation | Ne saobraća |
| primary-p4-mostanica-forward | explicit_non_operation | Ne saobraća |
| primary-p4-mostanica-reverse | explicit_non_operation | Ne saobraća |
| primary-p5-trgoviste-forward | blank_unknown | — |
| primary-p5-trgoviste-reverse | blank_unknown | — |
| primary-p5-surdulica-express-forward | explicit_non_operation | / |
| primary-p5-surdulica-express-reverse | explicit_non_operation | / |
| primary-p6-tibuzde-forward | blank_unknown | — |
| primary-p6-tibuzde-reverse | blank_unknown | — |
| primary-p6-bustranje-forward | blank_unknown | — |
| primary-p6-bustranje-reverse | blank_unknown | — |
| primary-p6-sobina-forward | blank_unknown | — |
| primary-p6-sobina-reverse | blank_unknown | — |
| primary-p6-tesoviste-forward | explicit_non_operation | Ne saobraća |
| primary-p6-tesoviste-reverse | explicit_non_operation | Ne saobraća |
| primary-p6-prvonek-forward | explicit_non_operation | Ne saobraća |
| primary-p6-prvonek-reverse | explicit_non_operation | Ne saobraća |
| primary-p6-mostanica-forward | explicit_non_operation | Ne saobraća |
| primary-p6-mostanica-reverse | explicit_non_operation | Ne saobraća |
| primary-p6-soderce-forward | explicit_non_operation | Ne saobraća |
| primary-p6-soderce-reverse | explicit_non_operation | Ne saobraća |
| comparison-p1-tibuzde-forward | blank_unknown | — |
| comparison-p1-tibuzde-reverse | blank_unknown | — |
| comparison-p1-bustranje-forward | blank_unknown | — |
| comparison-p1-bustranje-reverse | blank_unknown | — |
| comparison-p1-sobina-forward | blank_unknown | — |
| comparison-p1-sobina-reverse | blank_unknown | — |
| comparison-p1-tesoviste-forward | explicit_non_operation | Ne saobraća |
| comparison-p1-tesoviste-reverse | explicit_non_operation | Ne saobraća |
| comparison-p1-prvonek-forward | explicit_non_operation | Ne saobraća |
| comparison-p1-prvonek-reverse | explicit_non_operation | Ne saobraća |
| comparison-p1-barelic-forward | explicit_non_operation | Ne saobraća |
| comparison-p1-barelic-reverse | explicit_non_operation | Ne saobraća |
| comparison-p1-mostanica-forward | explicit_non_operation | Ne saobraća |
| comparison-p1-mostanica-reverse | explicit_non_operation | Ne saobraća |
| comparison-p2-trgoviste-forward | blank_unknown | — |
| comparison-p2-trgoviste-reverse | blank_unknown | — |
| comparison-p2-surdulica-express-forward | explicit_non_operation | / |
| comparison-p2-surdulica-express-reverse | explicit_non_operation | / |
| comparison-p4-tesoviste-forward | operates_other_days | Saobraća Subotom |
| comparison-p4-tesoviste-reverse | operates_other_days | Saobraća Subotom |
| comparison-p4-prvonek-forward | explicit_non_operation | Ne saobraća |
| comparison-p4-prvonek-reverse | explicit_non_operation | Ne saobraća |
| comparison-p4-lepcince-forward | operates_other_days | Saobraća Subotom i Nedeljom |
| comparison-p4-lepcince-reverse | operates_other_days | Saobraća Subotom i Nedeljom |
| comparison-p4-mostanica-forward | explicit_non_operation | Ne saobraća |
| comparison-p4-mostanica-reverse | explicit_non_operation | Ne saobraća |
| comparison-p5-prvonek-forward | explicit_non_operation | Ne saobraća |
| comparison-p5-prvonek-reverse | explicit_non_operation | Ne saobraća |
| comparison-p5-mostanica-forward | explicit_non_operation | Ne saobraća |
| comparison-p5-mostanica-reverse | explicit_non_operation | Ne saobraća |
| comparison-p6-bor-forward | explicit_non_operation | Ne saobraća |
| comparison-p6-bor-reverse | explicit_non_operation | Ne saobraća |
| comparison-p6-surdulica-express-forward | explicit_non_operation | / |
| comparison-p6-surdulica-express-reverse | explicit_non_operation | / |
