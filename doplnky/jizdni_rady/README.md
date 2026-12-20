# Plánované autobusy (`jizdni_rady`)

Doplněk kreslí autobusy z **offline připraveného** normalizovaného jízdního řádu.
Nejde o živé polohy ani jízdní řád ověřený pro cestující. Příprava Vranje je
v `nastroje/vranje_transport.py`; sdílený prohlížeč neobsahuje pravidla města.

## Zapnutí

Do ignorovaného `assets/doplnky/jizdni_rady.json` vlož:

```json
{
  "file": "timetables/vranje/transport.json",
  "timetable": "timetables/vranje/timetable.json"
}
```

Cesty jsou relativní ke kořeni repozitáře; mimo něj nejsou povolené. Při absenci
konfigurace se doplněk vůbec nezapne. Spusť `overlay.py` a `build_html.py` nad
postavenou mapou. Nový render není pro změnu jízdních řádů potřeba.

Hook ověřuje otisk transportních dat, shodu snapshotu s jízdním řádem,
příslušnost každého spoje k použitelným odjezdům, původní čas/provozní dny,
úplnou evidenci vyřazení, jedinečnost ID, geometrii a časové intervaly.
Ověřuje také střed, rozměry a čtverce mapy: po jejich změně je nutná nová
příprava transportu. Chyba zastaví build; nezapíná se záložní vymyšlený provoz.

## Provoz

- Kalendář používá `Europe/Belgrade` a den **zdrojového odjezdu**, včetně
  předchozího večera při časném odjezdu a následujícího dne při pozdním příjezdu.
  Letní/zimní čas získává z `Intl`, ne z pevného posunu proti UTC.
- Autobus s ověřeným počátkem uvnitř mapy stojí 900 sekund před odjezdem.
  Po odjezdu sleduje směrovou trasu a zmizí na prvním výjezdu z mapy.
- Příchozí autobus se objeví na posledním vstupu do mapy, přijede k cíli a
  zůstane 900 sekund. Jeho vstup/příjezd jsou **odhady** podle délky silniční
  trasy, nikdy přejmenované odjezdy z opačného sloupce PDF.
- Celá trasa používá odhad 50 km/h, viditelný úsek 30 km/h. Neobsahuje skutečné
  zdržení, zastávkové pobyty mimo mapu ani skutečné autobusové koridory.
  Mezilehlé pojmenované body určují trasu, ne vymyšlené zastávkové časy.
- Geometrie vychází ze směrového routování OSRM pro auta (OSM), respektuje jeho
  silniční síť a jednosměrky. **Neověřuje omezení pro autobusy.** Automatická
  kontrola vyřazuje průniky do budov a úseky mimo koridor silnic mapy.
- Prvky jsou zobrazené ve vrstvě Doprava, pouze zblízka (`sx > 0.12`). Data se
  načítají po viditelných čtvercích; stejná geometrie/spoj se načte jen jednou.
  Kontrola aktivních spojů běží jednou za sekundu, poloha se plynule interpoluje.
  Strop je 100 viditelných autobusů, v úsporném režimu 30.

Panel a kliknutí na autobus uvádějí, že provoz je plánovaný/proceněný a ne živý,
a odkazují na zdroj PDF. Doplněk nyní používá srbské popisky. Selhání načítání
čtverce hlásí do panelu i konzole; v daném otevření stránky jej neopakuje.

## Datové rozhraní

`transport.json` má verzi 1, otisk, ID zdrojového snapshotu, časové pásmo,
odhadované rychlosti, veřejné podklady míst, sdílené `shapes`, `trips` a
`excluded`. Trasa je orientovaná čára `[x, y]` v metrech světa mapy.
Spoj obsahuje ID původního odjezdu, dny 0–6 (pondělí–neděle), původní odjezd,
časové body `start <= entry < exit <= end` v sekundách od půlnoci dne odjezdu,
odkaz na trasu a evidenci odhadu. Časy smějí přesáhnout půlnoc; interval musí
být kratší než jeden den.

Přehled v `overlay.json` obsahuje jen názvy souborů s obsahovými otisky,
parametry a zdroj. Geometrie a časy jsou ve
`site/doplnky/jizdni_rady/<i>_<j>_<otisk>.json`; podrobná evidence odhadů se
do prohlížeče nekopíruje. Vozidlo používá `Izomapa.drawBus(position, view)`,
tedy existující model, terén/mostovky a zakrytí budovami/stromy.

## Ověření

```powershell
$env:PYTHONUTF8 = '1'
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_vranje_transport.py
node tests\test-jizdni-rady.mjs
```

V mapě kontroluj oba směry, pobyty na stanici, půlnoc, sobotu/neděli,
jednosměrky, překryvy budov a vypnutí vrstvy. Čerstvost PDF, skutečné zastávky,
autobusové koridory a podmínky užití dat musí být ověřeny před zveřejněním.
