// Page logic shared by index.html and paper.html: loads data.json, fills the numbers in the text, draws the figures,
// and switches between the interactive views and the static publication figures (PDF/SVG).
// Each page defines S = { layout(extra), col, cfg, style } before loading this file.
(function () {
  const { P, fmt } = window.Figs;
  const $ = id => document.getElementById(id);
  const sel1 = q => document.querySelector(q);
  const get = (o, path) => path.split(".").reduce((a, k) => (a == null ? undefined : a[k]), o);
  const FMT = { f0: x => fmt(x, 0), f1: x => fmt(x, 1), f2: x => fmt(x, 2), f3: x => fmt(x, 3) };
  const stat = (v, l) => `<div class="stat"><b>${v}</b><span>${l}</span></div>`;
  const on = id => (sel1(`#${id} .on`) || {}).dataset || {};
  const math = el => { if (window.renderMathInElement) renderMathInElement(el, { delimiters: [{ left: "$", right: "$", display: false }], throwOnError: false }); };

  // Static figures: view id -> function giving the figure name for the current controls
  const STATIC = {
    "plot-A1": () => "A_surfaces", "plot-B1": () => "B_normals",
    "plot-C1": () => "C_gauss_bonnet", "plot-C2": () => (on("C2-c").c === "range" ? "C_curvature_range" : "C_gauss_bonnet"),
  };
  Object.keys(STATIC).forEach(id => {
    if (!$(id)) return;
    const fig = document.createElement("figure"); fig.className = "rootfig"; fig.id = id + "-root";
    fig.innerHTML = `<a target="_blank" rel="noopener"><img alt="figure"></a><figcaption>Publication figure (matplotlib) · click for the PDF</figcaption>`;
    $(id).after(fig);
  });
  let staticMode = false;
  function updateFigures() {
    Object.entries(STATIC).forEach(([id, f]) => {
      const plot = $(id), fig = $(id + "-root"); if (!plot || !fig) return;
      const name = staticMode ? f() : null;
      plot.classList.toggle("has-root", !!name); fig.classList.toggle("has", !!name);
      if (name) { const img = fig.querySelector("img"); if (!img.src.endsWith(name + ".svg")) { img.src = `figures/${name}.svg`; img.alt = name; fig.querySelector("a").href = `figures/${name}.pdf`; } }
    });
    if (!staticMode && window.Plotly) document.querySelectorAll(".plot").forEach(p => { if (p.data) Plotly.Plots.resize(p); });
  }
  function setView(v) {
    staticMode = v === "root"; document.body.classList.toggle("root-mode", staticMode);
    document.querySelectorAll("#view button").forEach(b => b.classList.toggle("on", b.dataset.v === v));
    try { localStorage.setItem("view", v); } catch (e) {}
    updateFigures();
  }
  document.querySelectorAll("#view button").forEach(b => b.onclick = () => setView(b.dataset.v));
  function seg(id, cb) {
    const el = $(id); if (!el) return;
    el.querySelectorAll("button").forEach(b => b.onclick = () => {
      el.querySelectorAll("button").forEach(x => x.classList.toggle("on", x === b));
      cb(b.dataset.c); if (staticMode) updateFigures();
    });
  }

  fetch("data.json").then(r => r.json()).then(D => {
    document.querySelectorAll("[data-k]").forEach(el => {
      const v = get(D, el.dataset.k);
      if (v === undefined || v === null) { el.textContent = "?"; return; }
      el.innerHTML = el.dataset.f ? FMT[el.dataset.f](v) : v;
    });
    if ($("figlist")) $("figlist").innerHTML = D.S.figs.map(f => `<a href="figures/${f}.pdf" target="_blank" rel="noopener">${f}</a>`).join("");
    if ($("kpis")) $("kpis").innerHTML = (D.S.kpis || []).map(([v, l]) => `<div class="kpi"><b>${v}</b><span>${l}</span></div>`).join("");
    ["A", "B", "C"].forEach(m => { if ($("stats-" + m)) $("stats-" + m).innerHTML = (D.S["stats" + m] || []).map(([v, l]) => stat(v, l)).join(""); });
    ["cmp-table", "surf-table", "edge-table", "gb-table"].forEach(t => { if ($(t)) $(t).innerHTML += (D.S[t] || []).map(r => "<tr>" + r.map((c, i) => `<td${i ? ' class="num"' : ""}>${c}</td>`).join("") + "</tr>").join(""); });
    if ($("A1-s")) $("A1-s").innerHTML = D.order.map((k, i) => `<button data-c="${k}"${i === 1 ? ' class="on"' : ""}>${D.names[k]}</button>`).join("");

    const state = { A1s: "octa", A1m: "all", B1: "edges", C2: "integral" };
    const draw = { B1: () => P.normals(S, D, state.B1), C1: () => P.conv(S, D), C2: () => P.scan(S, D, state.C2) };
    seg("B1-c", v => { state.B1 = v; draw.B1(); });
    seg("C2-c", v => { state.C2 = v; draw.C2(); });
    window.redraw = () => Object.entries(draw).forEach(([k, f]) => { try { if ($("plot-" + k)) f(); } catch (e) { console.error(k, e); } });
    window.redraw();

    // 3D view, loaded as a module so that the rest of the page does not depend on WebGL
    if ($("plot-A1")) import("./viewer.js").then(({ makeViewer }) => {
      const viewer = makeViewer($("plot-A1"), D, S.style);
      const show = () => { viewer.build(state.A1s, state.A1m); if ($("A1-note")) { $("A1-note").innerHTML = D.A[state.A1s].title + ": " + D.A[state.A1s].tiles + " tiles" + (state.A1s === "plane" ? " per lattice cell (" + D.A.plane.tiles_shown + " drawn)" : "") + ", edge type " + D.S["surf-table"][D.order.indexOf(state.A1s)][1] + "."; math($("A1-note")); } };
      seg("A1-s", v => { state.A1s = v; show(); });
      seg("A1-m", v => { state.A1m = v; show(); });
      show();
    }).catch(e => { $("plot-A1").innerHTML = '<p class="note">The 3D view needs WebGL; the PDF switch in the top bar shows the static figure.</p>'; console.error(e); });

    let v0 = "live";
    try { v0 = new URLSearchParams(location.search).get("view") || localStorage.getItem("view") || "live"; } catch (e) {}
    setView(v0 === "root" ? "root" : "live");
    math(document.body);
  });
  window.addEventListener("load", () => math(document.body));

  const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } }), { threshold: 0.05 });
  document.querySelectorAll(".reveal").forEach(el => io.observe(el));

  // Hero (Web page only): the plane tiling of module A seen from above. The four sides of each tile are the
  // same curve turned by quarter turns about the two kinds of 4-fold centres, so the tiles stay congruent
  // while the curve changes.
  const cv = $("wave");
  if (cv) {
    const ctx = cv.getContext("2d"), reduce = matchMedia("(prefers-reduced-motion: reduce)").matches, t0 = performance.now();
    const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
    function frame(now) {
      const dpr = devicePixelRatio, w = cv.width = cv.clientWidth * dpr, h = cv.height = cv.clientHeight * dpr;
      ctx.clearRect(0, 0, w, h);
      const narrow = cv.clientWidth < 700, x0 = narrow ? 0.04 * w : 0.63 * w, x1 = narrow ? 0.96 * w : 0.985 * w, y0 = 0.08 * h, y1 = (narrow ? 0.94 : 0.62) * h;
      const t = reduce ? 2.0 : (now - t0) / 1000, amp = 0.16 * Math.sin(t * 0.6), amp2 = 0.12 * Math.sin(t * 0.43 + 1);
      const cell = (x1 - x0) / 4, ny = Math.ceil((y1 - y0) / cell) + 1, nx = Math.ceil((x1 - x0) / cell) + 1;
      ctx.save(); ctx.beginPath(); ctx.rect(x0, y0, x1 - x0, y1 - y0); ctx.clip();
      ctx.lineWidth = 1.6 * dpr; ctx.lineJoin = "round";
      const N = 24, half = cell / 2;
      // one side from a 4-fold centre O to a 2-fold point, as offsets (along, across) in units of half a cell
      const sideO = k => { const s = k / N; return [s, amp * Math.sin(2 * Math.PI * s)]; };
      const sideC = k => { const s = k / N; return [s, amp2 * Math.sin(Math.PI * s) ** 2]; };
      for (let j = -1; j < ny; j++) for (let i = -1; i < nx; i++) {
        const ox = x0 + i * cell, oy = y0 + j * cell;
        [[ox, oy, sideO, css("--accent")], [ox + half, oy + half, sideC, css("--accent-3")]].forEach(([cx, cy, f, col]) => {
          ctx.strokeStyle = col; ctx.globalAlpha = 0.75;
          for (let q = 0; q < 4; q++) {
            const c = Math.cos(q * Math.PI / 2), s = Math.sin(q * Math.PI / 2);
            ctx.beginPath();
            for (let k = 0; k <= N; k++) { const [a, b] = f(k), px = cx + half * (c * a - s * b), py = cy + half * (s * a + c * b); k ? ctx.lineTo(px, py) : ctx.moveTo(px, py); }
            ctx.stroke();
          }
          ctx.globalAlpha = 1; ctx.fillStyle = col; ctx.beginPath(); ctx.arc(cx, cy, 3 * dpr, 0, 2 * Math.PI); ctx.fill();
        });
      }
      ctx.restore();
      if (!reduce) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }
})();
