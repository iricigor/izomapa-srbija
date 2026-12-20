import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import '../doplnky/jizdni_rady/schedule.js';

const { active, civil, prepare, position } = globalThis.IzomapaSchedule;
const outbound = { days: [0, 1, 2, 3, 4], start: 35100, entry: 36000, exit: 36300, end: 36300 };
assert.equal(active(outbound, { day: 0, seconds: 35099 }), null);
assert.equal(active(outbound, { day: 0, seconds: 35100 }), 0);
assert.equal(active(outbound, { day: 0, seconds: 35999 }), 0);
assert.equal(active(outbound, { day: 0, seconds: 36150 }), 0.5);
assert.equal(active(outbound, { day: 0, seconds: 36300 }), null);
assert.equal(active(outbound, { day: 5, seconds: 36150 }), null);

const inbound = { days: [5], start: 86340, entry: 86340, exit: 86460, end: 87360 };
assert.equal(active(inbound, { day: 6, seconds: 0 }), 0.5);
assert.equal(active(inbound, { day: 6, seconds: 60 }), 1);
assert.equal(active(inbound, { day: 6, seconds: 959 }), 1);
assert.equal(active(inbound, { day: 6, seconds: 960 }), null);
assert.equal(active({ days: [0], start: -600, entry: 300, exit: 600, end: 600 },
  { day: 6, seconds: 85800 }), 0);

const shape = prepare({ points: [[0, 0], [10, 0], [10, 10]] });
assert.deepEqual(position(shape, 0), { x: 0, y: 0, dx: 10, dy: 0 });
assert.deepEqual(position(shape, 0.75), { x: 10, y: 5, dx: 0, dy: 10 });
assert.deepEqual(position(shape, 1), { x: 10, y: 10, dx: 0, dy: 10 });

assert.equal(civil(Date.parse('2026-12-20T23:05:00Z'), 'Europe/Belgrade').day, 0);
assert.equal(civil(Date.parse('2026-12-20T23:05:00Z'), 'Europe/Belgrade').seconds, 300);
assert.equal(civil(Date.parse('2026-07-24T22:05:00Z'), 'Europe/Belgrade').day, 5);
assert.equal(civil(Date.parse('2026-07-24T22:05:00Z'), 'Europe/Belgrade').seconds, 300);
console.log('jizdni_rady: schedule, midnight, DST and positions OK');

const elements = [];
let traffic = true, epoch = Date.parse('2026-07-20T10:00:00+02:00');
let plugin, frame, click, fetches = 0, errors = 0, unsubscribed = 0;
const draws = [], signals = [];
const data = { chunks: { '0_0': '0_0.json' }, half: 10, timezone: 'Europe/Belgrade',
  estimate: { road_kmh: 50, map_kmh: 30 }, source: 'https://example.org/source.pdf' };
const api = {
  registerPlugin: (_, instance) => { plugin = instance; },
  getPluginData: () => data,
  getUiSlot: () => ({ append() {} }),
  onFrame: fn => { frame = fn; return () => { unsubscribed++; }; },
  onMapClick: fn => { click = fn; return () => { unsubscribed++; }; },
  toImg: (x, y) => [x, y], gz: () => 0,
  drawBus: p => { draws.push(p); return [p.x, p.y]; },
};
const document = {
  getElementById: () => ({ checked: traffic }),
  createElement(tag) {
    const element = { tag, children: [], append(...items) { this.children.push(...items); },
      setAttribute() {}, remove() { this.removed = true; } };
    elements.push(element); return element;
  },
};
vm.runInNewContext(fs.readFileSync(new URL('../doplnky/jizdni_rady/jizdni_rady.js', import.meta.url), 'utf8'), {
  window: { Izomapa: api }, globalThis: { IzomapaSchedule: globalThis.IzomapaSchedule },
  document, AbortController, Date: class extends Date { static now() { return epoch; } },
  console: { error() { errors++; } },
  async fetch(url, options) {
    fetches++; signals.push(options.signal);
    if (url.endsWith('fail.json')) throw new Error('offline');
    return { ok: true, async json() { return {
      shapes: [{ id: 'shape', points: [[0, 0], [10, 0]] }],
      trips: [{ ...outbound, id: 'bus', name: 'A — B', shape_id: 'shape', departure: 36000 }],
    }; } };
  },
});
plugin.onInit();
const view = { sx: 0.1, cw: 900, ch: 600, vis: () => true, toScreen: (x, y) => [x, y] };
frame(null, view);
assert.equal(fetches, 0, 'zoomed out must not load or draw');
view.sx = 0.5; traffic = false;
frame(null, view);
assert.equal(fetches, 0, 'disabled traffic must not load');
traffic = true;
frame(null, view);
await new Promise(resolve => setImmediate(resolve));
frame(null, view);
assert.equal(fetches, 1, 'shared square is only fetched once');
assert.equal(draws.length, 1);
assert.equal(click({ screenX: 0, screenY: 0 }), true);
const selection = elements.find(e => e.textContent?.includes('polazak'));
epoch += 1000;
frame(null, view);
assert.ok(selection.textContent.includes('A — B'), 'selected bus survives the status refresh');
data.chunks['1_0'] = 'fail.json';
frame(null, view);
await new Promise(resolve => setImmediate(resolve));
epoch += 1000;
frame(null, view);
assert.equal(errors, 1);
assert.equal(fetches, 2, 'failed square is not retried every frame');
assert.ok(elements.some(e => e.textContent?.includes('Greška')), 'load error remains visible');
plugin.onDestroy();
assert.equal(unsubscribed, 2);
assert.ok(signals.every(signal => signal.aborted));
assert.ok(elements.find(e => e.tag === 'details').removed);
console.log('jizdni_rady: lazy loading, traffic gating, clicks, errors and cleanup OK');
