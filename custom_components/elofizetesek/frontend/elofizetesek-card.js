/* Előfizetés-figyelő – Lovelace card. Bundled with the integration, no resource setup needed. */
const PLATFORM = "elofizetesek";
// colours of the best known services; the rest get one from the palette
const BRAND = { netflix: "#e50914", spotify: "#1db954", youtube: "#ff0033", disney: "#1a6fd6", hbo: "#7a2ff2", max: "#2a5bff", skyshowtime: "#5b2be0", apple: "#fa2d55", icloud: "#3b9cf5",
  google: "#4285f4", microsoft: "#0f7bd6", xbox: "#107c10", playstation: "#0b5fd0", nintendo: "#e60012", chatgpt: "#10a37f", claude: "#d97757", telekom: "#e20074", amazon: "#ff9900", prime: "#1399ff",
  adobe: "#ed2224", canva: "#00b8c4", dropbox: "#0061fe", github: "#6e5494", tractive: "#25b7a3", strava: "#fc4c02", duolingo: "#58cc02", nordvpn: "#4687ff", zwift: "#fc6719", patreon: "#f96854",
  alzaplus: "#5a9e1f", yettel: "#8fbf2f", one: "#ff5a00", digi: "#2a4b9b", tidal: "#33ffee", audible: "#f8991d", storytel: "#ff5a2d", home: "#18bcf2" };
const PALETTE = ["#5b7cfa", "#e2476b", "#12a594", "#f08a24", "#9b5de5", "#3aa66a", "#d6409f", "#0091ff", "#c2781f", "#7c66dc"];
const SIGN = { HUF: "Ft", EUR: "€", USD: "$", GBP: "£", CHF: "CHF", CZK: "Kč", PLN: "zł", RON: "lei" };
const PER = { ho: "hó", negyedev: "negyedév", felev: "félév", ev: "év", ketev: "2 év" };
const MONTHS = ["jan.", "febr.", "márc.", "ápr.", "máj.", "jún.", "júl.", "aug.", "szept.", "okt.", "nov.", "dec."];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const day = (iso) => new Date(`${iso.slice(0, 10)}T12:00`);
const money = (n, cur) => {
  const whole = cur === "HUF" || Math.abs(n - Math.round(n)) < 0.005;
  const text = n.toLocaleString("hu-HU", { minimumFractionDigits: whole ? 0 : 2, maximumFractionDigits: whole ? 0 : 2, useGrouping: true });
  return ["USD", "GBP", "EUR"].includes(cur) && cur !== "EUR" ? `${SIGN[cur]}${text}` : `${text} ${SIGN[cur] || cur}`;
};
const brand = (i) => {
  const words = i.id && !i.kezi ? i.id.split("-") : i.nev.toLowerCase().split(/[^a-zà-ű0-9]+/);
  const known = words.find((w) => BRAND[w]); return known && BRAND[known];
};
// the unknown ones get the palette's colours in turn, so that neighbours do not look alike
const colors = (items) => {
  const out = new Map(); let n = 0;
  [...items].sort((a, b) => a.nev.localeCompare(b.nev, "hu")).forEach((i) => out.set(i.id, brand(i) || PALETTE[n++ % PALETTE.length]));
  return out;
};

class ElofizetesekCard extends HTMLElement {
  static getStubConfig() { return {}; }

  static getConfigForm() {
    const labels = { title: "Cím", max: "Legfeljebb ennyi előfizetés", hide_empty: "Elrejtés, ha nincs előfizetés", bar: "Megoszlás csík", yearly: "Éves összeg nagyban",
      design: "Megjelenés", sort: "Sorrend" };
    return {
      schema: [
        { name: "title", selector: { text: {} } },
        { type: "grid", name: "", schema: [
          { name: "design", selector: { select: { mode: "dropdown", options: [
            { value: "szines", label: "Színes" }, { value: "tema", label: "A felület témája szerint" }] } } },
          { name: "sort", selector: { select: { mode: "dropdown", options: [
            { value: "datum", label: "Ami előbb újul meg" }, { value: "ar", label: "Ami drágább" }, { value: "nev", label: "Név szerint" }] } } }] },
        { type: "grid", name: "", schema: [
          { name: "bar", default: true, selector: { boolean: {} } },
          { name: "yearly", selector: { boolean: {} } }] },
        { name: "hide_empty", selector: { boolean: {} } },
        { name: "max", selector: { number: { min: 1, max: 40, mode: "box" } } },
      ],
      computeLabel: (s) => labels[s.name],
    };
  }

  setConfig(config) {
    this._config = { title: "Előfizetéseim", bar: true, max: 12, design: "szines", sort: "datum", ...config };
    this._key = ""; if (this._hass) this.hass = this._hass;
  }
  getCardSize() { return 6; }
  connectedCallback() { this._timer = setInterval(() => { this._key = ""; if (this._hass) this.hass = this._hass; }, 600000); }
  disconnectedCallback() { clearInterval(this._timer); }

  set hass(hass) {
    this._hass = hass;
    const id = this._config.entity || Object.values(hass.entities || {})
      .find((e) => e.platform === PLATFORM && e.translation_key === "monthly")?.entity_id;
    const state = id && hass.states[id];
    const key = JSON.stringify([id, state?.last_updated, this._config]);
    if (key === this._key || this._adding) return; // do not redraw under the user's hands
    this._key = key;
    this._render(state);
  }

  _render(state) {
    const root = this.shadowRoot || this.attachShadow({ mode: "open" });
    const c = this._config, cur = state?.attributes.unit_of_measurement || "HUF";
    const all = state?.attributes.elofizetesek || [], active = all.filter((i) => i.szamit);
    this.style.display = c.hide_empty && !all.length ? "none" : "";
    const sum = active.reduce((s, i) => s + i.havonta, 0);
    const missing = state?.attributes.atvaltas_nelkul || 0;
    const list = [...all], paint = colors(all);
    if (c.sort === "ar") list.sort((a, b) => (b.szamit - a.szamit) || (b.havonta || 0) - (a.havonta || 0));
    if (c.sort === "nev") list.sort((a, b) => a.nev.localeCompare(b.nev, "hu"));
    const big = c.yearly ? [sum * 12, "évente"] : [sum, "havonta"], small = c.yearly ? [sum, "havonta"] : [sum * 12, "évente"];
    const share = [...active].sort((a, b) => b.havonta - a.havonta);
    root.innerHTML = `<style>${CSS}</style><ha-card class="${esc(c.design)}">
      ${state ? `<button class="plus" title="Előfizetés hozzáadása"><ha-icon icon="mdi:plus"></ha-icon></button>` : ""}
      <div class="hero"><ha-icon class="ghost" icon="mdi:sync"></ha-icon><div class="t">${esc(c.title)}</div>
        ${!state ? `<div class="big">Nincs beállítva az Előfizetés-figyelő</div>` : !all.length ? `<div class="big">Még nincs előfizetés a listán</div>`
      : `<div class="sum">${money(big[0], cur)}<span>${big[1]}</span></div><div class="s">${money(small[0], cur)} ${small[1]} · ${active.length} előfizetés${missing ? ` · ${missing} átváltás nélkül` : ""}</div>`}
        ${c.bar && share.length > 1 ? `<div class="bar">${share.map((i) => `<i style="flex:${Math.max(i.havonta / sum, 0.012)};background:${paint.get(i.id)}" title="${esc(i.nev)}: ${Math.round(i.havonta / sum * 100)}%"></i>`).join("")}</div>` : ""}</div>
      <form class="add" hidden></form><div class="list">${list.slice(0, c.max).map((i) => this._row(i, cur, paint.get(i.id))).join("")}
      ${list.length > c.max ? `<div class="more">és még ${list.length - c.max}</div>` : ""}</div></ha-card>`;
    root.querySelector(".plus")?.addEventListener("click", () => this._form(root, cur));
    root.querySelectorAll("[data-del]").forEach((b) => b.addEventListener("click", () => {
      if (!b.classList.contains("sure")) { b.classList.add("sure"); b.title = "Biztos? Koppints még egyszer"; setTimeout(() => b.classList.remove("sure"), 3000); return; }
      b.disabled = true; this._hass.callService(PLATFORM, "torles", { id: b.dataset.del });
    }));
  }

  _days(iso) { const n = new Date(); n.setHours(12, 0, 0, 0); return Math.round((day(iso) - n) / 864e5); }
  _date(iso) { const d = day(iso), y = d.getFullYear() !== new Date().getFullYear(); return `${y ? `${d.getFullYear()}. ` : ""}${MONTHS[d.getMonth()]} ${d.getDate()}.`; }

  _row(i, cur, bg) {
    const n = i.megujul ? this._days(i.megujul) : null;
    const when = n === null ? "" : n === 0 ? "ma" : n === 1 ? "holnap" : n < 31 ? `${n} nap múlva` : "";
    const verb = i.allapot === "lejar" ? "lejár" : "megújul";
    const line = i.allapot === "lemondva" ? "Lemondva" : i.allapot === "bizonytalan" ? "Nem jött új számla – lehet, hogy lemondtad"
      : i.megujul ? `${verb}: ${this._date(i.megujul)}${when ? ` · <b class="${n <= 3 ? "soon" : ""}">${when}</b>` : ""}` : esc(i.allapot_szoveg);
    const chips = [];
    if (i.uj_osszeg) chips.push(["up", "mdi:trending-up", `${i.uj_ettol ? `${this._date(i.uj_ettol)} ` : ""}→ ${money(i.uj_osszeg, i.penznem)} (+${Math.round((i.uj_osszeg / i.osszeg - 1) * 100)}%)`]);
    else if (i.regi_osszeg) chips.push(["up", "mdi:trending-up", `drágult: ${money(i.regi_osszeg, i.penznem)} volt`]);
    if (i.allapot === "lejar") chips.push(["end", "mdi:calendar-remove", "nem újul meg"]);
    const other = i.havonta != null && (i.penznem !== cur || i.ciklus !== "ho") ? `<em>≈ ${money(i.havonta, cur)}/hó</em>` : "";
    const initials = i.nev.replace(/[^\p{L}\p{N} ]/gu, "").split(" ").filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join("");
    return `<div class="row ${esc(i.allapot)}"><div class="logo" style="--c:${bg}">${esc(initials)}</div>
      <div class="mid"><div class="n">${esc(i.nev)}</div><div class="d">${line}</div>
      ${chips.length ? `<div class="chips">${chips.map(([k, ic, t]) => `<span class="${k}"><ha-icon icon="${ic}"></ha-icon>${esc(t)}</span>`).join("")}</div>` : ""}</div>
      <div class="end"><b>${i.osszeg != null ? money(i.osszeg, i.penznem) : ""}</b>${i.ciklus ? `<span>/${PER[i.ciklus]}</span>` : ""}${other}</div>
      <button data-del="${esc(i.id)}" title="Levétel a listáról"><ha-icon icon="mdi:close"></ha-icon></button></div>`;
  }

  _form(root, cur) {
    const form = root.querySelector(".add");
    if (this._adding) { this._adding = false; form.hidden = true; root.querySelector(".plus").classList.remove("on"); return; }
    this._adding = true; root.querySelector(".plus").classList.add("on"); form.hidden = false;
    const now = new Date(), today = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
    form.innerHTML = `<label class="w">Mire fizetsz elő?<input name="nev" required maxlength="80" placeholder="pl. Netflix"></label>
      <label>Összeg<input name="osszeg" type="number" min="0" step="any" inputmode="decimal" required></label>
      <label>Pénznem<select name="penznem">${Object.keys(SIGN).map((c) => `<option${c === cur ? " selected" : ""}>${c}</option>`).join("")}</select></label>
      <label>Milyen gyakran?<select name="ciklus"><option value="ho">Havonta</option><option value="negyedev">Negyedévente</option><option value="felev">Félévente</option><option value="ev">Évente</option><option value="ketev">Kétévente</option></select></label>
      <label>Következő (vagy egy régebbi) fizetés<input name="megujul" type="date" required value="${today}"></label>
      <div class="err w" hidden></div><div class="btns w"><button type="button" class="no">Mégse</button><button type="submit" class="ok">Hozzáadás</button></div>`;
    form.querySelector(".no").addEventListener("click", () => this._form(root, cur));
    form.onsubmit = async (ev) => {
      ev.preventDefault();
      const v = Object.fromEntries(new FormData(form)), err = form.querySelector(".err");
      form.querySelector(".ok").disabled = true;
      try {
        await this._hass.callService(PLATFORM, "hozzaadas", { ...v, nev: v.nev.trim(), osszeg: Number(v.osszeg) });
        this._adding = false; this._key = ""; this.hass = this._hass;
      } catch (e) { err.hidden = false; err.textContent = e?.message || "Nem sikerült a mentés."; form.querySelector(".ok").disabled = false; }
    };
    form.querySelector("input").focus();
  }
}

const CSS = `
ha-card{overflow:hidden;container-type:inline-size;position:relative}
.hero{position:relative;overflow:hidden;padding:18px 18px 18px;color:#fff;background:linear-gradient(135deg,#12a594,#2457c5 70%,#3a3fae)}
.tema .hero{background:none;color:var(--primary-text-color);padding-bottom:10px}
.ghost{position:absolute;right:-22px;top:-14px;--mdc-icon-size:180px;opacity:.12;transform:rotate(-14deg)}
.t{position:relative;font-size:13px;opacity:.88}.big{position:relative;font-size:21px;font-weight:700;margin-top:4px;padding-right:40px}
.sum{position:relative;font-size:38px;font-weight:800;letter-spacing:-.8px;line-height:1.15;margin-top:2px}.sum span{font-size:16px;font-weight:600;letter-spacing:0;margin-left:8px;opacity:.92}
.s{position:relative;font-size:13px;opacity:.92;margin-top:2px}
.bar{position:relative;display:flex;gap:2px;height:12px;margin-top:14px;border-radius:7px;overflow:hidden;box-shadow:0 0 0 2px rgba(255,255,255,.55)}.bar i{min-width:3px}
.tema .bar{box-shadow:none}
.list{padding:4px 0}.list:not(:has(.row)){display:none}
.row{display:flex;gap:12px;padding:11px 8px 11px 16px;align-items:center}.row+.row{border-top:1px solid var(--divider-color)}
.lemondva,.bizonytalan{opacity:.6}
.logo{flex:none;width:42px;height:42px;border-radius:12px;display:grid;place-items:center;font-weight:800;font-size:15px;color:#fff;background:linear-gradient(145deg,var(--c),color-mix(in srgb,var(--c) 70%,#000))}
.mid{flex:1;min-width:0}.n{font-weight:600;font-size:15px;line-height:1.25;color:var(--primary-text-color);overflow-wrap:anywhere}
.d{font-size:12.5px;color:var(--secondary-text-color);line-height:1.4;margin-top:1px}.d b{font-weight:600}.d .soon{color:#e8890c}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}.chips span{display:inline-flex;align-items:center;gap:4px;font-size:12px;font-weight:600;padding:3px 8px;border-radius:8px;--mdc-icon-size:14px}
.up{background:rgba(226,71,71,.15);color:var(--error-color,#db4437)}.chips .end{background:var(--secondary-background-color);color:var(--primary-text-color)}
.row>.end{flex:none;text-align:right;max-width:42%;color:var(--primary-text-color)}.row>.end b{font-size:15px}.row>.end span{font-size:12.5px;color:var(--secondary-text-color)}
.row>.end em{display:block;font-style:normal;font-size:12px;color:var(--secondary-text-color);margin-top:1px}
.row>button{flex:none;width:28px;height:28px;border:0;border-radius:50%;background:none;display:grid;place-items:center;cursor:pointer;color:var(--secondary-text-color);--mdc-icon-size:16px;padding:0;opacity:.7}
.row>.sure{background:var(--error-color,#db4437);color:#fff;opacity:1}.row>button:disabled{opacity:.3}
.more{padding:8px 16px;font-size:12.5px;color:var(--secondary-text-color)}
.plus{position:absolute;right:12px;top:12px;z-index:2;width:36px;height:36px;border:0;border-radius:50%;display:grid;place-items:center;cursor:pointer;color:#fff;background:rgba(0,0,0,.22);--mdc-icon-size:22px;padding:0}
.plus ha-icon{transition:transform .2s}.plus.on ha-icon{transform:rotate(45deg)}.tema .plus{color:var(--primary-text-color);background:var(--secondary-background-color)}
.add{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:14px 14px 10px}.add[hidden]{display:none}.add .w{grid-column:1/-1}
.add label{display:grid;gap:4px;font-size:12px;color:var(--secondary-text-color);min-width:0;align-content:end}
.add input,.add select{box-sizing:border-box;width:100%;min-width:0;height:38px;padding:0 10px;border:1px solid var(--divider-color);border-radius:10px;background:var(--secondary-background-color);color:var(--primary-text-color);font:inherit;font-size:14px;color-scheme:light dark}
.add .btns{display:flex;justify-content:flex-end;gap:8px}.add .btns button{height:38px;padding:0 16px;border:0;border-radius:10px;font:inherit;font-size:14px;font-weight:600;cursor:pointer;background:var(--secondary-background-color);color:var(--primary-text-color)}
.add .btns .ok{background:var(--primary-color);color:var(--text-primary-color,#fff)}.add .err{color:var(--error-color,#db4437);font-size:13px}
@container (max-width:360px){.sum{font-size:31px}.row{gap:9px;padding-left:12px}.logo{width:36px;height:36px}}
`;

// Home Assistant swaps the element registry while it starts, so register once more afterwards.
const register = () => { if (!customElements.get("elofizetesek-card")) customElements.define("elofizetesek-card", class extends ElofizetesekCard {}); };
register();
customElements.whenDefined("home-assistant").then(register);
window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "elofizetesek-card")) {
  window.customCards.push({ type: "elofizetesek-card", name: "Előfizetés-figyelő", description: "Mennyibe kerülnek az előfizetéseid, és mikor újulnak meg.", preview: true });
}
