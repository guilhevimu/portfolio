"""Quantas vezes cada regra erra. Os casos são sorteados (com reposição) das tarefas reais; a verdade é a diferença em todas as tarefas."""
import numpy as np
import portao

FAIXAS = {"piora": (-0.10, -0.05), "igual ou melhor": (0.0, 0.05), "piora pequena": (-0.05, 0.0)}


def pares(X, faixa, quantos, r):
    """Pares ordenados (atual, candidata) de sistemas diferentes com diferença real na faixa."""
    m = X.mean(1)
    d = m[None, :] - m[:, None]
    a, b = FAIXAS[faixa]
    dentro = {"piora": (d >= a) & (d <= b), "igual ou melhor": (d >= a) & (d <= b), "piora pequena": (d > a) & (d < b)}[faixa]
    np.fill_diagonal(dentro, False)
    I, J = np.where(dentro)
    k = r.choice(len(I), min(quantos, len(I)), replace=False)
    return list(zip(I[k], J[k])), len(I)


def sequencial(D, margem, passo, maximo, forma=0.25, alfa=0.05):
    """D: rodadas x casos. Devolve decisão (1 libera, -1 barra, 0 falta) e casos usados, igual a portao.decidir."""
    K = maximo // passo
    z = np.array(portao.limites(K, forma, alfa))
    n = passo * np.arange(1, K + 1)
    B = D[:, : K * passo].reshape(len(D), K, passo)
    s, s2 = np.cumsum(B.sum(2), 1), np.cumsum((B.astype(float) ** 2).sum(2), 1)
    m = s / (n + 2)
    ep = np.sqrt(np.maximum((s2 + 1) / (n + 2) - m * m, 1e-12) / (n + 2))
    lib, bar = m - z * ep > -margem, m + z * ep < 0
    al = lib | bar
    k = np.where(al.any(1), al.argmax(1), K - 1)
    i = np.arange(len(D))
    return np.where(al.any(1), np.where(lib[i, k], 1, -1), 0), n[k]


def regras_fixas(D, margem, n):
    """As regras do dia a dia com n casos: liberar se a nota não caiu, e liberar se não há falha nova. E o portão com uma olhada só."""
    d = D[:, :n]
    s = d.sum(1)
    lib, _ = sequencial(d, margem, n, n)
    return dict(nota=s >= 0, falha_nova=(d >= 0).all(1), uma_olhada=lib == 1)


def sorteios(x, y, rodadas, casos, r):
    i = r.integers(0, len(x), (rodadas, casos))
    return (y - x)[i]
