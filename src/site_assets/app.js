// Static copy of the FuelPass app: switches between the states saved by
// src/build_site.py and draws the charts with the local Plotly.js.
(() => {
  const CFG = JSON.parse(document.getElementById("fp-config").textContent);
  const S = { fuel: CFG.fuel, tab: 0, keys: {} };      // keys[tab] = current state key
  const cache = {};

  // Same string as state_key() in build_site.py: sorted [name, value] pairs.
  const keyOf = (obj) => JSON.stringify(Object.keys(obj).sort().map((k) => [k, obj[k]]));

  async function load(fuel, tab) {
    const name = `${fuel}_${tab}`;
    if (!cache[name]) {
      const res = await fetch(`data/${name}.json`);
      cache[name] = await res.json();
    }
    return cache[name];
  }

  function panel(tab) {
    return document.querySelector(`.st-panel[data-tab="${tab}"]`);
  }

  function drawCharts(el, figs) {
    el.querySelectorAll(".st-plot").forEach((div) => {
      const fig = structuredClone(figs[Number(div.dataset.fig)]);
      fig.layout.template = CFG.template;
      const config = Object.assign({}, fig.config, { responsive: true, topojsonURL: "topojson/" });
      Plotly.newPlot(div, fig.data, fig.layout, config);
    });
  }

  function sortableTables(el) {
    el.querySelectorAll(".st-table table").forEach((table) => {
      table.querySelectorAll("th").forEach((th, col) => {
        th.addEventListener("click", () => {
          const asc = !th.classList.contains("sorted-asc");
          table.querySelectorAll("th").forEach((h) => h.classList.remove("sorted-asc", "sorted-desc"));
          th.classList.add(asc ? "sorted-asc" : "sorted-desc");
          const rows = [...table.tBodies[0].rows];
          const val = (r) => r.cells[col].dataset.s;
          const isNum = rows.every((r) => val(r) === "" || !isNaN(Number(val(r))));
          rows.sort((a, b) => {
            const x = val(a), y = val(b);
            const c = isNum ? Number(x || -Infinity) - Number(y || -Infinity) : x.localeCompare(y);
            return asc ? c : -c;
          });
          rows.forEach((r) => table.tBodies[0].appendChild(r));
        });
      });
    });
  }

  function bindWidgets(el, tab, data) {
    const choose = (w, v) => {
      const req = Object.fromEntries(JSON.parse(S.keys[tab]));
      req[w] = v;
      S.keys[tab] = data.alias[keyOf(req)] || data.default;
      render(tab, true);
    };
    el.querySelectorAll(".st-widget").forEach((wEl) => {
      const w = wEl.dataset.w;
      wEl.querySelectorAll("[data-v]").forEach((b) =>
        b.addEventListener("click", () => choose(w, b.dataset.v)));
      const sel = wEl.querySelector("select");
      if (sel) sel.addEventListener("change", () => choose(w, sel.value));
    });
  }

  async function render(tab, fade) {
    const el = panel(tab);
    const data = await load(S.fuel, tab);
    let key = S.keys[tab];
    if (key && el.dataset.rendered && !el.dataset.rendered.startsWith(S.fuel + "|")) {
      // fuel switched: like Streamlit, reset widgets whose options depend on the fuel
      const req = Object.fromEntries(JSON.parse(key));
      const def = Object.fromEntries(JSON.parse(data.default));
      CFG.resetOnFuel.forEach((w) => { if (w in req) req[w] = def[w]; });
      key = data.alias[keyOf(req)];
    }
    if (!key || !data.states[key]) key = (key && data.alias[key]) || data.default;
    S.keys[tab] = key;
    const state = data.states[key];
    el.querySelectorAll(".js-plotly-plot").forEach((g) => Plotly.purge(g));
    el.innerHTML = state.html;
    el.dataset.rendered = `${S.fuel}|${key}`;
    if (fade) { el.classList.remove("fade"); void el.offsetWidth; el.classList.add("fade"); }
    drawCharts(el, state.figs);
    sortableTables(el);
    bindWidgets(el, tab, data);
  }

  function showTab(tab) {
    S.tab = tab;
    document.querySelectorAll(".st-tab").forEach((t) => {
      const on = Number(t.dataset.tab) === tab;
      t.classList.toggle("active", on);
      t.setAttribute("aria-selected", on ? "true" : "false");
    });
    document.querySelectorAll(".st-panel").forEach((p) => (p.hidden = Number(p.dataset.tab) !== tab));
    const el = panel(tab);
    if (!el.dataset.rendered || !el.dataset.rendered.startsWith(S.fuel + "|")) render(tab, true);
  }

  // fuel selector (outside the tabs)
  document.querySelectorAll('.st-widget[data-global="1"]').forEach((wEl) => {
    wEl.querySelectorAll("[data-v]").forEach((b) => b.addEventListener("click", () => {
      if (b.dataset.v === S.fuel) return;
      S.fuel = b.dataset.v;
      wEl.querySelectorAll("[data-v]").forEach((x) => {
        const on = x === b;
        x.classList.toggle("active", on);
        x.setAttribute("aria-pressed", on ? "true" : "false");
      });
      render(S.tab, true);
    }));
  });

  document.querySelectorAll(".st-tab").forEach((t) =>
    t.addEventListener("click", () => showTab(Number(t.dataset.tab))));

  render(0, false);
})();
