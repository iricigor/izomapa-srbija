(() => {
  const ID = 'jizdni_rady', api = window.Izomapa, schedule = globalThis.IzomapaSchedule;
  if (!api || !schedule) throw new Error('jizdni_rady: chybí API nebo kalendář');
  let stopFrame, stopClick, panel;
  api.registerPlugin(ID, {
    onInit() {
      const data = api.getPluginData(ID), shapes = new Map(), trips = new Map(), requests = new Map();
      let destroyed = false, drawn = [], selected = [], second = null, loaded = 0, clock, clockEpoch, failure = '';
      const slot = api.getUiSlot();
      panel = document.createElement('details');
      const title = document.createElement('summary');
      title.textContent = 'Planirani autobusi';
      panel.append(title);
      const note = document.createElement('p');
      note.textContent = 'Planirani/procenjeni položaji, ne uživo. Datum važenja reda vožnje nije potvrđen. '
        + `Dolazak je procenjen iz dužine puta (${data.estimate.road_kmh} km/h); u mapi ${data.estimate.map_kmh} km/h.`;
      panel.append(note);
      const link = document.createElement('a');
      link.href = data.source; link.textContent = 'Kavim Jedinstvo — izvor reda vožnje';
      link.target = '_blank'; link.rel = 'noopener'; panel.append(link);
      const status = document.createElement('p'); status.setAttribute('role', 'status'); panel.append(status);
      const selection = document.createElement('p'); selection.hidden = true; panel.append(selection);
      slot.append(panel);
      async function load(key) {
        if (requests.has(key)) return;
        const controller = new AbortController(); requests.set(key, controller);
        try {
          const response = await fetch(`doplnky/${ID}/${data.chunks[key]}`, { signal: controller.signal });
          if (!response.ok) throw new Error(`HTTP ${response.status}`);
          const local = await response.json();
          if (destroyed) return;
          for (const shape of local.shapes) if (!shapes.has(shape.id)) shapes.set(shape.id, schedule.prepare(shape));
          for (const trip of local.trips) trips.set(trip.id, trip);
          loaded++; second = null;
        } catch (error) {
          if (error.name === 'AbortError') return;
          console.error('jizdni_rady: načtení čtverce selhalo', key, error);
          failure = `Greška pri učitavanju autobusa (${key}). Ponovo otvorite mapu. `;
          status.textContent = failure;
        }
      }
      stopFrame = api.onFrame((ctx, view) => {
        drawn = [];
        if (view.sx <= 0.12 || !document.getElementById('l-traffic')?.checked || destroyed) return;
        for (const key of Object.keys(data.chunks)) {
          const [i, j] = key.split('_').map(Number), r = data.half;
          const corners = [[i * 2 * r - r, j * 2 * r - r], [i * 2 * r + r, j * 2 * r - r],
            [i * 2 * r + r, j * 2 * r + r], [i * 2 * r - r, j * 2 * r + r]]
            .map(([x, y]) => view.toScreen(...api.toImg(x, y, api.gz(x, y))));
          const xs = corners.map(p => p[0]), ys = corners.map(p => p[1]);
          if (Math.max(...xs) > -150 && Math.min(...xs) < view.cw + 150 && Math.max(...ys) > -150 && Math.min(...ys) < view.ch + 150) load(key);
        }
        const epoch = Date.now(), tick = Math.floor(epoch / 1000);
        if (second !== tick) {
          second = tick;
          clock = schedule.civil(epoch, data.timezone); clockEpoch = epoch;
          selected = [];
          for (const trip of trips.values()) {
            const f = schedule.active(trip, clock);
            if (f !== null) selected.push(trip);
          }
          status.textContent = `${failure}Aktivni zapisi: ${selected.length}. Učitani delovi mape: ${loaded}.`;
        }
        const items = [];
        const currentClock = { day: clock.day, seconds: clock.seconds + (epoch - clockEpoch) / 1000 };
        for (const trip of selected) {
          const shape = shapes.get(trip.shape_id);
          const f = schedule.active(trip, currentClock);
          if (f === null) continue;
          const p = schedule.position(shape, f);
          const image = api.toImg(p.x, p.y, api.gz(p.x, p.y));
          if (!view.vis(...image, 80)) continue;
          items.push({ trip, p, image });
        }
        items.sort((a, b) => a.image[1] - b.image[1]);
        for (const item of items.slice(0, view.eco ? 30 : 100)) {
          const image = api.drawBus(item.p, view);
          drawn.push({ trip: item.trip, screen: view.toScreen(...image) });
        }
      }, { layer: 'world' });
      stopClick = api.onMapClick(event => {
        const hit = drawn.find(item => Math.hypot(item.screen[0] - event.screenX, item.screen[1] - event.screenY) < 22);
        if (!hit) return false;
        panel.open = true;
        selection.hidden = false;
        selection.textContent = `${hit.trip.name} — polazak ${new Date(hit.trip.departure * 1000).toISOString().slice(11, 16)}; `
          + 'dolazak i položaj procenjeni, ne uživo.';
        return true;
      }, { priority: 5 });
      this.cleanup = () => { destroyed = true; for (const c of requests.values()) c.abort(); };
    },
    onDestroy() { this.cleanup?.(); stopFrame?.(); stopClick?.(); panel?.remove(); },
  });
})();
