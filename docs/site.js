/* Draws the figures from data/site.js. No libraries. */
(() => {
const P = window.PLAYBOOK, INK = "#2b2530", ROAD = "#f7d3db", UNDER = "#cab2c6", WATER = "#a5acd3", RED = "#d4552f";
const $ = id => document.getElementById(id);
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const r1 = v => Math.round(v * 10) / 10;
const clock = m => `${((Math.floor(m / 60) + 11) % 12) + 1}:${String(m % 60).padStart(2, "0")}\u00a0${m < 720 ? "am" : "pm"}`;
const tie = s => s.replace(/(\d+(?:th)?) (am|pm|St|km|m)\b/g, "$1\u00a0$2");                    /* keep "8 am" and "14th St" on one line */
const hourName = h => h === 12 ? "noon" : h === 24 ? "midnight" : `${h % 12} ${h < 12 ? "am" : "pm"}`;
const MONTHS = "January February March".split(" ");
const dateName = d => `${+d.slice(8)} ${MONTHS[+d.slice(5, 7) - 1]} ${d.slice(0, 4)}`;
const size = el => [el.clientWidth, el.clientHeight];

/* a small repeatable random, so the dots on the road never jump */
const random = seed => () => (seed = (seed * 16807) % 2147483647) / 2147483647;

/* smooth line through points */
function curve(p) {
  let s = `M${r1(p[0][0])},${r1(p[0][1])}`;
  for (let i = 0; i < p.length - 1; i++) {
    const a = p[Math.max(0, i - 1)], b = p[i], c = p[i + 1], e = p[Math.min(p.length - 1, i + 2)], k = .16;
    s += `C${r1(b[0] + (c[0] - a[0]) * k)},${r1(b[1] + (c[1] - a[1]) * k)},${r1(c[0] - (e[0] - b[0]) * k)},${r1(c[1] - (e[1] - b[1]) * k)},${r1(c[0])},${r1(c[1])}`;
  }
  return s;
}

/* the pink road: upper edge = the count, thickness = only paint */
function road(points, thick, line, dots) {
  const n = points.length, t = i => thick * (1 - .5 * i / n);
  const low = points.map((p, i) => [p[0], p[1] + t(i)]), under = points.map((p, i) => [p[0], p[1] + t(i) * 1.3]);
  const back = q => "L" + q.slice().reverse().map(p => `${r1(p[0])},${r1(p[1])}`).join("L") + "Z";
  let s = `<path d="${curve(low)}${back(under)}" fill="${UNDER}"/><path d="${curve(points)}${back(low)}" fill="${ROAD}"/>` +
    `<path d="${curve(low)}" fill="none" stroke="${INK}" stroke-opacity=".7" stroke-width="${line * .6}"/><path d="${curve(points)}" fill="none" stroke="${INK}" stroke-width="${line}" stroke-linejoin="round"/>`;
  const rnd = random(11);
  for (let k = 0; k < dots; k++) {
    const i = Math.floor(rnd() * (n - 1)), p = points[i];
    s += `<circle cx="${r1(p[0] + rnd() * 9)}" cy="${r1(p[1] + 5 + rnd() * Math.max(1, t(i) - 9))}" r="${r1(.6 + rnd() * .7)}" fill="#5b4952"/>`;
  }
  return s;
}
const petal = (x, y, turn, k = 1) => `<path transform="translate(${r1(x)} ${r1(y)}) rotate(${Math.round(turn)}) scale(${k})" d="M0-5.6C4.7-4.1 4.9 2.6 1 5.5L0 3.9-1 5.5C-4.9 2.6-4.7-4.1 0-5.6Z" fill="#f3b3bf" stroke="${INK}" stroke-width=".9"/>`;
const flower = (x, y, k) => `<image href="art/flower.svg" x="${r1(x - k / 2)}" y="${r1(y - k / 2)}" width="${k}" height="${k}"/>`;
const text = (x, y, size, what, more = "") => `<text x="${r1(x)}" y="${r1(y)}" font-size="${size}" ${more}>${what}</text>`;
const hours = (x, y, small) => (small ? [6, 12, 18, 24] : [6, 9, 12, 15, 18, 21, 24]).map(h => text(x(h * 60), y, small ? 13 : 15, hourName(h), `text-anchor="${h === 24 ? "end" : "middle"}"`)).join("");

/* 1. the proof: the count of 30 March 2025 above 27 docks */
function drawProof() {
  const el = $("fig-proof"), [W, H] = size(el), small = W < 760, pad = small ? 20 : W * .06, base = H - (small ? 62 : 92), top = small ? 44 : W < 1080 ? 70 : H * .16;
  const x = m => pad + (m - 300) / 1140 * (W - 2 * pad), y = b => base - b * (base - top) / P.proof.top;
  const rise = P.proof.rise.slice(30), pts = rise.map((b, i) => [x(310 + 10 * i), y(b)]);
  pts.unshift([-10, y(rise[0])]); pts.push([W + 10, pts[pts.length - 1][1]]);
  const level = y(P.docks), xt = x(P.proof.top_at), xf = x(P.proof.first_over), f = small ? 13 : 15, xb = x(small ? 1180 : 1215);
  el.innerHTML = road(pts, small ? 20 : 34, small ? 1.6 : 2.2, small ? 70 : 170) +
    `<rect x="0" y="${r1(level)}" width="${W}" height="${r1(H - level)}" fill="${WATER}" fill-opacity=".78"/><line x1="0" x2="${W}" y1="${r1(level)}" y2="${r1(level)}" stroke="${INK}" stroke-width="1.5"/>` +
    text(xt, y(P.proof.top) - (small ? 12 : 16), small ? 30 : 46, P.proof.top, `class="s" text-anchor="middle"`) +
    `<path d="M${r1(xb - 8)},${r1(y(P.proof.top))}h8V${r1(level)}h-8" fill="none" stroke="${RED}" stroke-width="2"/><line x1="${r1(xt + (small ? 8 : 12))}" x2="${r1(xb - 8)}" y1="${r1(y(P.proof.top))}" y2="${r1(y(P.proof.top))}" stroke="${RED}" stroke-width="1.2" stroke-dasharray="2 5"/>` +
    text(xb - 14, level - (level - y(P.proof.top)) * .42, small ? 38 : 64, P.proof.top - P.docks, `class="s" text-anchor="end"`) +
    text(xb - 14, level - (level - y(P.proof.top)) * .42 + (small ? 20 : 26), f, small ? "taken out by hand" : "bikes taken out by hand, at least", `text-anchor="end"`) +
    `<circle cx="${r1(xf)}" cy="${r1(level)}" r="4" fill="${INK}"/>` + text(xf + 12, level + (small ? 20 : 25), f, small ? `${clock(P.proof.first_over)}, one too many` : `${clock(P.proof.first_over)}: one bike more than the docks can hold`) +
    (small ? "" : `<path d="M${r1(pad + 6)},${r1(level + 3)}h-6V${r1(y(0))}h6" fill="none" stroke="${INK}" stroke-width="1.4"/>`) + text(pad + (small ? 0 : 14), W < 1000 ? level + 19 : y(P.docks / 2) + 5, f, `${P.docks} docks`) +
    hours(x, H - (small ? 14 : 20), small);
}

/* 2. three springs, five weekends */
function drawTrees() {
  const el = $("fig-trees"), [W, H] = size(el), small = W < 440, left = 14, right = small ? 58 : 66, base = H - 34, top = 26;
  const x = p => left + 22 + (p - 1) / 4 * (W - left - right - 22), y = s => base - (s - 4) / 13 * (base - top);
  let s = `<line x1="0" x2="${W}" y1="${base}" y2="${base}" stroke="${INK}" stroke-width="1.2"/>`;
  [2, 9, 16, 23, 30].forEach((d, i) => s += text(x(i + 1), H - 10, small ? 13 : 15, i === 4 ? (small ? "30 Mar" : "30 March") : d, `text-anchor="middle"`));
  const years = { 2026: UNDER, 2025: UNDER, 2024: ROAD }, flowers = [];
  for (const year in { 2025: 1, 2026: 1 }) s += oneRoad(+year);
  s += oneRoad(2024);
  function oneRoad(year) {
    const w = P.weekends.filter(v => v.year === year), p = w.map(v => [x(v.position), y(v.share)]), last = w[w.length - 1], line = curve(p), wide = small ? 9 : 13;
    const k = w.find(v => v.peak); flowers.push(flower(x(k.position), y(k.share), small ? 28 : 38));
    return `<path d="${line}" fill="none" stroke="${INK}" stroke-width="${wide}" stroke-linecap="round" stroke-linejoin="round"/><path d="${line}" fill="none" stroke="${years[year]}" stroke-width="${wide - 3}" stroke-linecap="round" stroke-linejoin="round"/>` +
      text(x(last.position) + (small ? 18 : 26), y(last.share) + 5, small ? 13 : 16, year);
  }
  const mid = y => P.weekends.find(v => v.year === y && v.position === 3).share;
  s += flowers.join("") + text(x(3), y(mid(2024)) - 28, small ? 19 : 24, `${mid(2024)}%`, `class="s" text-anchor="middle"`) +
    text(x(3) - (small ? 22 : 34), y(mid(2026)) + (small ? 30 : 38), small ? 19 : 24, `${mid(2025)}% and ${mid(2026)}%`, `class="s"`);
  el.innerHTML = s;
}

/* 3. 588 other neighborhoods */
function drawOthers() {
  const el = $("fig-others"), [W, H] = size(el), lo = .62, hi = 1.72, x = v => 4 + (v - lo) / (hi - lo) * (W - 8), base = H - 28, step = 4, piles = {}, bin = v => Math.round(x(v) / step);
  P.otherRises.forEach(v => piles[bin(v)] = (piles[bin(v)] || 0) + 1);
  const up = Math.min(3.6, (base - 10) / Math.max(...Object.values(piles)));
  Object.keys(piles).forEach(c => piles[c] = 0);
  let s = `<line x1="0" x2="${W}" y1="${base}" y2="${base}" stroke="${INK}" stroke-width="1.2"/>`;
  P.otherRises.forEach(v => s += `<circle cx="${bin(v) * step}" cy="${r1(base - 3 - piles[bin(v)]++ * up)}" r="1.6" fill="${INK}" fill-opacity=".62"/>`);
  s += flower(x(P.basinRise), base - 17, 32) + text(Math.min(x(P.basinRise), W - 36), base - 42, 15, "The Basin", `text-anchor="middle"`) +
    [[.8, "−20%"], [1, "no change"], [1.2, "+20%"], [1.6, "+60%"]].map(([v, t]) => text(x(v), H - 8, 13, t, `text-anchor="middle"`)).join("");
  el.innerHTML = s;
}

/* 4. every March day */
function drawWhen() {
  const el = $("fig-when"), W = el.clientWidth, small = W < 760, pad = small ? 20 : W * .06, cell = (W - 2 * pad) / 31, k = small ? .92 : Math.min(1.5, W / 1100);
  const years = [2024, 2025, 2026], rows = years.map(y => P.march.filter(d => d.day.startsWith(y))), deep = P.docks * k + (small ? 8 : 12);
  let s = "", at = 0;
  rows.forEach((days, r) => {
    const high = Math.max(...days.map(d => d.out)) * k, level = at + high + (small ? 46 : 64), y = b => level - (b - P.docks) * k, floor = y(0);
    const x = (i, j) => pad + i * cell + j / 48 * cell;
    s += `<rect x="0" y="${r1(level)}" width="${W}" height="${r1(deep)}" fill="${WATER}" fill-opacity=".72"/>`;
    days.forEach((d, i) => {
      const p = d.rise.map((b, j) => `${r1(x(i, j + 1))},${r1(y(b))}`), shape = `M${r1(x(i, 0))},${r1(floor)}L${p.join("L")}L${r1(x(i, 48))},${r1(floor)}Z`, id = `c${r}-${i}`;
      s += `<path d="${shape}" fill="${ROAD}" fill-opacity=".6"/>`;
      if (d.out) s += `<clipPath id="${id}"><rect x="${r1(x(i, 0) - 2)}" y="0" width="${r1(cell + 4)}" height="${r1(level)}"/></clipPath><g clip-path="url(#${id})"><path d="${shape}" fill="${ROAD}" stroke="${INK}" stroke-width="${small ? 1.2 : 1.8}" stroke-linejoin="round"/></g>`;
    });
    s += `<line x1="0" x2="${W}" y1="${r1(level)}" y2="${r1(level)}" stroke="${INK}" stroke-width="1.4"/>`;
    days.forEach((d, i) => {
      const n = i + 1, mid = x(i, 24), prev = days[i - 1], next = days[i + 1], near = o => cell < 30 && o && o.out && (o.out > d.out || Math.abs(o.out - d.out) * k < 15);
      if (d.out) s += text(near(prev) ? mid - 4 : near(next) ? mid + 4 : mid, y(d.out + P.docks) - 8, small ? 15 : 23, d.out, `class="s" text-anchor="${near(prev) ? "start" : near(next) ? "end" : "middle"}"`);
      if (small ? [1, 10, 20, 31].includes(n) : true) s += text(mid, level + deep + (small ? 15 : 19), small ? 12 : 14, n, `text-anchor="middle" ${d.weekend && !small ? `font-weight="700"` : `fill-opacity=".8"`}`);
      if (d.day === P.peakBloom[years[r]]) s += flower(mid - (!small && near(next) ? 16 : 0), level - (small ? 12 : 18) - (d.out ? d.out * k + (small ? 24 : 34) : 0), small ? 20 : 30);
    });
    s += text(pad, level - (small ? 10 : 14), small ? 20 : 30, years[r], `class="s"`);
    at = level + deep + (small ? 20 : 26);
  });
  const xf = pad + 19 * cell;
  s = `<line x1="${r1(xf)}" x2="${r1(xf)}" y1="${small ? 20 : 28}" y2="${r1(at)}" stroke="${INK}" stroke-width="1.2" stroke-dasharray="2 5"/>` + s + text(xf - 8, small ? 24 : 34, small ? 13 : 15, small ? "festival opens" : "20 March, the festival opens", `text-anchor="end"`);
  const yb = r1(Math.max(...rows[0].map(d => d.out)) * k + (small ? 46 : 64)), xb = pad + 16.5 * cell;
  s += text(small ? xf - 8 : xb, yb - (small ? 26 : 40), small ? 13 : 15, "peak bloom", `text-anchor="${small ? "end" : "middle"}"`);
  el.setAttribute("height", Math.ceil(at)); el.style.height = Math.ceil(at) + "px"; el.innerHTML = s;
}

/* 5. the plans, one petal for 100 failed trips; the four plans left out are in METHODS */
function writePlans() {
  const skip = ["One van for all stations, 14th St first, 10 am to 5 pm", "One van parked at 14th St, 10 am to 5 pm", "The run sheet, but on quiet days all stations until 5 pm", "The run sheet and a staffed corral"];
  const names = { "One van for all stations, 14th St first, 8 am to 8 pm": "One van, 14th St first, 8 am to 8 pm", "The run sheet: the parked van, home at 1 pm on quiet days": "The run sheet: one van parked at 14th St, home at 1 pm on quiet days" };
  $("plan-rows").innerHTML = P.plans.filter(p => !skip.includes(p.name)).map(p => `<tr${p.name.startsWith("The run sheet:") ? ` class="ours"` : ""}><td>${tie(names[p.name] || p.name)}</td>` +
    `<td><div class="row"><span class="petals" style="--n:${p.failed / 100}"></span></div></td><td>${p.failed.toLocaleString("en-US")}</td>` +
    `<td><span class="wide">${p.hours || ""}</span><span class="small">${p.hours ? `${p.hours} hours, ${p.perHour} trip${p.perHour === 1 ? "" : "s"} kept per hour` : "no van"}</span></td><td><span class="wide">${p.perHour || ""}</span></td></tr>`).join("");
}

/* 6. every rack a blossom, one petal for 10 failed trips. The shore of the Tidal Basin is drawn roughly, in km from 14th St. */
const BASIN = [[-.66, -.2], [-.53, -.2], [-.38, -.29], [-.24, -.45], [-.13, -.6], [-.1, -.66], [-.24, -.71], [-.4, -.74], [-.53, -.82], [-.7, -.95], [-.88, -.78], [-.99, -.56], [-1, -.34], [-.87, -.2]];
function drawMaps() {
  const racks = P.racks.filter(r => r.y > -1.9);                     /* the three racks across the river are left out */
  const lo = [Math.min(...racks.map(r => r.x)), Math.min(...racks.map(r => r.y))], hi = [Math.max(...racks.map(r => r.x)), Math.max(...racks.map(r => r.y))];
  for (const [id, key] of [["map-nobody", "nobody"], ["map-sheet", "sheet"]]) {
    const el = $(id), W = el.clientWidth, small = W < 440, pad = W * (small ? .05 : .07), k = (W - 2 * pad) / (hi[0] - lo[0]), H = (hi[1] - lo[1]) * k + 2 * pad, f = small ? 13 : 15, c = k * .0205;
    const x = r => pad + (r.x - lo[0]) * k, y = r => pad + (hi[1] - r.y) * k, home = racks.find(r => !r.x && !r.y), next = racks.find(r => r.name.startsWith("Smithsonian")), big = small ? 20 : 28, aside = small ? 7 : 0, beside = small ? -5 : 6;
    const shore = BASIN.map(([e, n]) => [x({ x: e }), y({ y: n })]);
    let s = `<path d="${curve([...shore, shore[0]])}Z" fill="${WATER}" fill-opacity=".5"/>` +
      (small ? text(x({ x: -.66 }), y({ y: -.44 }), f, "Tidal", `text-anchor="middle"`) + text(x({ x: -.66 }), y({ y: -.6 }), f, "Basin", `text-anchor="middle"`) : text(x({ x: -.63 }), y({ y: -.5 }), f, "Tidal Basin", `text-anchor="middle"`));
    if (key === "sheet") s += `<circle cx="${r1(x(home))}" cy="${r1(y(home))}" r="${r1(k)}" fill="none" stroke="${RED}" stroke-width="1.4" stroke-dasharray="2 5"/>` + text(x(home) + k * .72, y(home) - k * .74, f, "1 km", `style="fill:#b5421f"`);
    racks.slice().sort((p, q) => p[key] - q[key]).forEach(r => {
      s += `<circle cx="${r1(x(r))}" cy="${r1(y(r))}" r="2" fill="${INK}"/>`;
      for (let i = Math.round(r[key] / 10); i > 0; i--) { const turn = i * 137.508, far = c * Math.sqrt(i + .6), t = turn / 57.296; s += petal(x(r) + far * Math.sin(t), y(r) - far * Math.cos(t), turn, c / 4.1); }
    });
    if (key === "sheet") s += `<circle cx="${r1(x(home))}" cy="${r1(y(home))}" r="${small ? 5 : 7}" fill="${RED}" stroke="${INK}" stroke-width="1.2"/>`;
    const radius = r => c * Math.sqrt(r[key] / 10 + 1) + 5, label = (r, what, down, over = 0) => text(x(r) + over, y(r) + down, f, what, `text-anchor="middle"`);
    s += text(x(home) + aside, y(home) + radius(home) + big * .78, big, home[key], `class="s" text-anchor="middle"`) + label(home, "14th St", radius(home) + big * .78 + f + 3, aside) +
      text(x(next) + beside, y(next) - radius(next) - f - 2, big * .8, next[key], `class="s" text-anchor="middle"`) + text(x(next) + beside, y(next) - radius(next), f, "12th St", `text-anchor="middle"`);
    for (const name of ["Jefferson Memorial", "Lincoln Memorial"]) s += label(racks.find(r => r.name === name), name, small ? 24 : 32, small ? -16 : 0);
    el.style.height = Math.ceil(H) + "px"; el.innerHTML = s;
  }
}

/* 7. send the van home */
const home = { out: 1020, km: "2", day: P.home.findIndex(d => d.day === P.proof.day), touched: false };
const riders = w => w.reduce((t, [, n]) => t + n, 0), misses = D => D.van[home.km].refused[home.out], loads = D => D.van[home.km].loads.filter(l => l[0] < home.out);
function scene(D, W, H, o) {
  const x = m => o.pad + (m - 300) / 1140 * (W - 2 * o.pad), y = b => o.base - b * (o.base - o.top) / 184;
  const pts = D.road.map((b, i) => [x(310 + 10 * i), y(b)]);
  pts.unshift([x(300) - (o.pad ? o.pad + 10 : 0), y(D.road[0])]); if (o.pad) pts.push([W + 10, pts[pts.length - 1][1]]);
  let room = P.docks, line = `M-5,${r1(y(room))}`, steps = "";
  for (const [m, n] of loads(D)) { line += `H${r1(x(m))}`; steps += `<line x1="${r1(x(m))}" x2="${r1(x(m))}" y1="${r1(y(room))}" y2="${r1(y(room += n))}" stroke="${RED}" stroke-width="${o.line * 1.6}"/>`; line += `V${r1(y(room))}`; }
  line += `H${W + 5}`;
  return { x, y, pts, svg: road(pts, o.thick, o.line, o.dots) + `<path d="${line}V${H + 5}H-5Z" fill="${WATER}" fill-opacity=".7"/><path d="${line}" fill="none" stroke="${INK}" stroke-width="${o.line * .75}"/>${steps}`,
    level: m => y(loads(D).reduce((t, l) => l[0] <= m ? t + l[1] : t, P.docks)) };
}
function drawHome() {
  const el = $("fig-home"), [W, H] = size(el), small = W < 760, D = P.home[home.day], n = riders(misses(D)), all = loads(D);
  const o = { pad: small ? 20 : W * .06, base: H - (small ? 44 : 58), top: H * (small ? .42 : W < 1400 ? .36 : .22), thick: small ? 18 : 32, line: small ? 1.5 : 2.1, dots: small ? 60 : 150 };
  const v = scene(D, W, H, o), f = small ? 13 : 15, rnd = random(5);
  let s = v.svg;
  for (const [bin, many] of misses(D)) for (let j = 0; j < many; j++) s += petal(v.x(305 + 10 * bin) + (rnd() - .5) * 4, v.level(305 + 10 * bin) + (small ? 9 : 12) + j * (small ? 9.5 : 12.5), rnd() * 70 - 35, small ? .85 : 1.15);
  const i = Math.round((home.out - 300) / 10), p = v.pts[i], a = v.pts[Math.max(0, i - 4)], b = v.pts[Math.min(v.pts.length - 1, i + 4)], z = small ? 52 : 82;
  const lean = Math.max(-34, Math.min(14, Math.atan2(b[1] - a[1], b[0] - a[0]) * 57.3));
  s += `<line x1="${r1(p[0])}" x2="${r1(p[0])}" y1="${r1(p[1])}" y2="${o.base + 6}" stroke="${RED}" stroke-width="1.6" stroke-dasharray="2 5"/><image href="art/rider.png" width="${z}" height="${z}" x="${r1(p[0] - z / 2)}" y="${r1(p[1] - z * .86)}" transform="rotate(${r1(lean)} ${r1(p[0])} ${r1(p[1])})"/>`;
  if (!home.touched) s += text(p[0], Math.min(p[1] - z - 2, ...v.pts.filter(q => Math.abs(q[0] - p[0]) < (small ? 84 : 100)).map(q => q[1] - (small ? 14 : 20))), f, "drag to send the van home", `text-anchor="middle" style="fill:#b5421f"`);
  const wide = W >= 1280, name = small ? 56 : 66;                      /* "27 docks": inside the bracket, or on the line where that is low */
  const docks = wide ? v.y(P.docks / 2) + 2 : Math.min(v.y(P.docks), ...v.pts.filter(q => q[0] > o.pad - 4 && q[0] < o.pad + name).map(q => q[1])) - 6;
  if (all.length) {                                                   /* left of the first step, above the water and the road */
    const right = Math.min(v.x(all[0][0]) - 10, p[0] - z / 2 - 6), red = `text-anchor="end" style="fill:#b5421f"`;
    const left = right - (small ? 66 : 172), over = Math.min(!wide && left < o.pad + name + 6 ? docks - f + 5 : W, v.y(P.docks), ...v.pts.filter(q => q[0] < right + 8 && q[0] > left).map(q => q[1])) - 9;
    s += text(right, over - f * 1.3, f, `${all.length} load${all.length === 1 ? "" : "s"},`, red) + text(right, over, f, `${all.reduce((t, l) => t + l[1], 0)} bikes${small ? "" : " to the depot"}`, red);
  }
  s += `<path d="M${r1(o.pad + 6)},${r1(v.y(P.docks) + 2)}h-6V${r1(v.y(0))}h6" fill="none" stroke="${INK}" stroke-width="1.4"/>` + text(wide ? o.pad + 13 : o.pad, docks, f, `${P.docks} docks`) +
    hours(v.x, H - (small ? 14 : 20), small);
  el.innerHTML = s;
  $("home-day").textContent = `14th St & Jefferson Dr, ${dateName(D.day)}`;
  $("h-home").innerHTML = `If the van stays until <b>${clock(home.out)}</b>, <b>${n} rider${n === 1 ? "" : "s"}</b> ${n === 1 ? "finds" : "find"} no dock or no bike.`;
  document.querySelectorAll(".switch button").forEach(b => b.setAttribute("aria-pressed", b.dataset.km === home.km));
  const sum = P.home.reduce((t, d) => t + riders(misses(d)), 0), never = P.home.reduce((t, d) => t + riders(d.never), 0);
  $("home-total").innerHTML = `The same van on all 12 festival weekend days: <b>${sum} riders</b>. With no van: ${never}.`;
  $("home-days").innerHTML = P.home.map((d, k) => `<button type="button" data-day="${k}" aria-label="${dateName(d.day)}: ${riders(misses(d))} rider${riders(misses(d)) === 1 ? "" : "s"}" aria-pressed="${k === home.day}"><svg viewBox="0 0 170 66" preserveAspectRatio="none" aria-hidden="true">${scene(d, 170, 66, { pad: 0, base: 62, top: 4, thick: 8, line: 1.1, dots: 0 }).svg}</svg><span><b>${riders(misses(d))}</b>${dateName(d.day).replace("March", "Mar")}</span></button>`).join("");
  $("home-time").value = home.out; $("home-time").setAttribute("aria-valuetext", `${clock(home.out)}, ${n} rider${n === 1 ? "" : "s"}`);
}
/* the pointer moves the rider on the clock of the picture; the range input is for the keyboard */
const fig = $("fig-home"); let grab = 0, from = null;
const clockLine = () => { const W = fig.clientWidth, pad = W < 760 ? 20 : W * .06; return [fig.getBoundingClientRect().left + pad, W - 2 * pad]; };
const follow = e => { const [left, w] = clockLine(); home.touched = true; home.out = Math.max(660, Math.min(1320, Math.round((300 + (e.clientX - grab - left) / w * 1140) / 30) * 30)); drawHome(); };
fig.addEventListener("pointerdown", e => { const [left, w] = clockLine(), off = e.clientX - left - (home.out - 300) / 1140 * w; grab = Math.abs(off) < (w < 720 ? 26 : 41) ? off : 0; from = [e.clientX, e.clientY]; fig.setPointerCapture(e.pointerId); });
fig.addEventListener("pointermove", e => {
  if (!fig.hasPointerCapture(e.pointerId)) return;
  if (from && Math.abs(e.clientX - from[0]) <= Math.abs(e.clientY - from[1])) return;      /* a finger that scrolls the page */
  from = null; follow(e);
});
fig.addEventListener("click", follow);
$("home-time").addEventListener("input", e => { home.touched = true; home.out = +e.target.value; drawHome(); });
document.querySelector(".switch").addEventListener("click", e => { if (e.target.dataset.km) { home.touched = true; home.km = e.target.dataset.km; drawHome(); } });
$("home-days").addEventListener("click", e => { const b = e.target.closest("button"); if (b) { home.touched = true; home.day = +b.dataset.day; drawHome(); $("home-days").children[home.day].focus({ preventScroll: true }); } });
if (!calm && "IntersectionObserver" in window) {                       /* once: the van works on from 1 pm to 5 pm */
  const watch = new IntersectionObserver(([e]) => {
    if (!e.isIntersecting) return;
    watch.disconnect(); if (home.touched) return;
    home.out = 780; drawHome();
    const go = setInterval(() => { if (home.touched) return clearInterval(go); if (home.out < 1020) home.out += 30; else clearInterval(go); drawHome(); }, 420);
  }, { threshold: .55 });
  watch.observe($("fig-home"));
}

/* 8. claims, SQL, the rack right now */
$("claim-rows").innerHTML = P.claims.map(c => `<li><b>${Math.round(c.chance * 100)}%</b><span>${c.claim}</span></li>`).join("");
$("sql").textContent = P.sql;
fetch(P.feed.url).then(r => r.json()).then(j => {
  const s = j.data.stations.find(v => v.station_id === P.feed.id); if (!s || !s.is_renting || !Number.isInteger(s.num_docks_available) || !(s.last_reported > 0)) return;
  const at = new Date(s.last_reported * 1000).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit", timeZone: "America/New_York" });
  $("live").textContent = `Free docks at 14th St right now: ${s.num_docks_available} of ${P.docks} (${at.toLowerCase()} in Washington).`; $("live").hidden = false;
}).catch(() => {});

/* the rider on the cover */
const ride = "M300,842C520,815 720,722 880,590S1130,345 1250,272S1440,180 1560,142", g = $("cover-rider");
if (calm) g.setAttribute("transform", "translate(1212,296) rotate(-33)");
else g.innerHTML += `<animateMotion dur="7s" fill="freeze" rotate="auto" calcMode="spline" keyTimes="0;1" keyPoints="0;.76" keySplines=".3 0 .3 1" path="${ride}"/>`;

function drawAll() { drawProof(); drawTrees(); drawOthers(); drawWhen(); drawMaps(); drawHome(); }
writePlans(); drawAll();
let wide = innerWidth; addEventListener("resize", () => { if (innerWidth !== wide) { wide = innerWidth; drawAll(); } });
})();
