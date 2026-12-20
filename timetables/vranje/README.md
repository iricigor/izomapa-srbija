# Jízdní řády Vranje: offline extrakce PDF

**Částečný, záměrně zjednodušený podklad pro další zpracování, nikoli aktuální
jízdní řád pro cestující.** Hlavní PDF nemá známé datum vydání ani účinnosti.
Srovnávací PDF uvádí 14. srpna 2023. Aktuálnost a podmínky použití dat musí před
zveřejněním ověřit provozovatel mapy u Kavim Jedinstvo.

Výsledek: **614 použitelných záznamů odjezdů na 31 trasách, 33 různých cílových
ID**. Jde o výskyty v denních vzorech, ne o počet fyzických autobusů nebo počet
odjezdů za celý týden. Stanice a sídla mají různá ID. Katalog obsahuje všech
34 tras hlavního zdroje a navíc srovnávací trasu do Boru, bez jejích odjezdů.
Názvy a geografické varianty jsou zachovány v srbské latince.

| Kategorie | Použitelné trasy | Odjezdy | Cílová ID |
|---|---:|---:|---:|
| regionální / meziměstské | 12 | 213 | 11 |
| příměstské | 14 | 351 | 17 |
| městské | 2 | 40 | 4 |
| návazné mimo Vranje | 3 | 10 | 4 |

Cíle v posledním sloupci se mezi kategoriemi překrývají. Pracovní dny mají
294 záznamů, sobota 219 a neděle 101; levý sloupec PDF (`forward`) 285 a pravý
(`reverse`) 329. Šest použitelných odjezdů má explicitní zjednodušení podmínek.

## Soubory a rozsah

- `nastroje\vranje_timetable.py`: samostatný offline CLI, verze 1.0.0.
- `tests\test_vranje_timetable.py`: standardní `unittest`, bez nového test runneru.
- `timetables\vranje\timetable.json`: normalizovaný katalog, denní vzory,
  použitelné odjezdy a manifest zdrojů.
- `timetables\vranje\review.json`: všechny rekonstruované buňky, surové poznámky,
  souřadnice v PDF, vyúčtování časů, rozdíly zdrojů, kandidáti a rozhodnutí.
- `timetables\vranje\report.md`: deterministicky generovaný čitelný report,
  včetně všech rozdílů, prázdných/neaktivních buněk a položek kontroly.

Nemění se `mhd.py`, stavba mapy ani globální setup. Není zde GTFS, geometrie,
souřadnice zastávek, načítání mapou, odhady jízdních dob/příjezdů, animace,
automatické stahování ani plánovaný scraping.

## Připnuté zdroje

Autorem jízdních řádů je **Kavim Jedinstvo**. Časy pocházejí z těchto dokumentů;
interpretace výchozích stanic ve Vranje pochází zvlášť od uživatele.

| Role | Soubor | Velikost | Stran | Datum dokumentu |
|---|---|---:|---:|---|
| hlavní | `station-vranje.pdf` | 209893 B | 6 | neznámé |
| srovnávací | `kavim-timetable.pdf` | 491844 B | 6 | 2023-08-14 |

Hlavní: <https://kavimjedinstvo.rs/AS-Vranje-Red-voznje.pdf>

```text
51c228acf97a9159f37d458bd72811c4576d4440e01104cadcc101c906457428
```

Srovnávací: <https://kavimjedinstvo.ticketing.rs/red-voznje-all-ok.pdf>

```text
d5de93c0af8fd9d2cf5c96cb1ef4ede908b5b35dbb31c4548444e0465af0e58e
```

Datum původního stažení není doloženo, proto je `acquired_at` null. Uložení do
repa ani datum extrakce není vydáváno za datum účinnosti. PDF jsou pouze v
ignorovaném `build\vranje-timetable\sources`; právo na jejich redistribuci nebylo
ověřeno a archivy nejsou součástí commitu.

Pořadí stránek hlavního PDF: pracovní regionální, pracovní místní, sobotní
regionální, sobotní místní, nedělní regionální, nedělní místní.
Srovnávací má vlastní mapování: nedělní místní, nedělní regionální, pracovní
regionální, pracovní místní, sobotní místní, sobotní regionální.

## Reprodukce bez sítě

Příkazy spouštějte z kořene vlastního checkoutu. K běžnému setupu mapy se nic
nepřidává. Jen pro extrakci je třeba jednorázově připravit prostředí
(tento krok případně potřebuje síť):

```powershell
# Pouze pokud .venv dosud neexistuje:
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install PyMuPDF==2.2
```

Vložte **přesně výše uvedené snapshoty**, nikoli nově změněné PDF, do
`build\vranje-timetable\sources` s uvedenými názvy. Zkontrolujte je:

```powershell
Get-FileHash .\build\vranje-timetable\sources\station-vranje.pdf -Algorithm SHA256
Get-FileHash .\build\vranje-timetable\sources\kavim-timetable.pdf -Algorithm SHA256
```

Vlastní offline regenerace, včetně zachování uložených rozhodnutí:

```powershell
$env:PYTHONUTF8 = '1'
.\.venv\Scripts\python.exe .\nastroje\vranje_timetable.py `
  --sources .\build\vranje-timetable\sources `
  --output .\timetables\vranje `
  --decisions .\timetables\vranje\review.json
```

Při úplně první extrakci do prázdné výstupní složky vynechte `--decisions`.
Pokud už rozhodnutí existují, tento parametr **nevynechávejte**: bez něj se
generuje čistý výchozí stav bez ručních rozhodnutí. CLI nikdy nic nestahuje.
Jiné hashe/velikosti odmítne a nemění poslední dobré výstupy.

Ověření shodného opakování lze provést do oddělené ignorované složky:

```powershell
.\.venv\Scripts\python.exe .\nastroje\vranje_timetable.py `
  --output .\build\vranje-timetable\rerun `
  --decisions .\timetables\vranje\review.json
foreach ($name in 'timetable.json', 'review.json', 'report.md') {
  $a = (Get-FileHash ".\timetables\vranje\$name" -Algorithm SHA256).Hash
  $b = (Get-FileHash ".\build\vranje-timetable\rerun\$name" -Algorithm SHA256).Hash
  if ($a -ne $b) { throw "Neshodny vystup: $name" }
}
```

Výstupy nemají volatilní timestampy. Zaznamenávají verzi extraktoru a PyMuPDF;
pro bajtově totožný výsledek použijte uvedenou verzi parseru. Všechny výstupy se
nejdřív zvalidují a připraví v dočasných souborech. Jednotlivé soubory se nahrazují
atomicky, při běžné chybě zápisu se předchozí soubory obnoví. Operační systém
neumí atomický přepis celé trojice: při násilném ukončení procesu porovnejte
`snapshot_id` v obou JSON a ID v reportu a zopakujte regeneraci. Při selhání
samotné obnovy zůstane soubor `.vranje-recovery-*` a chyba je propagována.
Současný zápis více extraktorů do stejné výstupní složky není podporován.

## Schéma a interpretace

`schema_version` je 1, časová zóna `Europe/Belgrade`. Všechny zeměpisné souřadnice,
platnost kalendářů a příjezdy jsou neznámé (`null`). ID míst jsou stabilní hashe
kurátorovaného názvu; ID buněk obsahují zdroj/stranu/trasu/sloupec a ID odjezdů
vycházejí z konkrétního časového výskytu v připnutém zdroji. Nejde o identifikátory
platné pro libovolnou budoucí revizi PDF.

`routes` rozlišují kategorii, původní názvy, známá pojmenovaná místa v pořadí a
variantu (např. expres nebo stará silnice). `patterns` oddělují trasu, směr a denní
vzor a obsahují výchozí konce, zdrojový stav i ID použitelných odjezdů.
Srovnávací vzory bez hlavního protějšku jsou katalogové, bez použitelných časů.
`services` vymezují pracovní dny, sobotu a neděli, nikoli svátky.
`departures` obsahují `HH:MM`, celé sekundy od půlnoci daného denního vzoru,
skutečný výchozí/cílový bod, původní poznámku, explicitní geografické změny,
zjednodušení a jednu nebo více referencí na důkazy. Bbox je v PDF bodech,
počátek vlevo nahoře, strany jsou číslované od jedné.

Pravidla:

- Pravý sloupec uvádí **odjezdy z druhého konce**, nikoli příjezdy do Vranje.
  `forward` a `reverse` označují sloupce, ne univerzálně jízdu z/do Vranje:
  trasa Spančevac–Vranje je v PDF opačně.
- Obecné regionální Vranje znamená hlavní autobusovou stanici; obecné příměstské
  Vranje stanici v Beogradske ulici vedle parkoviště. Potvrzení uživatelem je
  vedeno odděleně od PDF. Pojmenovaný počátek Gornja Čaršija, Balinovac nebo
  Bunuševac má přednost. AS je vždy hlavní stanice, nikdy Beogradska.
- Balinovac–AS–Sobina zůstává jedinou rodičovskou trasou s AS jako bodem bez času.
  Nevznikají odhadované odjezdy z AS ani rozdělené časované úseky.
- Geografické zkrácení/prodloužení do/od Klisurice, Korbevce, Tibužde či Klenike
  se zachovává v koncových bodech odjezdu. Poznámky `Veza`, holé `Žbevac`,
  `Meč` a směrově nejasné `Yumco` na městské trase čekají na kontrolu; nejsou
  bez vysvětlení odstraněné ani interpretované jako pracovní kalendář.
  Sobotní odjezdy z Radovnice pod společným cílovým záhlavím
  `Trgovište - Šajince` nemají jednotlivě určenou konečnou: oba čekají na výběr
  cíle. Zpětný sloupec jednotlivé počátky výslovně rozlišuje poznámkami.
- Řádek Trebešinje–Nastavce má směrové záhlaví Trebešinje. Časy bez výjimky
  přiřazujeme tomuto výslovně vytištěnému konci, ne domyšlenému odjezdu z Nastavce.
  Nastavce zůstává v pojmenovaném průběhu rodičovské trasy, bez času.
  `Tibužde II` je zachováno jako varianta trasy II, ne vymyšlené druhé sídlo.
- Pracovní/školní podmínky jsou uvolněné jen v rámci
  daného denního vzoru a mají explicitní poznámku. Jízda do/od Klenike
  `Po potrebi` zůstává geograficky podmíněná (`geographic_condition: on_request`),
  není zaměněna za kalendářní omezení. Sobota se nikdy nepřidává jako
  nový pracovní odjezd. Dvojice různých sezonních časů se **neuvolňují společně**.
- Přesné duplicity se slučují včetně všech referencí. Časy různých tras se
  neslučují jen proto, že jsou stejné. Podezřelé společné odjezdy na doložených
  koridorech Niš/dálkové trasy, Vladičin Han/Surdulica a Tibužde/Trebešinje
  čekají odděleně. Detektor není důkazem úplné identifikace fyzických spojů:
  `physical_trip_id` zůstává null i u použitelných záznamů.
- Prázdná buňka je `blank_unknown`, nikoli „nejede“. `Ne saobraća` a `/` jsou
  `explicit_non_operation`. `Saobraća Subotom [i Nedeljom]` je odkaz na jiný
  denní vzor, bez vymyšlených časů. Neaktivní trasy nezmizí z katalogu.
- Starší PDF nikdy nedoplňuje hlavní mezery, nezavádí Bor a neobnovuje odstraněné
  odjezdy. Rozdíly jsou srovnávací informace, ne další použitelné spoje.

Extrakce pracuje s pozicemi znaků/slov, konkrétními pásy řádků a samostatnými
rozvrženími pro oba dokumenty. Zachovává zalomení poznámek a oba sloupce i při
dotýkající se sazbě. Není to univerzální extraktor nových jízdních řádů: změna
snapshotu vyžaduje novou kontrolu rozvržení a verzovanou úpravu manifestu.

## Kontrola, nejasnosti a účetnictví

**44 nevyřešených hlavních položek obsahuje 80 pozdržených časových výskytů:**

| Typ | Položky | Časoví kandidáti |
|---|---:|---:|
| různé sezonní časy | 9 | 18 |
| nejasná geografie / návaznost | 11 | 11 |
| možný stejný autobus ve více řádcích | 24 | 51 |

V `timetable.json` není žádný z těchto kandidátů. Počáteční řetězce časů hlavního
PDF dávají 695 výskytů: **614 použitelných + 80 pozdržených + 1 sloučený
duplicitní důkaz** (neděle, Radovnica 11:30).

Starší PDF dává původním ohraničeným regexem 683 časových tokenů. Širší kontrola
všech podřetězců `h:mm`/`hh:mm` dává 685: dva navíc uvnitř poškozené pracovní
buňky Buštranje. Všech 685 je pouze srovnávací evidence. Dvě celé srovnávací
buňky jsou označené za poškozené (pracovní Buštranje a nedělní Bujanovac s
neúplným `14:2`), ne opravované odhadem. Srovnávací kontrola má celkem 16
položek, včetně sezonních/geografických poznámek. Report obsahuje 116 rozdílů
zarovnaných podle trasy/dne/směru, včetně pouhého formátování a změn názvů.

Při implementaci bylo vizuálně porovnáno všech 12 skutečných stran s
rekonstruovanými buňkami. Toto ověřuje přepis, nikoli správnost nebo aktuálnost
jízdního řádu dopravce.

### Jak uložit rozhodnutí

Ruční rozhodnutí přidejte do pole `decisions` v `review.json`, zbytek souboru
neměňte. Použijte skutečné `issue_id` a ID kandidátů z odpovídající položky.
Rozhodnutí není v tomto snapshotu předvyplněno ani domyšleno za uživatele.

```json
{
  "issue_id": "<ID polozky z issues>",
  "action": "select",
  "selected_record_ids": ["<ID z candidates>"],
  "reason": "Dolozene vysvetleni vyberu",
  "corrections": {
    "<ID z candidates>": {
      "departure_time": "17:05"
    }
  }
}
```

`select` povolí jen výslovně vybrané kandidáty; `exclude` bez
`selected_record_ids` vyřadí celou položku. Důvod je povinný. Opravit lze pouze
`departure_time`, `origin_id` a `destination_id` vybraného kandidáta; ID míst musí
existovat v katalogu. Změnu dne/trasy nebo poškozenou buňku bez kandidátů je
nutné řešit verzovanou opravou extraktoru, ne volným JSON patchem.
Více skutečně samostatných autobusů lze z překryvu povolit jen výslovným výběrem
více kandidátů s doloženým důvodem. Záměrně nepodporujeme vkládání nových spojů.

CLI s `--decisions` ověří oba zdrojové hashe, existenci položek a kandidátů,
platnost oprav i jedinečnost rozhodnutí. Po regeneraci se uloží vybraná
interpretace, opravy, důvod i odmítnuté alternativy a přepočte se účetnictví.
Zastaralé nebo neplatné rozhodnutí znamená chybu před publikováním výstupů.

## Ověření implementace

```powershell
$env:PYTHONUTF8 = '1'
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_vranje_timetable.py
.\.venv\Scripts\python.exe -m ruff check .
sh tests/run.sh
```

Specifické testy pokrývají směry a zalomení, časové chyby, sezonní konflikt,
zjednodušení kalendáře, geografické výjimky, stanice, duplicity/překryvy,
prázdné a neaktivní řádky, prioritu zdrojů, stabilní regeneraci, rozhodnutí,
integritu referencí a obnovu souborů při selhání publikace.

PDF integrační testy běží jen s oběma místními archivy; bez nich jsou přeskočené.
Testy přiloženého snapshotu a normalizace nepotřebují PyMuPDF ani síť.
Ruff je stávající vývojový nástroj projektu, nikoli runtime závislost extrakce.

Výsledek při implementaci: všech 30 cílených testů prošlo, `ruff check .` prošel
a dvě samostatná spuštění CLI vytvořila bajtově totožné všechny tři generované
soubory. Celá sada `sh tests/run.sh` není zelená: Python spustil 201 testů
(1 selhání obalu testu pluginů, 8 přeskočených), Node hlásí chyby v
`tests\test-mhd-pulnoc.mjs` a `tests\test-plugins.mjs`. Obě stejné chyby byly
zopakované i nad archivem nezměněného HEAD uvnitř tohoto worktree. Tato změna
jejich testy ani sdílený runtime neupravuje.

## Další fáze: jízdní řád v mapě

Navazující práci sleduje [issue #13](https://github.com/iricigor/izomapa-srbija/issues/13).
Extrakce je dokončená. První částečná integrace je v samostatném doplňku
`jizdni_rady` nad `transport.json`, nikoli v GTFS nebo ve změně `mhd.py`.
Původní `timetable.json` zůstává beze změny; nevkládáme do něj odhady příjezdů.

Aktuální transportní snapshot má **567 použitelných záznamů** na **30 směrových
geometriích**. Dalších **47 z 614 odjezdů** má výslovný důvod vyřazení.
Původních 80 pozdržených časových výskytů se neaktivuje.

Polohy zastávky v Beogradské ulici, Kosovské Kamenice a Svatého Prohora
Pčinjského potvrdil uživatel (`locations.json`). Městské linky a příměstské
konečné uvnitř mapy zůstávají vyřazené: referenční bod sídla uvnitř mapy není
zastávka, autobus smí začínat, končit a stát jen na ověřené zastávce. Vesnice
hledá Nominatim latinkou i cyrilicí; ze stejnojmenných obcí bere tu nejbližší
Vranji, jen když je zřetelně blíž než ostatní. Uživatel potvrdil zastávky
Gornja Čaršija, Železnička stanica, Sobina, Bunuševac, Yumco a Balinovac, polohu Gornjeg
Vrtogoše, Donje Trebešinje a výklad „Pautina“ jako Palestina (ulice Dušana
Đorđevića) a zastávku Balinovac. Střechy (`class: roof`, přístřešky čerpacích stanic) se při kontrole
průniku budov neberou jako překážka. Toto není kompletní MHD Vranje.

Hlavní AS je doložena [oblastí OSM](https://www.openstreetmap.org/way/1377771726).
Referenční body ostatních sídel jsou z Nominatim/OSM, **ne ověřená nástupiště**.
Automatické odhady příchozích autobusů byly uživatelem výslovně povolené;
výpočet a omezení popisuje `doplnky/jizdni_rady/README.md`. Geometrie OSRM pro
auta není oficiální autobusová trasa. Zdrojové URL, souřadnice, přichycení,
otisky routovacích odpovědí a parametry odhadu jsou v `transport.json`.

### Regenerace transportu

```powershell
$env:PYTHONUTF8 = '1'
.\.venv\Scripts\python.exe nastroje\vranje_transport.py --download
.\.venv\Scripts\python.exe nastroje\vranje_transport.py
```

První příkaz povoluje síť (OSM, Nominatim a OSRM), nejvýš jeden nový dotaz za
1,1 sekundy. Odpovědi jsou v ignorovaném `build/vranje-transport/cache`; druhý
příkaz vyžaduje tuto mezipaměť a nic nestahuje. Potřebuje také konfiguraci města
a `data_all/building.parquet` a `segment.parquet` pro kontrolu tras.
Změna externích zdrojů může změnit odhady; zveřejněný snapshot lze pro build
doplňku použít offline bez opětovného geokódování/routování.

`--locations <soubor>` přijímá výslovně doložené polohy podle existujících ID
míst s poli `lat`, `lon`, `kind` (`bus_station` nebo `settlement_reference`),
`source` a `note`. Tak lze doplnit neověřená nástupní místa a pojmenované body,
nikoli obejít nevyřešené kandidáty PDF. Při chybě nebo nulovém výsledku se
poslední dobrý transportní snapshot nepřepíše.

Zbývá dokončit:

- Nejasné položky řešit doloženými rozhodnutími popsanými výše. Nevyřešené
  kandidáty ponechat mimo použitelné odjezdy; překryvy nejsou automaticky
  samostatné fyzické autobusy.
- Ověřit polohu hlavní AS a stanice v Beogradska Street jako dvou odlišných
  nástupních míst, zachovat pojmenované počátky a geografické výjimky.
- Předpočítat směrové trasy po silnicích, respektovat jednosměrky a oříznout
  je na hranici mapy. Sdílet společné úseky, nikoli bez ověření obracet trasu.
- Zvolit napojení na existující dopravní pipeline (místní GTFS, nebo adaptér
  normalizovaných dat). Specifická pravidla Vranje nepatří do sdíleného runtime.
- Meziměstský odchozí autobus se objeví na hlavní stanici 15 minut před
  odjezdem, odjede podle jízdního řádu a zmizí na hranici mapy.
- Příchozí autobus přijede na stanici v ověřený nebo výslovně odhadovaný čas,
  zůstane 15 minut a zmizí. Čas v opačném sloupci PDF je odjezd z druhého města,
  **nikoli příjezd do Vranje**; bez doložené jízdní doby jej nelze tak použít.
- Zachovat pracovní dny, soboty, neděle a varianty tras. Před animací městských,
  příměstských a návazných spojů potvrdit jejich provozní pravidla; časy
  průjezdu AS u průběžných tras nedomýšlet.

Provoz musí být označený jako plánovaný/odhadovaný, ne jako živé sledování.
Před zveřejněním je nutná kontrola aktuálnosti a podmínek užití jízdního řádu,
ověření hranic časových intervalů a půlnoci a vizuální kontrola tras v mapě.

### Obnova existující mapy před integrací

Místní záloha Vranje obsahuje konfiguraci města, data Overture, schválené modely
a soukromá metadata modelů, ale ne dlaždice ani závislosti. Její návod upozorňuje
na tehdy nepushnutou místní revizi kódu. Samotná obnova městských souborů proto
nezaručuje přesně stejný výsledek.

Před stavbou ověřit dostupnost potřebného kódu globálního datového profilu
(PR #3) a kompatibilitu zálohy. Potřebné ignorované vstupy obnovovat pouze do
izolovaného worktree, zachovat existující soubory i schválení a před spuštěním
prohlédnout vlastní programové soubory. Soukromé podklady a obsah zálohy
necommitovat. Městská data a schválené modely byly v pracovním worktree obnovené beze změny
uživatelských schválení. Soukromé soubory zůstávají ignorované.
