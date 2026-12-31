"""Contas de acerto: casamento de caixas, AP50 e reamostragem por grupo."""
import numpy as np


def iou(a, b):
    a, b = np.asarray(a, float).reshape(-1, 4), np.asarray(b, float).reshape(-1, 4)
    x1, y1 = np.maximum(a[:, None, 0], b[None, :, 0]), np.maximum(a[:, None, 1], b[None, :, 1])
    x2, y2 = np.minimum(a[:, None, 2], b[None, :, 2]), np.minimum(a[:, None, 3], b[None, :, 3])
    i = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    ar = lambda c: (c[:, 2] - c[:, 0]) * (c[:, 3] - c[:, 1])
    return i / np.maximum(ar(a)[:, None] + ar(b)[None] - i, 1e-9)


def casar(pred, alvo, corte):
    """Previsões em ordem de confiança. Devolve o índice do alvo casado com cada previsão (-1 se nenhum)."""
    r = np.full(len(pred), -1)
    if len(pred) == 0 or len(alvo) == 0:
        return r
    m = iou(pred, alvo)
    for k in range(len(pred)):
        j = int(m[k].argmax())
        if m[k, j] >= corte:
            r[k] = j
            m[:, j] = -1
    return r


def ap50(fotos, corte=0.5):
    """fotos: lista de (pred, nota, alvo), já de uma classe. Área sob a curva precisão x cobertura."""
    s, ok, n = [], [], 0
    for p, c, a in fotos:
        o = np.argsort(-np.asarray(c), kind="stable")
        s.append(np.asarray(c, float)[o])
        ok.append(casar(np.asarray(p, float).reshape(-1, 4)[o], a, corte) >= 0)
        n += len(a)
    if n == 0:
        return float("nan")
    s, ok = np.concatenate(s), np.concatenate(ok)
    ok = ok[np.argsort(-s, kind="stable")]
    if len(ok) == 0:
        return 0.0
    tp = np.cumsum(ok)
    rec, pre = tp / n, tp / np.arange(1, len(ok) + 1)
    pre = np.maximum.accumulate(pre[::-1])[::-1]
    return float(np.sum(np.diff(np.concatenate([[0], rec])) * pre))


def reamostrar(grupos, f, vezes=2000, semente=7):
    """grupos: rótulo de grupo de cada foto. f recebe pesos (contagem por foto) e devolve um número."""
    g, inv = np.unique(np.asarray(grupos), return_inverse=True)
    r = np.random.default_rng(semente)
    v = [f(np.bincount(r.integers(0, len(g), len(g)), minlength=len(g))[inv]) for _ in range(vezes)]
    return [float(x) for x in np.nanpercentile(v, [2.5, 97.5])]
