/* Detector no navegador: mesma preparação e mesma leitura da saída de modelo.py. A foto não sai do aparelho. */
(function (raiz) {
  "use strict";
  const L = 640, A = 384;
  function iou(a, b) {
    const w = Math.min(a[2], b[2]) - Math.max(a[0], b[0]), h = Math.min(a[3], b[3]) - Math.max(a[1], b[1]);
    if (w <= 0 || h <= 0) return 0;
    const i = w * h; return i / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i);
  }
  function nms(c, corte = 0.5) { const f = []; for (const x of c) if (f.every(y => iou(x.c, y.c) < corte)) { f.push(x); if (f.length === 60) break; } return f; }
  /* saida: Float32Array de N x 8 (centro x, centro y, largura, altura, objeto, isolador, quebra, descarga) */
  function ler(saida, e, minimo = 0.01) {
    const iso = [], def = [];
    for (let i = 0; i < saida.length; i += 8) {
      const o = saida[i + 4]; if (o < minimo) continue;
      const c = [(saida[i] - saida[i + 2] / 2) / e, (saida[i + 1] - saida[i + 3] / 2) / e, (saida[i] + saida[i + 2] / 2) / e, (saida[i + 1] + saida[i + 3] / 2) / e];
      const a = o * saida[i + 5], b = o * saida[i + 6], d = o * saida[i + 7];
      if (a > minimo) iso.push({ c, s: a, t: 0 });
      if (Math.max(b, d) > minimo) def.push({ c, s: Math.max(b, d), t: d > b ? 2 : 1 });
    }
    const o = v => nms(v.sort((x, y) => y.s - x.s).slice(0, 300));
    return { isolador: o(iso), defeito: o(def) };
  }
  /* rgba: pixels já encaixados em 640 x 384 com fundo 114 */
  function entrada(rgba) {
    const x = new Float32Array(3 * L * A), n = L * A;
    for (let i = 0; i < n; i++) { x[i] = rgba[4 * i + 2]; x[n + i] = rgba[4 * i + 1]; x[2 * n + i] = rgba[4 * i]; }
    return x;
  }
  const api = { L, A, iou, ler, entrada };
  if (typeof module !== "undefined") module.exports = api; else raiz.SIS = api;
})(typeof self !== "undefined" ? self : this);
