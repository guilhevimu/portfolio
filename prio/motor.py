"""Encaixe das obras nas regras, algoritmo genético e regras simples."""
import json, time
from pathlib import Path
import numpy as np
from numba import njit
import exato

CFG = json.loads((Path(__file__).parent / "regras.json").read_text(encoding="utf-8"))


def matriz(c):
    """Transforma a carteira em vetores para o encaixe."""
    ob, H = c["obras"], c["meses"]
    pos = {o["id"]: i for i, o in enumerate(ob)}
    regs, subs = sorted(c["equipes"]), sorted({o["subestacao"] for o in ob})
    alts = sorted({o["alternativa"] for o in ob if o["alternativa"]})
    seca = np.ones((len(regs), H), np.int64)
    for g, m in c.get("chuva", {}).items():
        if g in regs:
            seca[regs.index(g), [x for x in m if x < H]] = 0
    v = lambda f, t=np.int64: np.array([f(o) for o in ob], t)
    ou = lambda x, p: p if x is None else x
    d = dict(H=H, T=c["horizonte_valor"], custo=v(lambda o: o["custo"], float), valor=v(lambda o: o["valor_mes"], float),
             dur=v(lambda o: o["duracao"]), eq=v(lambda o: o["equipes"]), reg=v(lambda o: regs.index(o["regional"])),
             sub=v(lambda o: subs.index(o["subestacao"]) if o["desligamento"] else -1), exp=v(lambda o: int(o["exposta"])),
             prazo=v(lambda o: ou(o["prazo"], -1)), dep=v(lambda o: pos[o["depende_de"]] if o["depende_de"] else -1),
             alt=v(lambda o: alts.index(o["alternativa"]) if o["alternativa"] else -1), fixo=v(lambda o: ou(o["inicio_fixo"], -1)),
             orc=np.array(c["orcamento"], float), cap=np.array([c["equipes"][g] for g in regs], np.int64), seca=seca,
             nsub=len(subs), nalt=len(alts))
    # quem puxa quem: obrigatória, e tudo de que ela depende, entra na primeira leva
    urg = (d["prazo"] >= 0).astype(np.int64)
    for i in np.where(urg)[0]:
        j = d["dep"][i]
        while j >= 0:
            urg[j], j = 1, d["dep"][j]
    d["urg"] = urg
    return d


CAMPOS = ("H", "T", "custo", "valor", "dur", "eq", "reg", "sub", "exp", "prazo", "dep", "alt", "fixo", "orc", "cap", "seca", "nsub", "nalt", "urg")


@njit(inline="always")
def _cabe(i, s, H, custo, dur, eq, reg, sub, exp, orc, cap, seca, sube):
    f = s + dur[i]
    if f > H:
        return False
    p = custo[i] / dur[i]
    for t in range(s, f):
        if orc[t] < p - 1e-9 or cap[reg[i], t] < eq[i]:
            return False
        if exp[i] and not seca[reg[i], t]:
            return False
        if sub[i] >= 0 and sube[sub[i], t]:
            return False
    return True


@njit(cache=True)
def encaixar(ordem, adia, H, T, custo, valor, dur, eq, reg, sub, exp, prazo, dep, alt, fixo, orc0, cap0, seca, nsub, nalt, urg):
    """Percorre a ordem e põe cada obra no primeiro mês possível. adia[i] pula os primeiros meses possíveis."""
    n = len(custo)
    orc, cap = orc0.copy(), cap0.copy()
    sube, usada = np.zeros((nsub, H), np.int64), np.zeros(max(nalt, 1), np.int64)
    ini = np.full(n, -1)

    def marca(i, s):
        ini[i] = s
        for t in range(s, s + dur[i]):
            orc[t] -= custo[i] / dur[i]
            cap[reg[i], t] -= eq[i]
            if sub[i] >= 0:
                sube[sub[i], t] = 1
        if alt[i] >= 0:
            usada[alt[i]] = 1

    for i in range(n):
        if fixo[i] >= 0:
            marca(i, fixo[i])
    for leva in (1, 0):
        mudou = True
        while mudou:
            mudou = False
            for i in ordem:
                if ini[i] >= 0 or urg[i] != leva or (alt[i] >= 0 and usada[alt[i]]):
                    continue
                s0 = 0
                if dep[i] >= 0:
                    if ini[dep[i]] < 0:
                        continue
                    s0 = ini[dep[i]] + dur[dep[i]]
                lim = (prazo[i] if prazo[i] >= 0 else H) - dur[i]
                pula, ult = adia[i], -1
                for s in range(s0, lim + 1):
                    if _cabe(i, s, H, custo, dur, eq, reg, sub, exp, orc, cap, seca, sube):
                        ult = s
                        if pula == 0:
                            break
                        pula -= 1
                if ult >= 0:
                    marca(i, ult)
                    mudou = True
    v, falta = 0.0, 0
    for i in range(n):
        if ini[i] >= 0:
            v += valor[i] * (T - ini[i] - dur[i])
        elif prazo[i] >= 0:
            falta += 1
    return ini, v, falta


def plano(d, ordem, adia=None):
    a = np.zeros(len(d["custo"]), np.int64) if adia is None else adia
    return encaixar(np.asarray(ordem, np.int64), a, *[d[k] for k in CAMPOS])


def ordem_simples(d, por="razao"):
    s = d["valor"] / d["custo"] if por == "razao" else d["valor"]
    pr = np.where(d["prazo"] >= 0, d["prazo"], 99)
    return np.lexsort((-s, pr))


def simples(d, por="razao"):
    return plano(d, ordem_simples(d, por))


# ---------------------------------------------------------------- algoritmo genético
# Cada indivíduo é um plano pronto (mês de início de cada obra, -1 se ficou fora) e nunca quebra regra.
# O que falta (obra com prazo de fora) custa MULTA, então some sozinho.
MULTA = 1e6


@njit(cache=True)
def _poe(i, s, sinal, ini, orc, cap, sube, usada, custo, dur, eq, reg, sub, alt):
    for t in range(s, s + dur[i]):
        orc[t] -= sinal * custo[i] / dur[i]
        cap[reg[i], t] -= sinal * eq[i]
        if sub[i] >= 0:
            sube[sub[i], t] += sinal
    if alt[i] >= 0:
        usada[alt[i]] += sinal
    ini[i] = s if sinal > 0 else -1


@njit(inline="always")
def _pode(i, s, ini, orc, cap, sube, usada, H, custo, dur, eq, reg, sub, exp, prazo, dep, alt, seca):
    """Cabe sem mexer em nada, inclusive dependência, alternativa e prazo."""
    if s < 0 or (prazo[i] >= 0 and s + dur[i] > prazo[i]) or (alt[i] >= 0 and usada[alt[i]] > 0):
        return False
    if dep[i] >= 0 and (ini[dep[i]] < 0 or ini[dep[i]] + dur[dep[i]] > s):
        return False
    return _cabe(i, s, H, custo, dur, eq, reg, sub, exp, orc, cap, seca, sube)


@njit(cache=True)
def _tira(i, ini, orc, cap, sube, usada, custo, dur, eq, reg, sub, dep, alt, fora, nf):
    """Tira a obra e, junto, as que dependem dela."""
    pilha = np.empty(len(ini), np.int64)
    pilha[0], np_ = i, 1
    while np_:
        np_ -= 1
        a = pilha[np_]
        if ini[a] < 0:
            continue
        _poe(a, ini[a], -1, ini, orc, cap, sube, usada, custo, dur, eq, reg, sub, alt)
        fora[nf] = a
        nf += 1
        for b in range(len(ini)):
            if dep[b] == a and ini[b] >= 0:
                pilha[np_] = b
                np_ += 1
    return nf


@njit(cache=True)
def _valor(ini, T, valor, dur, prazo):
    v = 0.0
    for i in range(len(ini)):
        if ini[i] >= 0:
            v += valor[i] * (T - ini[i] - dur[i])
        elif prazo[i] >= 0:
            v -= MULTA
    return v


@njit(cache=True)
def _monta(ini0, orc0, cap0, nsub, nalt, H, custo, dur, eq, reg, sub, alt):
    ini = np.full(len(ini0), -1)
    orc, cap = orc0.copy(), cap0.copy()
    sube, usada = np.zeros((max(nsub, 1), H), np.int64), np.zeros(max(nalt, 1), np.int64)
    for i in range(len(ini0)):
        if ini0[i] >= 0:
            _poe(i, ini0[i], 1, ini, orc, cap, sube, usada, custo, dur, eq, reg, sub, alt)
    return ini, orc, cap, sube, usada


@njit(cache=True)
def _busca(ini0, passos, t0, t1, H, T, custo, valor, dur, eq, reg, sub, exp, prazo, dep, alt, fixo, orc0, cap0, seca, nsub, nalt, urg):
    """Recozimento: força uma obra num mês, tira quem atrapalha, tenta recolocar os tirados e aceita ou desfaz."""
    n = len(custo)
    ini, orc, cap, sube, usada = _monta(ini0, orc0, cap0, nsub, nalt, H, custo, dur, eq, reg, sub, alt)
    v = _valor(ini, T, valor, dur, prazo)
    melhor, mv = ini.copy(), v
    fora, razao = np.empty(4 * n, np.int64), np.argsort(-valor / custo)
    for p in range(passos):
        i = np.random.randint(0, n)
        if fixo[i] >= 0:
            continue
        lim = (prazo[i] if prazo[i] >= 0 else H) - dur[i]
        if lim < 0:
            continue
        s = np.random.randint(0, lim + 1)
        if s == ini[i]:
            continue
        if ini[i] > 0 and s > ini[i] and np.random.random() < 0.5:
            s = np.random.randint(0, ini[i])
        if exp[i]:
            ok = True
            for t in range(s, s + dur[i]):
                ok = ok and seca[reg[i], t] == 1
            if not ok:
                continue
        if dep[i] >= 0 and (ini[dep[i]] < 0 or ini[dep[i]] + dur[dep[i]] > s):
            continue
        a_ini, a_orc, a_cap, a_sub, a_us = ini.copy(), orc.copy(), cap.copy(), sube.copy(), usada.copy()
        nf = 0
        if ini[i] >= 0:
            _poe(i, ini[i], -1, ini, orc, cap, sube, usada, custo, dur, eq, reg, sub, alt)
            for b in range(n):
                if dep[b] == i and ini[b] >= 0 and ini[b] < s + dur[i]:
                    nf = _tira(b, ini, orc, cap, sube, usada, custo, dur, eq, reg, sub, dep, alt, fora, nf)
        ok = True
        if alt[i] >= 0 and usada[alt[i]] > 0:
            for b in range(n):
                if alt[b] == alt[i] and ini[b] >= 0:
                    nf = _tira(b, ini, orc, cap, sube, usada, custo, dur, eq, reg, sub, dep, alt, fora, nf)
        while not _cabe(i, s, H, custo, dur, eq, reg, sub, exp, orc, cap, seca, sube):
            # quem atrapalha: ocupa o mesmo mês no recurso estourado; sai um ao acaso, de preferência o que rende menos
            esc, pior = -1, 1e18
            for b in range(n):
                if ini[b] < 0 or fixo[b] >= 0 or b == i or b == dep[i] or ini[b] >= s + dur[i] or ini[b] + dur[b] <= s:
                    continue
                toca = False
                for t in range(max(s, ini[b]), min(s + dur[i], ini[b] + dur[b])):
                    if orc[t] < custo[i] / dur[i] - 1e-9 or (reg[b] == reg[i] and cap[reg[i], t] < eq[i]) or (sub[i] >= 0 and sub[b] == sub[i]):
                        toca = True
                        break
                if toca:
                    q = (valor[b] * (T - ini[b] - dur[b]) + (MULTA if prazo[b] >= 0 else 0)) / custo[b] * np.random.random()
                    if q < pior:
                        esc, pior = b, q
            if esc < 0:
                ok = False
                break
            nf = _tira(esc, ini, orc, cap, sube, usada, custo, dur, eq, reg, sub, dep, alt, fora, nf)
        if ok and (dep[i] < 0 or (ini[dep[i]] >= 0 and ini[dep[i]] + dur[dep[i]] <= s)):
            _poe(i, s, 1, ini, orc, cap, sube, usada, custo, dur, eq, reg, sub, alt)
            for b in razao:  # o espaço que sobrou vai para quem está de fora, do melhor benefício por real ao pior
                if ini[b] >= 0 or np.random.random() < 0.3:
                    continue
                for s2 in range(H - dur[b] + 1):
                    if _pode(b, s2, ini, orc, cap, sube, usada, H, custo, dur, eq, reg, sub, exp, prazo, dep, alt, seca):
                        _poe(b, s2, 1, ini, orc, cap, sube, usada, custo, dur, eq, reg, sub, alt)
                        break
            w = _valor(ini, T, valor, dur, prazo)
            tt = t0 * (t1 / t0) ** (p / passos)
            if w >= v or np.random.random() < np.exp((w - v) / tt):
                v = w
                if v > mv:
                    melhor, mv = ini.copy(), v
                continue
        ini, orc, cap, sube, usada = a_ini, a_orc, a_cap, a_sub, a_us
    return melhor, mv


@njit(cache=True)
def _cruza(a, b, H, T, custo, valor, dur, eq, reg, sub, exp, prazo, dep, alt, fixo, orc0, cap0, seca, nsub, nalt, urg):
    """Filho: cada obra tenta o mês de um dos pais; depois as que sobraram entram por benefício sobre custo."""
    n = len(custo)
    z = np.full(n, -1)
    for i in range(n):
        if fixo[i] >= 0:
            z[i] = fixo[i]
    ini, orc, cap, sube, usada = _monta(z, orc0, cap0, nsub, nalt, H, custo, dur, eq, reg, sub, alt)
    ordem = np.random.permutation(n)
    for leva in (1, 0):
        for volta in range(3):
            for i in ordem:
                if ini[i] >= 0 or urg[i] != leva:
                    continue
                s1, s2 = (a[i], b[i]) if np.random.random() < 0.6 else (b[i], a[i])
                for s in (s1, s2):
                    if s >= 0 and _pode(i, s, ini, orc, cap, sube, usada, H, custo, dur, eq, reg, sub, exp, prazo, dep, alt, seca):
                        _poe(i, s, 1, ini, orc, cap, sube, usada, custo, dur, eq, reg, sub, alt)
                        break
    ruido = np.exp(np.random.randn(n) * 0.2)
    for i in np.argsort(-(valor / custo * ruido + urg * 1e3)):
        if ini[i] < 0:
            for s in range(H - dur[i] + 1):
                if _pode(i, s, ini, orc, cap, sube, usada, H, custo, dur, eq, reg, sub, exp, prazo, dep, alt, seca):
                    _poe(i, s, 1, ini, orc, cap, sube, usada, custo, dur, eq, reg, sub, alt)
                    break
    return ini, _valor(ini, T, valor, dur, prazo)


@njit(cache=True)
def _semear(s):
    np.random.seed(s)


def _da_fracao(fr, d, r):
    """Sorteia um mês por obra com a chance que a solução relaxada deu a cada um."""
    ac = np.cumsum(fr, 1)
    u = r.random(len(fr))
    return np.where(u < ac[:, -1], (ac > u[:, None]).argmax(1), -1).astype(np.int64)


def genetico(d, semente=0, cfg=None, avisa=None, fracao=None):
    """População de planos. Filho: onde os pais concordam, fica; onde discordam, a melhor combinação (programação inteira pequena).
    Com cruzamento "sorteio", o filho herda por sorteio e passa pela busca local."""
    g = {**CFG["genetico"], **(cfg or {})}
    n, r, t0 = len(d["custo"]), np.random.default_rng(semente), time.time()
    arg = [d[k] for k in CAMPOS]
    _semear(int(semente) + 1)
    P, f = [], []
    base = ordem_simples(d)
    for k in range(g["populacao"]):  # parte da planilha, com a ordem cada vez mais embaralhada
        pos = np.empty(n)
        pos[base] = np.arange(n)
        if fracao is not None and k % 2:  # metade nasce sorteando o mês de cada obra pela solução relaxada
            x = _da_fracao(fracao, d, r)
            x, v = _cruza(x, x, *arg)
        else:
            x, _, _ = plano(d, base if k == 0 else np.argsort(pos + r.normal(0, n * 0.4 * k / g["populacao"], n)))
            v = _valor(x, d["T"], d["valor"], d["dur"], d["prazo"])
        esc = 0.004 * abs(v if v > 0 else 1e4)
        x, v = _busca(x, g["busca_inicial"], esc, esc / 100, *arg)
        P.append(x); f.append(v)
    razao = d["valor"] / d["custo"]
    hist, parado = [max(f)], 0
    for ger in range(g["geracoes"]):
        for _ in range(g["filhos"]):
            a, b = (min(r.integers(0, len(P), 2), key=lambda k: -f[k]) for _ in range(2))
            if g.get("cruzamento") == "exato":
                x = P[a] if f[a] >= f[b] else P[b]
                livre = P[a] != P[b]
                falta = g["livres"] - int(livre.sum())
                if falta > 0:  # mutação: solta mais obras, de preferência perto do corte entre entrar e ficar de fora
                    p = np.exp(-np.abs(np.log(razao / np.median(razao[x >= 0]))) * 0.7) * ~livre
                    livre[r.choice(n, min(falta, int((p > 0).sum())), replace=False, p=p / p.sum())] = True
                elif falta < -g["livres"]:
                    q = np.flatnonzero(livre)
                    livre[r.choice(q, len(q) - 2 * g["livres"], replace=False)] = False
                e = exato.resolver(d, g["segundos_filho"], livre=livre, base=x, folga=1e-3)
                if e["valor"] is None:
                    continue
                x = e["inicio"]
                v = _valor(x, d["T"], d["valor"], d["dur"], d["prazo"])
            else:
                x, v = _cruza(P[a], P[b], *arg)
                esc = g["calor"] * max(f)
                x, v = _busca(x, g["busca_passos"], esc, esc / 100, *arg)
            if any(np.array_equal(x, y) for y in P):
                continue
            pior = int(np.argmin(f))
            if v > f[pior]:
                P[pior], f[pior] = x, v
        parado = parado + 1 if max(f) <= hist[-1] + 1e-9 else 0
        hist.append(max(f))
        if avisa:
            avisa(ger, max(f))
        if parado >= g["parada"] or time.time() - t0 > g.get("segundos", 1e9):
            break
    k = int(np.argmax(f))
    ini = P[k]
    falta = int(((ini < 0) & (d["prazo"] >= 0)).sum())
    return dict(inicio=ini, valor=float(f[k] + MULTA * falta), falta=falta, historico=[float(h) for h in hist], segundos=time.time() - t0)
