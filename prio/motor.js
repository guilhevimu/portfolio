/* PRIO no navegador: as mesmas regras e o mesmo algoritmo de motor.py, em passos curtos para a tela acompanhar. */
(function (raiz) {
  "use strict";
  const MULTA = 1e6;

  function sorte(s) { // mulberry32
    return () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  }

  function matriz(c) {
    const ob = c.obras, H = c.meses, pos = new Map(ob.map((o, i) => [o.id, i]));
    const regs = Object.keys(c.equipes).sort(), subs = [...new Set(ob.map(o => o.subestacao))].sort();
    const alts = [...new Set(ob.filter(o => o.alternativa).map(o => o.alternativa))].sort();
    const d = {
      H, T: c.horizonte_valor, n: ob.length, custo: ob.map(o => o.custo), valor: ob.map(o => o.valor_mes), dur: ob.map(o => o.duracao), eq: ob.map(o => o.equipes),
      reg: ob.map(o => regs.indexOf(o.regional)), sub: ob.map(o => o.desligamento ? subs.indexOf(o.subestacao) : -1), exp: ob.map(o => o.exposta),
      prazo: ob.map(o => o.prazo == null ? -1 : o.prazo), dep: ob.map(o => o.depende_de ? pos.get(o.depende_de) : -1),
      alt: ob.map(o => o.alternativa ? alts.indexOf(o.alternativa) : -1), fixo: ob.map(o => o.inicio_fixo == null ? -1 : o.inicio_fixo),
      orc: c.orcamento.slice(), cap: regs.map(g => c.equipes[g].slice()), nsub: subs.length, nalt: alts.length, regs,
      seca: regs.map(g => Array.from({ length: H }, (_, t) => !((c.chuva || {})[g] || []).includes(t)))
    };
    d.urg = d.prazo.map(p => p >= 0);
    d.prazo.forEach((p, i) => { if (p >= 0) { let j = d.dep[i]; while (j >= 0) { d.urg[j] = true; j = d.dep[j]; } } });
    d.filhos = Array.from({ length: d.n }, () => []);
    d.dep.forEach((j, i) => { if (j >= 0) d.filhos[j].push(i); });
    d.razao = [...Array(d.n).keys()].sort((a, b) => d.valor[b] / d.custo[b] - d.valor[a] / d.custo[a]);
    return d;
  }

  class Plano { // estado do plano: dinheiro, equipes e subestações que sobram em cada mês
    constructor(d) {
      this.d = d; this.ini = new Int16Array(d.n).fill(-1); this.orc = Float64Array.from(d.orc);
      this.cap = Float64Array.from(d.cap.flat()); this.sub = new Int8Array(d.nsub * d.H); this.usada = new Int8Array(d.nalt + 1);
      for (let i = 0; i < d.n; i++) if (d.fixo[i] >= 0) this.poe(i, d.fixo[i], 1);
    }
    foto() { return [this.ini.slice(), this.orc.slice(), this.cap.slice(), this.sub.slice(), this.usada.slice()]; }
    volta(f) { [this.ini, this.orc, this.cap, this.sub, this.usada] = f; }
    poe(i, s, k) {
      const d = this.d, H = d.H;
      for (let t = s; t < s + d.dur[i]; t++) { this.orc[t] -= k * d.custo[i] / d.dur[i]; this.cap[d.reg[i] * H + t] -= k * d.eq[i]; if (d.sub[i] >= 0) this.sub[d.sub[i] * H + t] += k; }
      if (d.alt[i] >= 0) this.usada[d.alt[i]] += k;
      this.ini[i] = k > 0 ? s : -1;
    }
    cabe(i, s) {
      const d = this.d, H = d.H, f = s + d.dur[i], p = d.custo[i] / d.dur[i];
      if (f > H) return false;
      for (let t = s; t < f; t++) if (this.orc[t] < p - 1e-9 || this.cap[d.reg[i] * H + t] < d.eq[i] || (d.exp[i] && !d.seca[d.reg[i]][t]) || (d.sub[i] >= 0 && this.sub[d.sub[i] * H + t])) return false;
      return true;
    }
    depOk(i, s) { const j = this.d.dep[i]; return j < 0 || (this.ini[j] >= 0 && this.ini[j] + this.d.dur[j] <= s); }
    pode(i, s) {
      const d = this.d;
      return s >= 0 && !(d.prazo[i] >= 0 && s + d.dur[i] > d.prazo[i]) && !(d.alt[i] >= 0 && this.usada[d.alt[i]] > 0) && this.depOk(i, s) && this.cabe(i, s);
    }
    primeiro(i) { for (let s = 0; s <= this.d.H - this.d.dur[i]; s++) if (this.pode(i, s)) { this.poe(i, s, 1); return true; } return false; }
    tira(i) { const p = [i]; while (p.length) { const a = p.pop(); if (this.ini[a] < 0) continue; this.poe(a, this.ini[a], -1); for (const b of this.d.filhos[a]) if (this.ini[b] >= 0) p.push(b); } }
    valor() { const d = this.d; let v = 0; for (let i = 0; i < d.n; i++) if (this.ini[i] >= 0) v += d.valor[i] * (d.T - this.ini[i] - d.dur[i]); else if (d.prazo[i] >= 0) v -= MULTA; return v; }
  }

  function encaixar(d, ordem) {
    const p = new Plano(d);
    for (const leva of [true, false]) for (let mudou = true; mudou;) { mudou = false; for (const i of ordem) if (p.ini[i] < 0 && d.urg[i] === leva && p.primeiro(i)) mudou = true; }
    return p;
  }
  function ordemSimples(d) {
    const pr = d.prazo.map(p => p >= 0 ? p : 99);
    return [...Array(d.n).keys()].sort((a, b) => pr[a] - pr[b] || d.valor[b] / d.custo[b] - d.valor[a] / d.custo[a] || a - b);
  }
  const simples = d => encaixar(d, ordemSimples(d));

  function buscar(p, passos, t0, t1, rnd) {
    const d = p.d, n = d.n; let v = p.valor(), mv = v, melhor = p.ini.slice();
    const inteiro = k => Math.floor(rnd() * k);
    for (let q = 0; q < passos; q++) {
      const i = inteiro(n); if (d.fixo[i] >= 0) continue;
      const lim = (d.prazo[i] >= 0 ? d.prazo[i] : d.H) - d.dur[i]; if (lim < 0) continue;
      let s = inteiro(lim + 1); if (s === p.ini[i]) continue;
      if (p.ini[i] > 0 && s > p.ini[i] && rnd() < 0.5) s = inteiro(p.ini[i]);
      if (d.exp[i]) { let ok = true; for (let t = s; t < s + d.dur[i]; t++) ok = ok && d.seca[d.reg[i]][t]; if (!ok) continue; }
      if (!p.depOk(i, s)) continue;
      const antes = p.foto();
      if (p.ini[i] >= 0) { p.poe(i, p.ini[i], -1); for (const b of d.filhos[i]) if (p.ini[b] >= 0 && p.ini[b] < s + d.dur[i]) p.tira(b); }
      if (d.alt[i] >= 0 && p.usada[d.alt[i]] > 0) for (let b = 0; b < n; b++) if (d.alt[b] === d.alt[i] && p.ini[b] >= 0) p.tira(b);
      let ok = true;
      while (!p.cabe(i, s)) {
        let esc = -1, pior = 1e18;
        for (let b = 0; b < n; b++) {
          const sb = p.ini[b]; if (sb < 0 || d.fixo[b] >= 0 || b === i || b === d.dep[i] || sb >= s + d.dur[i] || sb + d.dur[b] <= s) continue;
          let toca = false;
          for (let t = Math.max(s, sb); t < Math.min(s + d.dur[i], sb + d.dur[b]) && !toca; t++)
            toca = p.orc[t] < d.custo[i] / d.dur[i] - 1e-9 || (d.reg[b] === d.reg[i] && p.cap[d.reg[i] * d.H + t] < d.eq[i]) || (d.sub[i] >= 0 && d.sub[b] === d.sub[i]);
          if (toca) { const k = (d.valor[b] * (d.T - sb - d.dur[b]) + (d.prazo[b] >= 0 ? MULTA : 0)) / d.custo[b] * rnd(); if (k < pior) { esc = b; pior = k; } }
        }
        if (esc < 0) { ok = false; break; }
        p.tira(esc);
      }
      if (ok && p.depOk(i, s)) {
        p.poe(i, s, 1);
        for (const b of d.razao) if (p.ini[b] < 0 && rnd() >= 0.3) p.primeiro(b);
        const w = p.valor(), tt = t0 * Math.pow(t1 / t0, q / passos);
        if (w >= v || rnd() < Math.exp((w - v) / tt)) { v = w; if (v > mv) { mv = v; melhor = p.ini.slice(); } continue; }
      }
      p.volta(antes);
    }
    return { ini: melhor, v: mv };
  }
  function montar(d, ini) { const p = new Plano(d); for (let i = 0; i < d.n; i++) if (ini[i] >= 0 && p.ini[i] < 0) p.poe(i, ini[i], 1); return p; }
  function cruzar(d, a, b, rnd) {
    const p = new Plano(d), o = [...Array(d.n).keys()];
    for (let i = d.n - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [o[i], o[j]] = [o[j], o[i]]; }
    for (const leva of [true, false]) for (let r = 0; r < 3; r++) for (const i of o) {
      if (p.ini[i] >= 0 || d.urg[i] !== leva) continue;
      const par = rnd() < 0.6 ? [a[i], b[i]] : [b[i], a[i]];
      for (const s of par) if (p.pode(i, s)) { p.poe(i, s, 1); break; }
    }
    const nota = d.valor.map((v, i) => v / d.custo[i] * Math.exp((rnd() + rnd() + rnd() - 1.5) * 0.4) + (d.urg[i] ? 1e3 : 0));
    for (const i of o.sort((x, y) => nota[y] - nota[x])) if (p.ini[i] < 0) p.primeiro(i);
    return p;
  }

  /* gerador: a cada passo devolve {geracao, melhor, ini} para a tela desenhar */
  function* genetico(d, semente, g) {
    const rnd = sorte(semente + 1), base = ordemSimples(d), P = [];
    const calor = v => 0.001 * Math.abs(v > 0 ? v : 1e4);
    const top = () => P.reduce((a, b) => b.v > a.v ? b : a);
    for (let k = 0; k < g.populacao; k++) {
      const pos = new Float64Array(d.n); base.forEach((i, j) => pos[i] = j + (k ? (rnd() + rnd() + rnd() - 1.5) * d.n * 0.8 * k / g.populacao : 0));
      const p = encaixar(d, k ? [...base].sort((a, b) => pos[a] - pos[b]) : base), v = p.valor();
      if (!k) yield { geracao: 0, melhor: v, ini: p.ini.slice(), nascendo: true };
      P.push(buscar(p, g.busca_inicial, 4 * calor(v), calor(v) / 25, rnd));
      const m = top(); yield { geracao: 0, melhor: m.v, ini: m.ini, nascendo: true };
    }
    let parado = 0;
    for (let ger = 1; ger <= g.geracoes && parado < g.parada; ger++) {
      const antes = top().v;
      for (let f = 0; f < g.filhos; f++) {
        const t = () => { const a = P[Math.floor(rnd() * P.length)], b = P[Math.floor(rnd() * P.length)]; return a.v > b.v ? a : b; };
        const p = cruzar(d, t().ini, t().ini, rnd), c = calor(antes), r = buscar(p, g.busca_passos, c, c / 100, rnd);
        if (!P.some(q => q.ini.every((x, i) => x === r.ini[i]))) { let pior = 0; P.forEach((q, i) => { if (q.v < P[pior].v) pior = i; }); if (r.v > P[pior].v) P[pior] = r; }
        const m = top(); yield { geracao: ger, melhor: m.v, ini: m.ini };
      }
      parado = top().v > antes + 1e-9 ? 0 : parado + 1;
    }
  }

  /* conferidor à parte, direto na carteira */
  function violacoes(c, ini) {
    const v = [], H = c.meses, por = new Map(c.obras.map((o, i) => [o.id, i])), gasto = Array(H).fill(0), gente = {}, parada = {}, alt = {};
    c.obras.forEach((o, i) => {
      const s = ini[i];
      if (s < 0) { if (o.prazo != null) v.push(["prazo", o.id]); if (o.inicio_fixo != null) v.push(["em andamento", o.id]); return; }
      const f = s + o.duracao; if (f > H) { v.push(["fora do ano", o.id]); return; }
      for (let t = s; t < f; t++) {
        gasto[t] += o.custo / o.duracao; const g = o.regional + "|" + t; gente[g] = (gente[g] || 0) + o.equipes;
        if (o.desligamento) { const k = o.subestacao + "|" + t; parada[k] = (parada[k] || 0) + 1; }
        if (o.exposta && ((c.chuva || {})[o.regional] || []).includes(t)) v.push(["chuva", o.id]);
      }
      if (o.prazo != null && f > o.prazo) v.push(["prazo", o.id]);
      if (o.inicio_fixo != null && s !== o.inicio_fixo) v.push(["em andamento", o.id]);
      if (o.depende_de) { const j = por.get(o.depende_de); if (ini[j] < 0 || ini[j] + c.obras[j].duracao > s) v.push(["dependência", o.id]); }
      if (o.alternativa) alt[o.alternativa] = (alt[o.alternativa] || 0) + 1;
    });
    gasto.forEach((x, t) => { if (x > c.orcamento[t] + 1e-6) v.push(["orçamento", t]); });
    for (const k in gente) { const [g, t] = k.split("|"); if (gente[k] > c.equipes[g][t]) v.push(["equipe", k]); }
    for (const k in parada) if (parada[k] > 1) v.push(["desligamento", k]);
    for (const k in alt) if (alt[k] > 1) v.push(["alternativa", k]);
    return v;
  }
  function valor(c, ini) { return c.obras.reduce((a, o, i) => a + (ini[i] >= 0 ? o.valor_mes * (c.horizonte_valor - ini[i] - o.duracao) : 0), 0); }

  const api = { matriz, simples, genetico, violacoes, valor, montar };
  if (typeof module !== "undefined") module.exports = api; else raiz.PRIO = api;
})(typeof self !== "undefined" ? self : this);
