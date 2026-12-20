// Pure calendar/position helpers, also exercised by Node tests.
(() => {
  function civil(epoch, timezone) {
    const parts = new Intl.DateTimeFormat('en-GB', { timeZone: timezone, year: 'numeric', month: '2-digit',
      day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' }).formatToParts(new Date(epoch));
    const p = Object.fromEntries(parts.map(v => [v.type, v.value]));
    const date = Date.UTC(+p.year, +p.month - 1, +p.day);
    return { day: (new Date(date).getUTCDay() + 6) % 7,
      seconds: +p.hour * 3600 + +p.minute * 60 + +p.second + ((epoch % 1000) + 1000) % 1000 / 1000 };
  }
  function active(trip, clock) {
    // The calendar belongs to the departure day, including early appearance
    // on the previous day and arrival after midnight.
    for (const offset of [-1, 0, 1]) {
      const seconds = clock.seconds - offset * 86400;
      if (trip.days.includes((clock.day + offset + 7) % 7) && seconds >= trip.start && seconds < trip.end)
        return Math.max(0, Math.min(1, (seconds - trip.entry) / (trip.exit - trip.entry)));
    }
    return null;
  }
  function prepare(shape) {
    const cum = [0];
    for (let i = 1; i < shape.points.length; i++)
      cum.push(cum[i - 1] + Math.hypot(shape.points[i][0] - shape.points[i - 1][0], shape.points[i][1] - shape.points[i - 1][1]));
    return { ...shape, cum };
  }
  function position(shape, fraction) {
    const s = fraction * shape.cum.at(-1);
    let lo = 0, hi = shape.points.length - 1;
    while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (shape.cum[mid] <= s) lo = mid; else hi = mid; }
    const a = shape.points[lo], b = shape.points[hi], d = shape.cum[hi] - shape.cum[lo];
    const f = d ? (s - shape.cum[lo]) / d : 0;
    return { x: a[0] + (b[0] - a[0]) * f, y: a[1] + (b[1] - a[1]) * f, dx: b[0] - a[0], dy: b[1] - a[1] };
  }
  globalThis.IzomapaSchedule = { civil, active, prepare, position };
})();
