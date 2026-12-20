import json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VZOR = json.loads((ROOT / 'priklady/mesto.json').read_text(encoding='utf-8'))
ENV = {**{k: v for k, v in os.environ.items() if k != 'IZO_MESTO'}, 'PYTHONPATH': str(ROOT), 'PYTHONUTF8': '1'}


def spust(d, m, args):
    (d / 'mesto.json').write_text(json.dumps(m, ensure_ascii=False), encoding='utf-8')
    return subprocess.run([sys.executable, *args], cwd=d, env=ENV, capture_output=True, text=True, encoding='utf-8')


class GeoTest(unittest.TestCase):
    """geo.py při načtení mesto.json: srozumitelná chyba místo KeyError nebo pádu až v dzi.py"""
    def chyba(self, m, *hledej):
        with tempfile.TemporaryDirectory() as td:
            r = spust(Path(td), m, ['-c', 'import geo'])
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn('Traceback', r.stderr)
        for h in hledej: self.assertIn(h, r.stderr)

    def test_platny(self):
        with tempfile.TemporaryDirectory() as td:
            r = spust(Path(td), VZOR, ['-c', 'import geo; print(len(geo.CHUNKS))'])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), str(len(VZOR['ctverce'])))

    def test_chybi_klice(self):
        self.chyba({k: v for k, v in VZOR.items() if k not in ('href', 'dno')}, 'href', 'dno')
        self.chyba({**VZOR, 'stred': None}, 'stred')

    def test_chybi_stred_mapy(self):
        self.chyba({**VZOR, 'ctverce': [c for c in VZOR['ctverce'] if c != [0, 0]]}, '[0, 0]')

    def test_duplicitni_ctverec(self):
        self.chyba({**VZOR, 'ctverce': VZOR['ctverce'] + [[1, 0]]}, '(1, 0)')

    def test_datovy_profil(self):
        for m, expected in [(VZOR, 'cuzk'), ({**VZOR, 'datovy_profil': 'global'}, 'global')]:
            with tempfile.TemporaryDirectory() as td:
                r = spust(Path(td), m, ['-c', 'import geo; print(geo.DATA_PROFILE)'])
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.strip(), expected)
        self.chyba({**VZOR, 'datovy_profil': 'typo'}, 'datovy_profil', 'typo')


@unittest.skipUnless(shutil.which('sh'), 'Vyžaduje sh (na Windows Git Bash)')
class BuildProfileTest(unittest.TestCase):
    def test_build_steps(self):
        for profile in ('cuzk', 'global'):
            with self.subTest(profile=profile), tempfile.TemporaryDirectory() as td:
                d = Path(td)
                shutil.copy(ROOT / 'postav.sh', d)
                activate = d / '.venv/Scripts/activate'
                activate.parent.mkdir(parents=True)
                activate.write_text('''python() {
  if [ "$1" = "-c" ]; then printf '%s\\n' "$TEST_PROFILE";
  else printf '%s\\n' "$*" >> calls.log; fi
}
node() { printf 'node %s\\n' "$*" >> calls.log; }
''', encoding='utf-8')
                for name in ('render_par.sh', 'vanoce.sh'):
                    f = d / name
                    f.write_text(f'#!/bin/sh\necho {name} >> calls.log\n', encoding='utf-8')
                    f.chmod(0o755)
                r = subprocess.run(['sh', 'postav.sh'], cwd=d, env={**ENV, 'TEST_PROFILE': profile},
                                   capture_output=True, text=True, encoding='utf-8')
                self.assertEqual(r.returncode, 0, r.stderr)
                calls = (d / 'calls.log').read_text(encoding='utf-8').splitlines()
                for step in ('fetch_data.py --vse', 'render_par.sh', 'overlay.py', 'build_html.py'):
                    self.assertIn(step, calls)
                for step in ('dmp_fetch.py', 'dmp_vysky.py', 'nastroje/les.py', 'nastroje/zabaged.py',
                             'nastroje/pole.py', 'nastroje/pole_cesty.py'):
                    self.assertEqual(step in calls, profile == 'cuzk', step)


class BuildHtmlTest(unittest.TestCase):
    def postav(self, m):
        td = tempfile.TemporaryDirectory(); self.addCleanup(td.cleanup); d = Path(td.name)
        shutil.copytree(ROOT / 'web', d / 'web', ignore=shutil.ignore_patterns('__pycache__'))
        r = spust(d, m, [str(ROOT / 'build_html.py')])
        return r, (d / 'site/index.html').read_text(encoding='utf-8') if r.returncode == 0 else ''

    def test_chybi_texty(self):
        r, _ = self.postav({**{k: v for k, v in VZOR.items() if k != 'podtitul'}, 'h1': 'Chrastava'})
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn('Traceback', r.stderr)
        self.assertIn('podtitul', r.stderr); self.assertIn('h1', r.stderr)

    def test_dalsi_zdroje(self):
        r, page = self.postav({**VZOR, 'dalsi_zdroje': ['Kronika obce', None, {'text': 'Zlý', 'url': 'javascript:alert(1)'},
                                                         {'url': 'https://example.cz/pasport'}, {'text': 'Technická mapa', 'url': 'https://example.cz/tm'}]})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(', Kronika obce', page)
        self.assertNotIn('javascript:alert', page); self.assertIn(', Zlý', page)
        self.assertIn('<a href="https://example.cz/pasport" target="_blank" rel="noopener">https://example.cz/pasport</a>', page)
        self.assertIn('<a href="https://example.cz/tm" target="_blank" rel="noopener">Technická mapa</a>', page)

    def test_zdroj_mhd(self):
        mhd = {'gtfs': 'https://example.cz/gtfs.zip', 'zdroj': 'DPMX'}
        r, page = self.postav({**VZOR, 'mhd': {**mhd, 'zdroj_url': 'https://example.cz/'}})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('jízdní řády MHD © <a href="https://example.cz/" target="_blank" rel="noopener">DPMX</a>', page)
        r, page = self.postav({**VZOR, 'mhd': mhd})        # bez zdroj_url: dřív KeyError
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('jízdní řády MHD © DPMX', page)

    def test_srpska_stranica_i_ocuvani_podaci(self):
        m = {**VZOR, 'jazyk': 'sr-Latn', 'nazev': 'Prijepolje', 'titulek': 'Izometrijska mapa Prijepolje',
             'h1': ['Izometrijska mapa', 'Prijepolje'], 'podtitul': 'Prijepolje — otvoreni podaci',
             'popis': 'Priče o mestima: Čaršija & Šarampov', 'pocasi': True, 'vitr': True, 'letadla': True}
        r, page = self.postav(m)
        self.assertEqual(r.returncode, 0, r.stderr)
        for text in ('<html lang="sr-Latn">', '"inLanguage": "sr-Latn"', 'content="sr_RS"',
                     '>Pretraga</label>', '>Godišnje doba</p>', '>Proleće</button>',
                     'placeholder="Ulica, adresa ili mesto"', 'aria-label="Podeli ovaj pogled"',
                     '> Dim iz&nbsp;dimnjaka</label>', '>Prijavi netačnost</summary>',
                     'vremenske prilike i vetar ©', ', avioni ©',
                     'Prijepolje — otvoreni podaci', 'Čaršija &amp; Šarampov',
                     'href="https://github.com/adamklatovsky/izomapa"', 'OpenStreetMap', 'CC BY 4.0'):
            with self.subTest(text=text): self.assertIn(text, page)
        for text in ('>Hledat<', '>Roční období<', '>Načítám mapu…<', 'aria-label="Zavřít"'):
            self.assertNotIn(text, page)

    def test_datove_zdroje(self):
        r, page = self.postav(VZOR)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('les a&nbsp;pole z&nbsp;dat ČÚZK', page)
        self.assertIn('https://geoportal.cuzk.cz/', page)
        r, page = self.postav({**VZOR, 'datovy_profil': 'global'})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn('ČÚZK', page)
        self.assertNotIn('https://geoportal.cuzk.cz/', page)
        self.assertIn('Chybějící výšky, tvary a&nbsp;barvy střech jsou odhadované', page)
        self.assertIn('https://registry.opendata.aws/terrain-tiles/', page)
        self.assertIn('https://github.com/adamklatovsky/izomapa', page)


if __name__ == '__main__': unittest.main()
