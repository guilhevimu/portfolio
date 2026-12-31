"""Teste do protocolo. Grava dados/resultado.json."""
import json
import numpy as np
import dados, portao, simular as S

PARES, RODADAS, MARGEM, PASSO, MAX = 1500, 100, 0.05, 50, 1000
TAMANHOS = [10, 20, 50, 100, 200, 300, 500, 1000]


def intervalo(v, pares, n_sis, vezes=500):
    """v: média por par. Reamostra sistemas; o peso do par é o produto dos pesos dos dois."""
    r = np.random.default_rng(11)
    I, J = np.array([p[0] for p in pares]), np.array([p[1] for p in pares])
    s = []
    for _ in range(vezes):
        w = np.bincount(r.integers(0, n_sis, n_sis), minlength=n_sis)
        p = w[I] * w[J]
        if p.sum():
            s.append((v * p).sum() / p.sum())
    return dict(valor=float(v.mean()), ic=[float(x) for x in np.percentile(s, [2.5, 97.5])])


def swe(parte="verified"):
    nomes, X = dados.swe(parte)
    r = np.random.default_rng(2026)
    fim = dict(sistemas=len(nomes), tarefas=X.shape[1], faixas={}, curva=[])
    curva = {n: {} for n in TAMANHOS}
    for f in ("piora", "igual ou melhor", "piora pequena"):
        P, total = S.pares(X, f, PARES, r)
        seq, casos, fixo = [], [], {n: {k: [] for k in ("nota", "falha_nova", "uma_olhada")} for n in TAMANHOS}
        for a, b in P:
            D = S.sorteios(X[a], X[b], RODADAS, MAX, r)
            d, n = S.sequencial(D, MARGEM, PASSO, MAX)
            seq.append([(d == 1).mean(), (d == -1).mean(), (d == 0).mean()])
            casos.append(n.mean())
            for t in TAMANHOS:
                for k, v in S.regras_fixas(D, MARGEM, t).items():
                    fixo[t][k].append(v.mean())
        seq = np.array(seq)
        g = lambda v: intervalo(np.array(v), P, len(nomes))
        fim["faixas"][f] = dict(pares=len(P), pares_existentes=int(total), libera=g(seq[:, 0]), barra=g(seq[:, 1]), falta=g(seq[:, 2]), casos=g(casos))
        for t in TAMANHOS:
            curva[t][f] = {k: g(v) for k, v in fixo[t].items()}
    fim["curva"] = [dict(n=t, **curva[t]) for t in TAMANHOS]
    m = X.mean(1)
    d = m[None, :] - m[:, None]
    I, J = np.where((d >= -0.055) & (d <= -0.045))
    k = r.choice(len(I), min(PARES, len(I)), replace=False)
    fim["borda"] = float(np.mean([(S.sequencial(S.sorteios(X[a], X[b], RODADAS, MAX, r), MARGEM, PASSO, MAX)[0] == 1).mean() for a, b in zip(I[k], J[k])]))
    c = sorted(dados.custo().values())
    fim["custo_por_tarefa"] = dict(sistemas=len(c), mediana=float(np.median(c)), menor=c[0], maior=c[-1])
    return fim


def tau():
    """A mesma versão contra ela mesma: repetição i faz papel de atual, j de candidata."""
    r = np.random.default_rng(5)
    s = {}
    for nome, M in dados.tau().items():
        n, k = M.shape
        J = [(i, j) for i in range(k) for j in range(k) if i != j]
        instavel = float(((M.mean(1) > 0) & (M.mean(1) < 1)).mean())
        l = dict(tarefas=n, repeticoes=k, acerto=float(M.mean()), tarefas_instaveis=instavel, por_n=[])
        for t in (10, 50, n):
            nota, nova = [], []
            for i, j in J:
                D = M[:, j] - M[:, i]
                for _ in range(1 if t == n else 200):
                    d = D if t == n else D[r.permutation(n)[: min(t, n)]]
                    nota.append(d.sum() < 0)
                    nova.append((d < 0).any())
            l["por_n"].append(dict(n=t, nota_barra=float(np.mean(nota)), falha_nova_barra=float(np.mean(nova))))
        D = np.concatenate([S.sorteios(M[:, i], M[:, j], max(1, 4000 // len(J)), MAX, r) for i, j in J])
        d, c = S.sequencial(D, MARGEM, PASSO, MAX)
        l["portao"] = dict(barra=float((d == -1).mean()), libera=float((d == 1).mean()), nota_da_simulacao="casos sorteados com reposição das mesmas tarefas")
        # acrescentado depois do teste: sem ressortear, só com as tarefas que existem
        m = max(50, (n // 50) * 50)
        d = np.concatenate([S.sequencial(np.array([(M[:, j] - M[:, i])[r.permutation(n)] for _ in range(50)]), MARGEM, 50, m)[0] for i, j in J])
        l["portao_sem_ressortear"] = dict(casos=m, barra=float((d == -1).mean()), libera=float((d == 1).mean()), falta=float((d == 0).mean()))
        s[nome] = l
    return s


if __name__ == "__main__":
    dados.baixar()
    a = dict(config=dict(margem=MARGEM, passo=PASSO, maximo=MAX, limites=portao.limites(MAX // PASSO)), swe=swe(), tau=tau())
    p = dados.AQUI / "dados/resultado.json"
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(a, indent=1, ensure_ascii=False) + "\n")
    f = a["swe"]["faixas"]
    print({k: {q: (round(v[q]["valor"], 4), [round(x, 4) for x in v[q]["ic"]]) for q in ("libera", "barra", "falta", "casos")} for k, v in f.items()})
    for c in a["swe"]["curva"]:
        print(c["n"], {q: (round(c["piora"][q]["valor"], 3), round(c["igual ou melhor"][q]["valor"], 3)) for q in ("nota", "falha_nova", "uma_olhada")})
    print("borda", a["swe"]["borda"], a["swe"]["custo_por_tarefa"], json.dumps(a["tau"], indent=0))
