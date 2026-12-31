/* O mesmo portão de portao.py, para o navegador. */
(function (raiz) {
  "use strict";
  const PADRAO = { margem: 0.05, alfa: 0.05, passo: 50, maximo: 1000, forma: 0.25 }, guarda = {};
  function erfc(x) { // Numerical Recipes, erro relativo abaixo de 1,2e-7
    const z = Math.abs(x), t = 1 / (1 + 0.5 * z);
    const r = t * Math.exp(-z * z - 1.26551223 + t * (1.00002368 + t * (0.37409196 + t * (0.09678418 + t * (-0.18628806 + t * (0.27886807 + t * (-1.13520398 + t * (1.48851587 + t * (-0.82215223 + t * 0.17087277)))))))));
    return x >= 0 ? r : 2 - r;
  }
  const phi = x => 0.5 * erfc(-x / Math.SQRT2);
  function limites(k, forma, alfa) {
    const ch = [k, forma, alfa].join(); if (guarda[ch]) return guarda[ch];
    const pts = 161;
    function cruza(c) {
      let total = 0, g = [0], d = [1];
      for (let i = 0; i < k; i++) {
        const b = c * Math.pow((i + 1) / k, forma - 0.5) * Math.sqrt(i + 1); let q = 0;
        for (let j = 0; j < g.length; j++) q += d[j] * (1 - phi(b - g[j])); total += q;
        const a = -6 * Math.sqrt(k), h = (b - a) / (pts - 1), ng = new Float64Array(pts), nd = new Float64Array(pts);
        for (let j = 0; j < pts; j++) { const x = a + h * j; let s = 0; for (let m = 0; m < g.length; m++) { const u = x - g[m]; if (Math.abs(u) < 8) s += d[m] * Math.exp(-0.5 * u * u); } ng[j] = x; nd[j] = s / Math.sqrt(2 * Math.PI) * (j === 0 || j === pts - 1 ? h / 2 : h); }
        g = ng; d = nd;
      }
      return total;
    }
    let a = 1, b = 6; for (let i = 0; i < 22; i++) { const m = (a + b) / 2; if (cruza(m) > alfa) a = m; else b = m; }
    return guarda[ch] = Array.from({ length: k }, (_, i) => b * Math.pow((i + 1) / k, forma - 0.5));
  }
  function decidir(dif, cfg) {
    const c = { ...PADRAO, ...cfg }, k = Math.floor(c.maximo / c.passo), z = limites(k, c.forma, c.alfa), trilha = []; let s = 0, s2 = 0;
    const N = Math.min(dif.length, k * c.passo);
    for (let i = 1; i <= N; i++) {
      const d = dif[i - 1]; s += d; s2 += d * d;
      if (i % c.passo) continue;
      const m = s / (i + 2), ep = Math.sqrt(Math.max((s2 + 1) / (i + 2) - m * m, 1e-12) / (i + 2)), q = z[i / c.passo - 1];
      trilha.push({ n: i, dif: m, baixo: m - q * ep, alto: m + q * ep });
      if (m - q * ep > -c.margem) return { decisao: "liberar", n: i, trilha };
      if (m + q * ep < 0) return { decisao: "barrar", n: i, trilha };
    }
    return { decisao: "faltam casos", n: N, trilha };
  }
  const api = { limites, decidir, PADRAO };
  if (typeof module !== "undefined") module.exports = api; else raiz.PORTAO = api;
})(typeof self !== "undefined" ? self : this);
