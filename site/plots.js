// Interactive figures shared by index.html (Web) and paper.html (Paper).
// Each page passes its own style: S.layout(extra) -> Plotly layout, S.col -> named colours, S.cfg -> Plotly config.
// Every number drawn comes from data.json, built by scripts/build_site.py from results/*.json.
(function () {
  const fmt = (x, d = 2) => (x === null || x === undefined || isNaN(x)) ? "–" : Number(x).toFixed(d);
  const colOf = (S, i) => [S.col.c1, S.col.c2, S.col.c3, S.col.c4][i % 4];
  const FLOOR = 1e-16;
  const P = {};

  // B: angle between the normals of the two tiles along every shared edge
  P.normals = (S, D, which) => {
    const tr = [];
    D.order.forEach((k, i) => D.B[k][which].forEach((r, j) => tr.push({
      x: r.u, y: r.angle_deg.map(v => Math.max(v, FLOOR)), mode: "lines", name: D.names[k], legendgroup: k, showlegend: j === 0,
      line: { color: colOf(S, i), width: 1.4 } })));
    Plotly.react("plot-B1", tr, S.layout({
      xaxis: { title: { text: "position along the edge" }, range: [0, 1] },
      yaxis: { title: { text: "angle between normals (deg)" }, type: "log", range: [-16, 3], exponentformat: "power", dtick: 3 },
      legend: { orientation: "h", y: -0.33, x: 0, xanchor: "left", yanchor: "top", font: { size: 11 } }, margin: { l: 66, r: 12, t: 8, b: 104 } }), S.cfg);
  };

  // C: convergence of the quadrature
  P.conv = (S, D) => {
    const tr = D.order.map((k, i) => ({ x: D.C[k].convergence.map(r => r.order), y: D.C[k].convergence.map(r => Math.max(r.error, 1e-17)),
      mode: "lines+markers", name: D.names[k], line: { color: colOf(S, i), width: 1.6 }, marker: { color: colOf(S, i), size: 6 } }));
    Plotly.react("plot-C1", tr, S.layout({
      xaxis: { title: { text: "Gauss–Legendre points per direction and panel" } },
      yaxis: { title: { text: "|∫ K dA − 2πχ/m|" }, type: "log", range: [-17, 0], exponentformat: "power", dtick: 3 },
      legend: { orientation: "h", y: -0.33, x: 0, xanchor: "left", yanchor: "top", font: { size: 11 } }, margin: { l: 66, r: 12, t: 8, b: 104 } }), S.cfg);
  };

  // C: the integral against the deformation amplitude, and the curvature range on the tile
  P.scan = (S, D, what) => {
    const tr = [];
    D.order.forEach((k, i) => {
      const sc = D.C[k].scan, e0 = sc[sc.length - 1].e / 1.5, x = sc.map(r => r.e / e0), c = colOf(S, i);
      if (what === "range") {
        tr.push({ x, y: sc.map(r => r.k_max), mode: "lines", name: D.names[k], legendgroup: k, line: { color: c, width: 1.6 } });
        tr.push({ x, y: sc.map(r => r.k_min), mode: "lines", name: D.names[k], legendgroup: k, showlegend: false, line: { color: c, width: 1.6, dash: "dot" } });
      } else {
        tr.push({ x, y: sc.map(r => r.integral / Math.PI), mode: "lines+markers", name: D.names[k], line: { color: c, width: 1.6 }, marker: { color: c, size: 6 } });
      }
    });
    Plotly.react("plot-C2", tr, S.layout({
      xaxis: { title: { text: "deformation amplitude e / e₀" } },
      yaxis: what === "range" ? { title: { text: "largest (solid) and smallest (dotted) K on the tile" } } : { title: { text: "∫ K dA over one tile, in units of π" }, range: [-0.1, 0.95] },
      legend: { orientation: "h", y: -0.33, x: 0, xanchor: "left", yanchor: "top", font: { size: 11 } }, margin: { l: 66, r: 12, t: 8, b: 104 } }), S.cfg);
  };

  window.Figs = { P, fmt };
})();
