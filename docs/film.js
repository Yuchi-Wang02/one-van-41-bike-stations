/* One festival day, two plans: every failed trip of the replay falls as a petal at the station where it fails.
   data/film.js holds the twelve days, data/site.js the stations. No libraries. */
(() => {
const F = window.FILM, STATIONS = (window.PLAYBOOK || {}).stations, $ = id => document.getElementById(id), box = $("day");
if (!F || !STATIONS || !box) return;
const INK = "#2b2530", PAPER = "#faf8e6", RED = "#b5421f", FROM = 420, TO = 1440, SECONDS = 16;      /* 7 am to midnight in 16 seconds */
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const DEPOT = [1.16, -1.63];                                             /* km from 14th St. The replay only says "2 km away"; this place is made up */
const GROUND = { x: -2.25, y: 1.25, wide: 4.2, high: 3.7 }, FRAME = { x: -2.02, y: 1.08, wide: 3.5, high: 2.96 };      /* what art/map.webp shows, and the part of it on the page */
const PETAL = new Path2D("M0-5.6C4.7-4.1 4.9 2.6 1 5.5L0 3.9-1 5.5C-4.9 2.6-4.7-4.1 0-5.6Z");
const picture = src => { const i = new Image(), go = () => i.src = src; i.onload = () => run || draw(); document.readyState === "complete" ? go() : addEventListener("load", go); return i; };      /* after the first screen */
const clock = m => m >= 1440 ? "midnight" : `${(Math.floor(m / 60) + 11) % 12 + 1}:${String(Math.floor(m % 60 / 5) * 5).padStart(2, "0")} ${m < 720 ? "am" : "pm"}`;
const date = d => `${+d.day.slice(8)} March ${d.day.slice(0, 4)}`;
const spot = i => i < 0 ? DEPOT : [STATIONS[i].x, STATIONS[i].y];
let day = F.days.findIndex(d => d.day === "2025-03-30"), left = "all", now = calm ? TO : FROM, run = 0, used = false, over = null;

/* The failed trips of a day in the order of the clock: [minute, station, sent on to, the how many-th of its station] */
const sorted = {};
const petals = plan => sorted[day + plan] ||= (() => {
  const f = F.days[day][plan].failed, n = {}, out = [];
  for (let i = 0; i < f.length; i += 3) out.push([f[i], f[i + 1], f[i + 2], n[f[i + 1]] = (n[f[i + 1]] || 0) + 1]);
  return Object.assign(out, { n });
})();
const failed = plan => { const p = petals(plan); let n = 0; while (n < p.length && p[n][0] <= now) n++; return n; };
const hours = plan => plan === "nobody" ? 0 : Math.max(0, Math.min(F.days[day][plan].hours, (now - (plan === "all" ? 480 : 600)) / 60));

/* Where the van is: [x, y, is it driving, is it heading west, the station where it stands, for how many minutes] */
function van(stops) {
  if (!stops.length || now < stops[0]) return null;
  let i = 0; while (stops[i + 4] <= now) i += 4;
  const a = spot(stops[i + 1]), last = i + 4 >= stops.length; if (last || now < stops[i + 2]) return [...a, false, i > 0 && a[0] < spot(stops[i - 3])[0], stops[i + 1], last ? 999 : stops[i + 2] - stops[i]];
  const b = spot(stops[i + 5]), f = (now - stops[i + 2]) / Math.max(.1, stops[i + 4] - stops[i + 2]);
  return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, true, b[0] < a[0]];
}

/* The ground of a map, with a soft edge: made once for each size */
const grounds = {};
function ground(W, H, q, k) {
  return grounds[[W, H, q]] ||= (() => {
    Object.keys(grounds).slice(0, -1).forEach(old => delete grounds[old]);                 /* two maps need two at most */
    const c = document.createElement("canvas"), g = c.getContext("2d"); c.width = W * q; c.height = H * q; g.scale(q, q);
    g.drawImage(mapImage, (GROUND.x - FRAME.x) * k, (FRAME.y - GROUND.y) * k, GROUND.wide * k, GROUND.high * k); g.globalCompositeOperation = "destination-in";
    for (const to of [[W, 0], [0, H]]) { const f = g.createLinearGradient(0, 0, ...to), soft = 46 / (to[0] || to[1]); [[0, 0], [soft, 1], [1 - soft, 1], [1, 0]].forEach(([at, a]) => f.addColorStop(at, `rgb(0 0 0 / ${a})`)); g.fillStyle = f; g.fillRect(0, 0, W, H); }
    return c;
  })();
}
/* The van in the colour of its plan, the same as on the bars: made once for each size */
const vans = {}, TINT = { all: "#cab2c6", parked: "#e8704a" };
function painted(plan, w) {
  return vans[plan + w] ||= (() => {
    const c = document.createElement("canvas"), g = c.getContext("2d"); c.width = w; c.height = Math.round(w * vanImage.naturalHeight / vanImage.naturalWidth); g.imageSmoothingQuality = "high";
    const put = how => { g.globalCompositeOperation = how; g.drawImage(vanImage, 0, 0, c.width, c.height); };
    put("source-over"); g.globalCompositeOperation = "multiply"; g.fillStyle = TINT[plan]; g.fillRect(0, 0, c.width, c.height); put("destination-in"); return c;
  })();
}
const fonts = getComputedStyle(box).fontFamily, serif = getComputedStyle(box.querySelector("h2")).fontFamily;

function map(side, plan) {
  const el = $("map-" + side), W = el.clientWidth, H = el.clientHeight, q = Math.min(2, devicePixelRatio || 1), g = el.getContext("2d"), small = W < 440;
  if (el.width !== Math.round(W * q) || el.height !== Math.round(H * q)) { el.width = Math.round(W * q); el.height = Math.round(H * q); }
  const k = W / FRAME.wide, X = x => (x - FRAME.x) * k, Y = y => (FRAME.y - y) * k, c = k * (small ? .0185 : .0165), f = small ? 13 : 15, ours = plan === "parked";
  const write = (what, x, y, size, o = {}) => {
    g.font = `${o.italic ? "italic " : ""}${o.family === serif ? 500 : 400} ${size}px ${o.family || fonts}`; g.textAlign = o.align || "center"; g.lineJoin = "round";
    if (!o.bare) { g.strokeStyle = PAPER; g.lineWidth = 5; g.strokeText(what, x, y); }
    g.fillStyle = o.color || INK; g.fillText(what, x, y);
  };
  g.setTransform(q, 0, 0, q, 0, 0); g.clearRect(0, 0, W, H);
  if (mapImage.complete && mapImage.naturalWidth) g.drawImage(ground(W, H, q, k), 0, 0, W, H);
  write("Tidal Basin", X(-.66), Y(-.42), small ? 12 : 15, { family: serif, italic: true, bare: true, color: "#454a76" });
  if (!small) write("Potomac River", X(-1.16), Y(-1.2), 15, { family: serif, italic: true, bare: true, color: "#454a76" });

  /* the way of the van so far, darker where it has just been */
  const stops = F.days[day][plan].van, at = van(stops);
  g.lineJoin = g.lineCap = "round";
  if (at && ours) { g.setLineDash([.1, 6]); g.lineWidth = 2.6; g.strokeStyle = RED; g.beginPath(); g.moveTo(X(DEPOT[0]), Y(DEPOT[1])); g.lineTo(X(0), Y(0)); g.stroke(); g.setLineDash([]); }
  if (at && !ours) for (let i = 4; i < stops.length && stops[i - 2] <= now; i += 4) {
    const a = spot(stops[i - 3]), b = stops[i] <= now ? spot(stops[i + 1]) : at;
    g.globalAlpha = Math.max(.2, .85 - (now - stops[i]) / 130); g.lineWidth = 1.5; g.strokeStyle = INK; g.beginPath(); g.moveTo(X(a[0]), Y(a[1])); g.lineTo(X(b[0]), Y(b[1])); g.stroke();
  }
  g.globalAlpha = 1;
  if (stops.some((s, i) => i % 4 === 1 && s < 0)) { g.fillStyle = INK; g.fillRect(X(DEPOT[0]) - 4.5, Y(DEPOT[1]) - 4.5, 9, 9); }

  /* riders who found no dock, on their way to the next one */
  const all = petals(plan), count = {};
  g.strokeStyle = "#c9607a"; g.lineWidth = small ? 1.4 : 2;
  for (const [t, a, b] of all) {
    if (t > now) break; if (b < 0 || now - t > 45) continue;
    g.globalAlpha = .9 * (1 - (now - t) / 45); g.beginPath(); g.moveTo(X(STATIONS[a].x), Y(STATIONS[a].y)); g.lineTo(X(STATIONS[b].x), Y(STATIONS[b].y)); g.stroke();
  }
  g.globalAlpha = 1; g.fillStyle = INK;
  for (const s of STATIONS) { g.beginPath(); g.arc(X(s.x), Y(s.y), small ? 1.7 : 2.3, 0, 7); g.fill(); }

  /* the petals: they fall, and lie in a spiral around their station */
  g.fillStyle = "#f3b3bf"; g.strokeStyle = INK;
  for (const [t, a, , n] of all) {
    if (t > now) break; count[a] = n;
    const grown = calm ? 1 : 1 - (1 - Math.min(1, (now - t) / 24)) ** 3, turn = n * 2.39996, far = c * Math.sqrt(n + .6), size = c / 4.1 * grown + .01;
    g.save(); g.translate(X(STATIONS[a].x) + far * Math.sin(turn), Y(STATIONS[a].y) - far * Math.cos(turn) - (1 - grown) * 18); g.rotate(turn); g.scale(size, size); g.lineWidth = 1; g.fill(PETAL); g.stroke(PETAL); g.restore();
  }

  /* the van, under the names and numbers. For a short stop it stays on its road; at 14th St and for more than 20 minutes it stands beside the petals */
  const reach = i => c * Math.sqrt((all.n[i] || 0) + 1) + 5;
  if (at && vanImage.complete && vanImage.naturalWidth) {
    const w = small ? 64 : 92, v = painted(plan, Math.round(w * q)), h = w * v.height / v.width, stands = !at[2] && (at[5] > 20 || at[4] === F.home), off = stands ? reach(at[4]) : -w / 2, x = stands ? X(at[0]) : Math.max(w / 2, Math.min(W - w / 2, X(at[0])));
    const turned = stands ? x - off - w < 0 || at[0] > .01 && x + off + w < W : at[3];
    g.save(); g.translate(x, Y(at[1]) + 3); g.scale(turned ? -1 : 1, 1); g.drawImage(v, -w - off, -h, w, h); g.restore();
  }
  if (stops.some((s, i) => i % 4 === 1 && s < 0)) write("depot", X(DEPOT[0]) + 5, Y(DEPOT[1]) + f + 6, f, { align: "right" });

  /* the count at the two stations of the story, and at the one under the pointer */
  const big = small ? 21 : 28, color = ours ? RED : INK, home = STATIONS[F.home], next = STATIONS[F.next];
  const hy = Y(home.y) + reach(F.home) + big * .74, ny = Y(next.y) - reach(F.next), nx = X(next.x) + (small ? 6 : 8);
  write(count[F.home] || 0, X(home.x), hy, big, { family: serif, color }); write("14th St", X(home.x), hy + f + 2, f);
  write(count[F.next] || 0, nx, ny - f - 2, big * .84, { family: serif }); write("12th St", nx, ny - 1, f);
  if (over && over[0] === side && over[1] !== F.home && over[1] !== F.next) {
    const s = STATIONS[over[1]], n = count[over[1]] || 0, what = `${s.name.replace(/ \(closed since\)/, "")}: ${n}`; g.font = `400 ${f}px ${fonts}`;
    const half = g.measureText(what).width / 2 + 10, x = Math.max(half, Math.min(W - half, X(s.x))), y = Math.max(26, Y(s.y) - reach(over[1]) - 8);
    g.fillStyle = INK; g.beginPath(); g.roundRect(x - half, y - 17, 2 * half, 25, 5); g.fill(); write(what, x, y, f, { bare: true, color: PAPER });
  }
}

/* The clock: a rider on the road of the day */
function road() {
  const el = $("day-road"), W = el.clientWidth, small = W < 760, pad = small ? 20 : W * .06, X = m => pad + (m - FROM) / (TO - FROM) * (W - 2 * pad), up = m => 78 - 5 * Math.sin((m - 300) / 190), z = small ? 44 : 56;
  const line = Array.from({ length: 63 }, (_, i) => i ? Math.min(W + 9, X(FROM + (i - 1) * 17)) : -9).map(x => [x, up(FROM + (x - pad) / (W - 2 * pad) * (TO - FROM))]); line.at(-1)[0] = W + 9;
  const edge = (more, back) => (back ? line.slice().reverse() : line).map(([x, y]) => `${x.toFixed(1)},${(y + more).toFixed(1)}`).join("L");
  const ticks = (small ? [9, 12, 15, 18, 21] : [8, 10, 12, 14, 16, 18, 20, 22]).map(h => `<text x="${X(h * 60).toFixed(1)}" y="114" font-size="${small ? 13 : 15}" text-anchor="middle">${h === 12 ? "noon" : `${h % 12} ${h < 12 ? "am" : "pm"}`}</text>`).join("");
  const slope = Math.atan2(up(now + 12) - up(now - 12), X(now + 12) - X(now - 12)) * 57.3, time = Math.max(pad + 42, Math.min(W - pad - 42, X(now)));
  el.innerHTML = `<path d="M${edge(0)}L${edge(13, true)}Z" fill="#f7d3db"/><path d="M${edge(0)}" fill="none" stroke="${INK}" stroke-width="1.8"/><path d="M${edge(13)}" fill="none" stroke="${INK}" stroke-width="1.1" stroke-opacity=".7"/>${ticks}` +
    `<image href="art/rider.png" width="${z}" height="${z}" x="${X(now) - z / 2}" y="${up(now) + 4 - z * .95}" transform="rotate(${slope.toFixed(1)} ${X(now)} ${up(now)})"/>` +
    `<text class="s" x="${time.toFixed(1)}" y="${small ? 24 : 18}" font-size="${small ? 21 : 24}" text-anchor="middle">${clock(now)}</text>` +
    (used || run || small ? "" : `<text x="${(time - 62).toFixed(1)}" y="17" font-size="15" text-anchor="end" style="fill:${RED}">drag to see any hour</text>`);
}

function draw() {
  if (!$("map-left").clientWidth) return;                                /* a window without a size has nothing to draw on */
  map("left", left); map("right", "parked"); road();
  for (const [side, plan] of [["left", left], ["right", "parked"]]) { $(`n-${side}`).textContent = failed(plan); $(`h-${side}`).textContent = plan === "nobody" ? "0" : hours(plan).toFixed(1); }
  const ahead = failed(left) - failed("parked"); $("ahead").textContent = ahead ? `: ${Math.abs(ahead)} ${ahead > 0 ? "fewer" : "more"}` : "";
  const time = $("day-time"); time.value = now; time.setAttribute("aria-valuetext", `${clock(now)}: ${failed(left)} and ${failed("parked")} failed trips`);
  $("day-play").textContent = run ? "Stop" : now >= TO ? "Play again" : "Play";
}
const stop = () => { cancelAnimationFrame(run); run = 0; };
function play() {
  stop(); if (now >= TO) now = FROM;
  let last = performance.now();
  const step = t => { now = Math.min(TO, now + Math.max(0, Math.min(100, t - last)) / 1000 * (TO - FROM) / SECONDS); last = t; run = now < TO ? requestAnimationFrame(step) : 0; draw(); };
  run = requestAnimationFrame(step); draw();
}

/* Twelve days: the two bars of a day are its button */
function days() {
  const sum = plan => F.days.reduce((t, d) => t + d[plan].failed.length / 3, 0).toLocaleString("en-US"), d = F.days[day];
  $("day-name").textContent = `${new Date(d.day + "T12:00").toLocaleDateString("en-US", { weekday: "long" })} ${date(d)}, ${d.trips.toLocaleString("en-US")} trips.`;
  $("day-sum").innerHTML = `<b>Choose a day.</b> All 12 days: <span><i class="${left}"></i>${left === "nobody" ? "nobody helps" : "driving around"} ${sum(left)},</span> <span><i class="parked"></i>parked ${sum("parked")} failed trips.</span>`;
  const most = Math.max(...F.days.flatMap(d => [d[left].failed.length, d.parked.failed.length])) / 3;
  $("day-pick").innerHTML = F.days.map((d, i) => {
    const a = d[left].failed.length / 3, b = d.parked.failed.length / 3, bar = (plan, n) => `<i class="${plan}" style="height:${Math.max(2, n / most * 66)}px"><b>${n}</b></i>`;
    return `<button type="button" data-day="${i}" aria-pressed="${i === day}" aria-label="${date(d)}: ${a} and ${b} failed trips"><span class="bars">${bar(left, a)}${bar("parked", b)}</span><span class="date">${date(d).replace("March", "Mar")}</span></button>`;
  }).join("");
  box.querySelectorAll("[data-left]").forEach(b => b.setAttribute("aria-pressed", b.dataset.left === left));
}

box.addEventListener("click", e => {
  const b = e.target.closest("button"); if (!b) return; used = true;
  if (b.id === "day-play") return run ? (stop(), draw()) : play();
  if (b.dataset.left) { left = b.dataset.left; days(); if (!run) draw(); }
  if (b.dataset.day) { day = +b.dataset.day; days(); now = calm ? TO : FROM; calm ? draw() : play(); $("day-pick").children[day].focus({ preventScroll: true }); box.querySelector(".time").scrollIntoView({ block: "nearest" }); }
});
$("day-time").addEventListener("input", e => { used = true; stop(); now = +e.target.value; draw(); });
for (const side of ["left", "right"]) {                                  /* point at a station to read its name */
  const el = $("map-" + side), show = v => { if (String(over) !== String(v)) { over = v; if (!run) draw(); } };
  el.addEventListener("pointermove", e => {
    const r = el.getBoundingClientRect(), k = r.width / FRAME.wide, far = STATIONS.map(s => Math.hypot(e.clientX - r.left - (s.x - FRAME.x) * k, e.clientY - r.top - (FRAME.y - s.y) * k)), i = far.indexOf(Math.min(...far));
    show(far[i] < 20 ? [side, i] : null);
  });
  el.addEventListener("pointerleave", () => show(null));
}
const mapImage = picture("art/map.webp"), vanImage = picture("art/van.webp");
let wide = innerWidth; addEventListener("resize", () => { if (innerWidth !== wide) { wide = innerWidth; if (!run) draw(); } });
days(); draw();
if (!calm && "IntersectionObserver" in window) {                         /* it starts by itself, once */
  const watch = new IntersectionObserver(([e]) => { if (e.isIntersecting) { watch.disconnect(); if (!used) play(); } }, { threshold: .45 });
  watch.observe($("day-maps"));
}
})();
