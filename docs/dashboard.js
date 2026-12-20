/* The Tableau workbook on this page: pictures of its real pages, one for each state. data/dashboard.js holds where they can be clicked. */
(() => {
const D = window.DASHBOARD, box = document.getElementById("viewer");
if (!D || !box) return;
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches, wide = matchMedia("(min-width: 900px)");
const at = { page: "plan", plan: 1, now: 16, cover: 15, lit: 0 };                            /* what the visitor has chosen; every page keeps it */
const own = { cover: "cover", tide: "now", day: "now", hour: "now", plan: "plan", "six-days": "lit", afternoon: "lit" };      /* the choice that changes the picture of a page */
const name = s => own[s.page] ? `${s.page}-${s[own[s.page]]}` : s.page;
const file = s => `dashboard/${name(s)}.webp`;
const DAYS = D.pages.find(p => p.id === "six-days").set.map(h => h[1]);
const page = id => D.pages.find(p => p.id === id);
const put = ([x, y, w, h]) => `left:${x / 13.76}%;top:${y / 8.1}%;width:${w / 13.76}%;height:${h / 8.1}%`;

/* what a click leads to */
const after = (what, value) => what === "page" ? { ...at, page: value }
  : what === "cover" ? { ...at, cover: at.cover === 15 ? 16 : 15, now: 16 }
  : what === "lit" ? { ...at, lit: at.lit === +value ? 0 : +value }
  : { ...at, [what]: value === "next" ? (at.now >= 20 ? 6 : at.now + 2) : +value };
const spot = (what, value, label, area, more = "") => `<button type="button" data-what="${what}" data-value="${value}" style="${put(area)}" aria-label="${label}" ${more}></button>`;

const menu = document.createElement("div"), here = document.createElement("div"), clear = document.createElement("div"), now = document.createElement("i"), lit = document.createElement("i"), say = document.createElement("p");
menu.className = here.className = clear.className = "spots"; menu.setAttribute("role", "group"); menu.setAttribute("aria-label", "Pages of the dashboard");
menu.innerHTML = D.pages.map(p => spot("page", p.id, p.name, D.menu[p.id])).join("");
clear.innerHTML = spot("lit", 0, "Clear the lit day", [147, 669, 23, 23]);                    /* the small cross beside the lit day, on the two pages that have it */
now.className = "now"; lit.className = "lit"; now.hidden = lit.hidden = clear.hidden = true; say.className = "unseen"; say.setAttribute("aria-live", "polite");

/* the places on the open page; a plan has two, its spot and its name, and the keyboard needs only one */
function places() {
  const p = page(at.page), seen = new Set();
  here.innerHTML = p.set.map(([what, value, label, area]) => { const again = seen.has(what + value); seen.add(what + value); return spot(what, value, label, area, again ? 'tabindex="-1" aria-hidden="true"' : ""); }).join("") +
    p.go.map(([to, label, area]) => spot("page", to, label, area)).join("");
}
function mark() {
  menu.childNodes.forEach(b => b.dataset.value === at.page ? b.setAttribute("aria-current", "page") : b.removeAttribute("aria-current"));
  here.childNodes.forEach(b => { if (b.dataset.what === "plan" || b.dataset.what === "lit") b.setAttribute("aria-pressed", +b.dataset.value === at[b.dataset.what]); });
  /* the corner "Your choices" on the pages that do not use a choice themselves; the Cover has no such corner */
  const bare = at.page === "cover";
  now.hidden = bare || at.now === 16 || own[at.page] === "now"; now.style.backgroundPositionY = `${(at.now - 6) / 14 * 100}%`;
  if (!at.lit && clear.contains(document.activeElement)) menu.querySelector("[aria-current]").focus({ preventScroll: true });
  clear.hidden = !at.lit || own[at.page] !== "lit"; clear.firstChild.dataset.value = at.lit;
  lit.hidden = bare || !at.lit || own[at.page] === "lit"; lit.style.backgroundPositionY = `${DAYS.indexOf(at.lit) / 5 * 100}%`;
}
/* on a phone: four plans under the picture, and what each of them does in readable size */
const few = document.getElementById("plan-pick"), said = document.getElementById("plan-said"), SHORT = [[1, "Parked van"], [7, "Shuttle to 12th St"], [4, "One van for all 41"], [6, "Two vans"]];
function tell() {
  const [, failed, hours, kept] = D.say[`plan-${at.plan}`].match(/([\d,]+) failed trips.*?(\d+) van hours, (\d+) trip/), start = D.say["plan-9"].match(/([\d,]+) failed/)[1], n = s => +s.replace(",", "");
  said.innerHTML = `<span><b>−${Math.round(100 - 100 * n(failed) / n(start))}%</b> failed trips</span> <span><b>${hours}</b> van hours</span> <span><b>${kept}</b> ${+kept === 1 ? "trip" : "trips"} kept per hour</span>`;
  few.childNodes.forEach(b => b.setAttribute("aria-pressed", +b.dataset.value === at.plan));
}
const ready = {};
const load = src => ready[src] ||= new Promise(done => { const i = new Image(); i.onload = () => done(i); i.onerror = () => { delete ready[src]; done(i); }; i.src = src; });
let turn = 0, open = at.page, hint = 0;                                                      /* open: the page whose places lie on the picture */
async function show(next, told) {
  const me = ++turn;
  Object.assign(at, next);
  const i = await load(file(at)), old = [...box.querySelectorAll("img")], clean = () => old.forEach(o => o.remove());      /* two, if the click before is still fading in */
  if (me !== turn) return;
  if (!i.naturalWidth) { at.page = open; return; }      /* the picture did not come: the page on the screen stays open */
  const pic = old[0].cloneNode(); pic.src = i.src; pic.alt = D.say[name(at)]; pic.removeAttribute("loading");
  old.at(-1).after(pic);
  if (calm) clean(); else pic.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 190, easing: "ease-out" }).finished.then(clean, clean);
  if (open !== at.page) { open = at.page; const lost = here.contains(document.activeElement); places(); if (lost) [...menu.childNodes].find(b => b.dataset.value === at.page).focus({ preventScroll: true }); }
  mark();
  if (told) say.textContent = `${page(at.page).name}. ${D.say[name(at)]}`;
  if (at.page === "plan") for (let n = 1; n < 10; n++) load(file({ ...at, plan: n }));
}
box.addEventListener("click", e => { const b = e.target.closest("button"); if (b) { box.classList.add("used"); show(after(b.dataset.what, b.dataset.value), true); } else if (menu.parentNode) { clearTimeout(hint); box.classList.add("hint"); say.textContent = box.dataset.hint; hint = setTimeout(() => box.classList.remove("hint"), 3000); } });      /* a click beside every live place shows where they are, and says what only the workbook can do */
for (const kind of ["pointerover", "focusin"]) box.addEventListener(kind, e => { const b = e.target.closest("button"); if (b) load(file(after(b.dataset.what, b.dataset.value))); });

few.innerHTML = SHORT.map(([n, words]) => `<button type="button" data-value="${n}">${words}</button>`).join(""); tell();
few.addEventListener("click", async e => {
  if (!e.target.dataset.value) return;
  await show({ ...at, page: "plan", plan: +e.target.dataset.value }); tell();
  const [x, , w] = page("plan").set.find(h => h[0] === "plan" && +h[1] === at.plan)[3], pic = box.querySelector("img"), k = pic.clientHeight / 810;      /* bring the chosen plan to the middle */
  box.scrollTo({ left: (x + w / 2) * k - (1376 * k - pic.clientWidth) - box.clientWidth / 2, behavior: calm ? "auto" : "smooth" });
});
function start() { if (wide.matches && !menu.parentNode) { box.append(menu, here, now, lit, clear, say); places(); mark(); } }
start(); wide.addEventListener("change", start);
})();
