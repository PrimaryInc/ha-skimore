// Skimore card. All text from skimore.no is escaped before it reaches the page.
const TEXT = {
  en: { listed: (lifts, slopes) => `The resort is closed. The source still lists ${lifts} lifts and ${slopes} slopes as open.`, otherPrices: "Prices", ski: "Ski resorts", climbing: "Climbing", sled: "Sled rental", courses: "Courses", buyTicket: "Buy ticket", sledNote: "The rental's own page says it follows Skimore Oslo's hours, weather and conditions permitting.", check: "Check opening hours", published: "Published", holiday: (used, cal) => `Holiday hours ${used} from Skimore's holiday notice; their calendar says ${cal}`, destination: "Resort", open: "Open", closed: "Closed", lifts: "Lifts", slopes: "Slopes", map: "Piste map", nomap: "Skimore publishes no piste map for this destination.",
    buy: "Buy ski pass", buyNote: (shop) => `Opens ${shop}'s own shop`, hours: "Opening hours", weather: "Weather", messages: "Messages", cameras: "Webcams", live: "Live video",
    prices: "Ski pass prices", directions: "Directions", today: "Today", stale: "Could not update; showing the last data", showAll: "Show closed", updated: "Updated",
    close: "Close", green: "Very easy", blue: "Easy", red: "Medium", black: "Difficult", none: "Nothing listed." },
  nb: { listed: (lifts, slopes) => `Anlegget er stengt. Kilden viser fortsatt ${lifts} heiser og ${slopes} løyper som åpne.`, otherPrices: "Priser", ski: "Skianlegg", climbing: "Klatring", sled: "Kjelkeutleie", courses: "Løyper", buyTicket: "Kjøp billett", sledNote: "Utleiens egen side sier at den følger Skimore Oslos åpningstider, så lenge vær- og føreforhold tillater det.", check: "Sjekk åpningstidene", published: "Publisert", holiday: (used, cal) => `Juletid ${used} fra Skimores feriemelding; kalenderen viser ${cal}`, destination: "Anlegg", open: "Åpent", closed: "Stengt", lifts: "Heiser", slopes: "Løyper", map: "Løypekart", nomap: "Skimore har ikke publisert løypekart for denne destinasjonen.",
    buy: "Kjøp heiskort", buyNote: (shop) => `Åpner ${shop} sin egen butikk`, hours: "Åpningstider", weather: "Vær", messages: "Meldinger", cameras: "Webkamera", live: "Direktevideo",
    prices: "Priser heiskort", directions: "Veibeskrivelse", today: "I dag", stale: "Kunne ikke oppdatere; viser forrige data", showAll: "Vis stengte", updated: "Oppdatert",
    close: "Lukk", green: "Meget lett", blue: "Lett", red: "Middels", black: "Krevende", none: "Ingenting oppført." },
};
// skimore.no writes day names in Norwegian only.
const DAYS_EN = { "I dag": "Today", "I morgen": "Tomorrow", Mandag: "Monday", Tirsdag: "Tuesday", Onsdag: "Wednesday", Torsdag: "Thursday", Fredag: "Friday", "Lørdag": "Saturday", "Søndag": "Sunday",
  Man: "Mon", Tir: "Tue", Ons: "Wed", Tor: "Thu", Fre: "Fri", "Lør": "Sat", "Søn": "Sun", Stengt: "Closed" };
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const link = (url, label, cls = "") => (url && url.startsWith("https://") ? `<a class="${cls}" href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(label)}</a>` : "");

const STYLE = `
:host { display:block; }
ha-card { padding:16px; container-type:inline-size; }
button { font:inherit; color:inherit; cursor:pointer; }
.chips { display:flex; flex-wrap:wrap; gap:6px; align-items:center; }
.chip { border:1px solid var(--divider-color); background:none; border-radius:999px; padding:6px 12px; display:flex; gap:6px; align-items:center; }
.chip.on { background:var(--primary-color); border-color:var(--primary-color); color:var(--text-primary-color,#fff); }
.lang { margin-left:auto; }
select { font:inherit; color:var(--primary-text-color); background:var(--card-background-color,#fff); border:1px solid var(--divider-color); border-radius:10px; padding:8px 12px; min-width:240px; max-width:100%; cursor:pointer; }
.dot { width:9px; height:9px; border-radius:50%; background:var(--error-color,#c0392b); flex:none; }
.dot.up { background:var(--success-color,#2e9e5b); }
.head { display:flex; flex-wrap:wrap; gap:12px; align-items:center; justify-content:space-between; margin:16px 0 8px; }
h2 { margin:0; font-size:22px; }
h3 { margin:20px 0 8px; font-size:15px; }
.sub, small { color:var(--secondary-text-color); }
.buy { background:var(--primary-color); color:var(--text-primary-color,#fff); border-radius:999px; padding:10px 18px; text-decoration:none; font-weight:600; }
.buybox { text-align:center; display:grid; gap:4px; }
.warn { color:var(--warning-color,#b7791f); }
.cols { display:grid; grid-template-columns:minmax(0,3fr) minmax(0,2fr); gap:20px; }
@container (max-width:760px) { .cols { grid-template-columns:minmax(0,1fr); } }
.map { width:100%; border-radius:12px; cursor:zoom-in; display:block; background:#fff; }
ul { list-style:none; margin:0; padding:0; }
li { display:flex; gap:8px; align-items:center; padding:5px 0; border-bottom:1px solid var(--divider-color); }
li .name { flex:1; min-width:0; }
li.off .name { opacity:.6; }
.lvl { width:12px; height:12px; border-radius:3px; flex:none; }
.green { background:#2e9e5b; } .blue { background:#2470c2; } .red { background:#d23c3c; } .black { background:#000; box-shadow:inset 0 0 0 1px #999; }
.days { display:grid; grid-template-columns:repeat(auto-fit,minmax(92px,1fr)); gap:6px; }
.day { border:1px solid var(--divider-color); border-radius:10px; padding:8px; text-align:center; font-size:13px; }
.day img { width:28px; height:28px; background:#eef2f5; border-radius:50%; padding:3px; }
.cams { display:grid; grid-template-columns:repeat(auto-fill,minmax(140px,1fr)); gap:8px; }
.cam { border:0; background:none; padding:0; text-align:left; font-size:12px; }
.cam img { width:100%; aspect-ratio:16/9; object-fit:cover; border-radius:8px; display:block; }
details { border-bottom:1px solid var(--divider-color); padding:6px 0; }
summary { cursor:pointer; }
table { border-collapse:collapse; font-size:13px; }
td, th { padding:4px 8px; border-bottom:1px solid var(--divider-color); text-align:right; white-space:nowrap; }
td:first-child, th:first-child { text-align:left; }
.scroll { overflow-x:auto; }
dialog { border:0; padding:0; background:#000; color:#fff; width:96vw; height:92vh; max-width:none; max-height:none; border-radius:12px; }
dialog::backdrop { background:rgba(0,0,0,.8); }
.bar { display:flex; justify-content:space-between; gap:8px; padding:8px 12px; }
.bar button { background:#333; color:#fff; border:0; border-radius:8px; padding:6px 12px; }
.note { padding:8px 20px; line-height:1.5; white-space:pre-line; }
.langs { display:inline-flex; margin-left:auto; border:1px solid var(--divider-color); border-radius:999px; padding:3px; }
.langs button { border:0; background:none; color:var(--secondary-text-color); font:inherit; font-weight:600; padding:6px 14px; border-radius:999px; cursor:pointer; }
.langs button.on { background:var(--primary-color); color:var(--text-primary-color, #fff); }
.view { overflow:auto; height:calc(100% - 52px); }
.view iframe { width:100%; height:100%; border:0; display:block; }
.live { background:none; border:0; padding:0; color:var(--primary-color); text-decoration:underline; }
.view img { width:100%; display:block; cursor:zoom-in; }
.view img.zoom { width:250%; cursor:zoom-out; }
`;

class SkimoreCard extends HTMLElement {
  setConfig(config) {
    this._config = config || {};
    this._slug = this._slug || localStorage.getItem("skimore-destination") || this._config.default_destination;
    this._lang = localStorage.getItem("skimore-lang") || this._config.language;
    this._map = 0;
    this._closed = true;
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      this.shadowRoot.innerHTML = `<style>${STYLE}</style><ha-card><div id="body">Skimore…</div></ha-card><dialog></dialog>`;
      this.shadowRoot.addEventListener("click", (e) => this._click(e));
      this.shadowRoot.addEventListener("change", (e) => this._pick(e));
      // Empty the popup on close (button or Esc) so live video stops playing.
      const dialog = this.shadowRoot.querySelector("dialog");
      dialog.addEventListener("close", () => (dialog.innerHTML = ""));
    }
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._lang) this._lang = hass.language === "nb" || hass.language === "no" ? "nb" : "en";
    if (!this._timer) this._start();
  }

  connectedCallback() { if (this._hass && !this._timer) this._start(); }
  disconnectedCallback() { clearInterval(this._timer); this._timer = null; }
  getCardSize() { return 12; }

  _start() {
    this._timer = setInterval(() => this._load(), 60000);
    this._load();
  }

  async _load() {
    try {
      this._data = await this._hass.callWS({ type: "skimore/data" });
      this._error = null;
    } catch (err) {
      this._error = err.message || String(err);
    }
    this._render();
  }

  _current() {
    const list = this._data?.destinations || [];
    return list.find((d) => d.slug === this._slug) || list[0];
  }

  _pick(event) {
    if (event.target.id !== "destination") return;
    this._slug = event.target.value;
    this._map = 0;
    localStorage.setItem("skimore-destination", this._slug);
    this._render();
  }

  _click(event) {
    const el = event.target.closest("[data-act]");
    if (!el) return;
    const { act, value } = el.dataset;
    const d = this._current();
    const dialog = this.shadowRoot.querySelector("dialog");
    if (act === "close") return dialog.close();
    if (act === "opennotice") {
      const n = d.notices[value];
      return this._show(n.title, `<div class="note"><p><small>${esc(TEXT[this._lang].published)} ${esc(n.published)}</small></p><p>${esc(n.text)}</p></div>`);
    }
    if (act === "openlive") return this._openLive(d.name, d.live_url);
    if (act === "openstream") return this._openLive(d.streams[value].name, d.streams[value].url);
    if (act === "zoom") return el.classList.toggle("zoom");
    if (act === "openmap") return this._open(d.maps[this._map].name, d.maps[this._map].image);
    if (act === "opencam") return this._open(d.cameras[value].name, `${d.cameras[value].image}?t=${Date.now()}`);
    if (act === "map") this._map = Number(value);
    if (act === "lang") { this._lang = value; localStorage.setItem("skimore-lang", this._lang); }
    if (act === "closed") this._closed = !this._closed;
    this._last = null;
    this._render();
  }

  _openLive(name, url) {
    if (!url?.startsWith("https://")) return;
    this._show(`${name} · ${TEXT[this._lang].live}`, `<iframe src="${esc(url)}" title="${esc(name)}" allow="autoplay; fullscreen; encrypted-media; picture-in-picture" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe>`);
  }

  _open(title, url) {
    this._show(title, `<img data-act="zoom" src="${esc(url)}" alt="${esc(title)}">`);
  }

  _show(title, content) {
    const dialog = this.shadowRoot.querySelector("dialog");
    dialog.innerHTML = `<div class="bar"><b>${esc(title)}</b><button data-act="close">${esc(TEXT[this._lang].close)}</button></div>
      <div class="view">${content}</div>`;
    dialog.showModal();
  }

  _items(items, t) {
    const shown = items.filter((i) => this._closed || this._current().open === false || i.open);
    if (!shown.length) return `<p class="sub">${esc(t.none)}</p>`;
    return `<ul>${shown.map((i) => `<li class="${i.open ? "" : "off"}">
      ${i.level ? `<span class="lvl ${esc(i.level)}" title="${esc(t[i.level])}"></span>` : ""}
      <span class="name">${esc(i.name)}${i.note ? `<br><small>${esc(i.note)}</small>` : ""}</span>
      <span class="dot ${i.open ? "up" : ""}"></span><small>${esc(i.open ? t.open : t.closed)}</small></li>`).join("")}</ul>`;
  }

  _render() {
    const body = this.shadowRoot.getElementById("body");
    const d = this._current();
    const t = TEXT[this._lang] || TEXT.en;
    if (!d) { body.textContent = this._error || "Skimore…"; return; }
    const ski = (d.kind || "ski") === "ski";
    const options = ["ski", "climbing", "sled"].map((kind) => {
      const items = this._data.destinations.filter((x) => (x.kind || "ski") === kind);
      return items.length ? `<optgroup label="${esc(t[kind])}">${items.map((x) => `<option value="${esc(x.slug)}" ${x.slug === d.slug ? "selected" : ""}>${esc(x.name)}${x.slug === "strandafjellet" ? " (partner)" : ""} — ${esc(x.open ? t.open : t.closed)}</option>`).join("")}</optgroup>` : "";
    }).join("");
    const map = d.maps[this._map] || d.maps[0];
    const directions = d.lat && d.lng ? link(`https://www.google.com/maps/dir/?api=1&destination=${Number(d.lat)},${Number(d.lng)}`, t.directions) : "";
    const day = (v) => (this._lang === "en" ? DAYS_EN[v] || v : v);
    const single = d.prices?.single || [];
    const tables = d.prices?.tables || [];

    const html = `
      <div class="chips"><select id="destination" aria-label="${esc(t.destination)}">${options}</select><div class="langs" role="group" aria-label="Language">${[["en", "EN"], ["nb", "NO"]].map(([code, label]) => `<button class="${(this._lang === "nb" ? "nb" : "en") === code ? "on" : ""}" aria-pressed="${(this._lang === "nb" ? "nb" : "en") === code}" data-act="lang" data-value="${code}">${label}</button>`).join("")}</div></div>
      <div class="head">
        <div>
          <h2>${esc(d.name)}</h2>
          <div><b>${esc(d.open ? t.open : t.closed)}</b> · ${esc(t.today)} ${esc(day(d.today || "–"))} · ${esc(d.now_weather || "")}</div>
          ${d.hours_note ? `<div class="warn">${esc(t.holiday(d.hours_note.used, d.hours_note.calendar))}</div>` : ""}
          ${(d.notices || []).map((n, i) => `<div class="warn">⚠ ${esc(t.check)}: <button class="live" data-act="opennotice" data-value="${i}">${esc(n.title)}</button></div>`).join("")}
          <div class="sub">${directions}${d.live_url ? ` · <button class="live" data-act="openlive">${esc(t.live)}</button>` : ""}${(d.streams || []).map((x, i) => ` · <button class="live" data-act="openstream" data-value="${i}">${esc(t.live)}: ${esc(x.name)}</button>`).join("")}</div>
          ${d.stale || this._error ? `<div class="warn">${esc(t.stale)}</div>` : ""}
        </div>
        <div class="buybox">${link(d.buy_url || this._data.shop_url, ski ? t.buy : t.buyTicket, "buy")}<small>${esc(t.buyNote(d.shop_name || "Skimore"))}</small></div>
      </div>
      <div class="cols">
        <div>
          ${d.kind === "sled" ? `<p class="sub">${esc(t.sledNote)}</p>` : ""}
          ${ski ? `<h3>${esc(t.map)}</h3>` : ""}
          ${!ski ? "" : map ? `${d.maps.length > 1 ? `<div class="chips" style="margin-bottom:8px">${d.maps.map((m, i) => `<button class="chip ${m === map ? "on" : ""}" data-act="map" data-value="${i}">${esc(m.name)}</button>`).join("")}</div>` : ""}
            <img class="map" data-act="openmap" src="${esc(map.image)}" alt="${esc(map.name)}">` : `<p class="sub">${esc(t.nomap)}</p>`}
          <h3>${esc(t.hours)}</h3>
          <div class="days">${(d.calendar || []).map((c) => `<div class="day"><b>${esc(day(c.day))}</b><br><small>${esc(c.date)}</small><br>${c.times.map((x) => `${x.type ? `<small>${esc(x.type)}</small> ` : ""}${esc(day(x.time))}`).join("<br>")}</div>`).join("")}</div>
          ${d.weather.length ? `<h3>${esc(t.weather)}</h3><div class="days">${d.weather.map((w) => `<div class="day">${esc(day(w.day))}<br>${w.icon ? `<img src="${esc(w.icon)}" alt="">` : ""}<br><b>${esc(w.temp)}</b></div>`).join("")}</div>` : ""}
          ${d.cameras.length ? `<h3>${esc(t.cameras)}</h3><div class="cams">${d.cameras.map((c, i) => `<button class="cam" data-act="opencam" data-value="${i}"><img loading="lazy" src="${esc(c.image)}" alt="">${esc(c.name)}</button>`).join("")}</div>` : ""}
        </div>
        <div>
          ${d.open !== false && (ski || d.slopes.length) ? `<button class="chip ${this._closed ? "on" : ""}" data-act="closed">${esc(t.showAll)}</button>` : ""}
          ${ski && (d.listed_open?.lifts || d.listed_open?.slopes) ? `<p class="sub">${esc(t.listed(d.listed_open.lifts, d.listed_open.slopes))}</p>` : ""}
          ${ski ? `<h3>${esc(t.lifts)} ${d.lift_count.open}/${d.lift_count.total}</h3>
          ${d.lifts.length ? this._items(d.lifts, t) : ""}` : ""}
          ${ski || d.slopes.length ? `<h3>${esc(ski ? t.slopes : t.courses)} ${d.slope_count.open}/${d.slope_count.total}</h3>
          ${this._items(d.slopes, t)}` : ""}
          <h3>${esc(t.messages)}</h3>
          ${d.messages.length ? d.messages.map((m, i) => `<details data-key="m${i}"><summary><b>${esc(m.title)}</b><br><small>${esc(m.time)}</small></summary><p>${esc(m.text)}</p></details>`).join("") : `<p class="sub">${esc(t.none)}</p>`}
          ${single.length || tables.length ? `<h3>${esc(ski ? t.prices : t.otherPrices)}</h3>
            <ul>${single.map((p) => `<li><span class="name">${esc(p.name)} <small>${esc(p.info)}</small></span><b>${esc(p.price)}</b></li>`).join("")}</ul>
            ${tables.map((tb, i) => `<details data-key="p${i}"><summary>${esc(tb.name)}</summary><div class="scroll"><table><tr><th></th>${tb.columns.map((c) => `<th>${esc(c)}</th>`).join("")}</tr>
              ${tb.rows.map((r) => `<tr><td>${esc(r.name)} <small>${esc(r.info)}</small></td>${r.prices.map((p) => `<td>${esc(p)}</td>`).join("")}</tr>`).join("")}</table></div></details>`).join("")}` : ""}
          <p class="sub upd">${esc(t.updated)} ${d.updated ? esc(new Date(d.updated).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })) : "–"} · ${esc(d.source || "skimore.no")}</p>
        </div>
      </div>`;
    // Redraw only on change, and keep opened sections open.
    const key = html.replace(/<p class="sub upd">[^<]*<\/p>/, "");
    if (key === this._last) return;
    this._last = key;
    const openKeys = [...body.querySelectorAll("details[open]")].map((x) => x.dataset.key);
    body.innerHTML = html;
    openKeys.forEach((k) => body.querySelector(`details[data-key="${k}"]`)?.setAttribute("open", ""));
  }
}

const TAG = "skimore-card";
if (!customElements.get(TAG)) customElements.define(TAG, SkimoreCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: TAG, name: "Skimore", description: "Lifts, slopes, maps and hours for Skimore" });
