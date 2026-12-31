"""Programação inteira com as mesmas regras (HiGHS). Serve de juiz: devolve plano e teto."""
import time
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix


def resolver(d, segundos=60, relaxado=False, livre=None, base=None, folga=1e-4):
    """livre + base: só as obras marcadas em livre podem mudar; as outras ficam como estão em base."""
    H, T, n = d["H"], d["T"], len(d["custo"])
    var = []
    for i in range(n):
        fim = d["prazo"][i] if d["prazo"][i] >= 0 else H
        if livre is not None and not livre[i]:
            if base[i] >= 0:
                var.append((i, int(base[i])))
            continue
        for s in range(H):
            f = s + d["dur"][i]
            if f > fim or (d["fixo"][i] >= 0 and s != d["fixo"][i]):
                continue
            if d["exp"][i] and not d["seca"][d["reg"][i], s:f].all():
                continue
            var.append((i, s))
    por = [[] for _ in range(n)]
    for k, (i, s) in enumerate(var):
        por[i].append(k)
    L, C, V, lo, hi = [], [], [], [], []

    def linha(termos, a, b):
        for k, v in termos:
            L.append(len(lo)); C.append(k); V.append(v)
        lo.append(a); hi.append(b)

    rod = [[] for _ in range(H)]
    for k, (i, s) in enumerate(var):
        for t in range(s, s + d["dur"][i]):
            rod[t].append(k)
    for i in range(n):
        obrig = d["prazo"][i] >= 0 or d["fixo"][i] >= 0 or (livre is not None and not livre[i] and base[i] >= 0)
        if not por[i] and not obrig:
            continue
        linha([(k, 1) for k in por[i]], 1 if obrig else 0, 1)
        j = d["dep"][i]
        if j >= 0:  # i começa até s só se j terminou até s
            for s in range(H):
                a = [(k, 1) for k in por[i] if var[k][1] <= s]
                if a:
                    linha(a + [(k, -1) for k in por[j] if var[k][1] + d["dur"][j] <= s], -np.inf, 0)
    for t in range(H):
        if not rod[t]:
            continue
        linha([(k, d["custo"][var[k][0]] / d["dur"][var[k][0]]) for k in rod[t]], -np.inf, d["orc"][t])
        for g in range(len(d["cap"])):
            q = [(k, d["eq"][var[k][0]]) for k in rod[t] if d["reg"][var[k][0]] == g]
            if q:
                linha(q, -np.inf, d["cap"][g, t])
        for u in range(d["nsub"]):
            a = [(k, 1) for k in rod[t] if d["sub"][var[k][0]] == u]
            if len(a) > 1:
                linha(a, -np.inf, 1)
    for a in range(d["nalt"]):
        q = [(k, 1) for k, (i, _) in enumerate(var) if d["alt"][i] == a]
        if q:
            linha(q, -np.inf, 1)
    c = -np.array([d["valor"][i] * (T - s - d["dur"][i]) for i, s in var])
    A = coo_matrix((V, (L, C)), shape=(len(lo), len(var))).tocsr()
    t0 = time.time()
    r = milp(c, constraints=LinearConstraint(A, lo, hi), bounds=Bounds(0, 1), integrality=np.zeros(len(var)) if relaxado else np.ones(len(var)),
             options=dict(time_limit=segundos, mip_rel_gap=folga))
    seg = time.time() - t0
    if relaxado:
        if r.x is None:
            return dict(teto=None, fracao=None, segundos=seg)
        fr = np.zeros((n, H))
        for (i, s), x in zip(var, r.x):
            fr[i, s] = x
        return dict(teto=float(-r.fun), fracao=fr, segundos=seg)
    ini = np.full(n, -1)
    if r.x is not None:
        for k in np.where(r.x > 0.5)[0]:
            ini[var[k][0]] = var[k][1]
    teto = -r.mip_dual_bound if getattr(r, "mip_dual_bound", None) is not None else None
    return dict(inicio=ini, valor=float(-r.fun) if r.x is not None else None, teto=teto, provado=bool(r.status == 0), segundos=seg)
