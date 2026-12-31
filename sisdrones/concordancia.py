"""As versões espelhadas foram marcadas mais de uma vez. Quanto uma marcação humana repete a outra?"""
import collections, itertools, json
import numpy as np
import dados
from medidas import casar, reamostrar


def medir():
    sep = json.loads((dados.AQUI / "dados/separacao.json").read_text())
    por = collections.defaultdict(list)
    for i in dados.ler():
        if i["parte"] != "test":
            c = dados.espelhar_caixas(i["caixas"], i["versao"])
            por[i["base"]].append((c[i["classes"] > 0], i["classes"][i["classes"] > 0]))
    linhas = []
    for b, v in sorted(por.items()):
        for x, y in itertools.permutations(v, 2):
            a3, a5 = casar(x[0], y[0], 0.3), casar(x[0], y[0], 0.5)
            t = sum(int(x[1][k] == y[1][j]) for k, j in enumerate(a3) if j >= 0)
            linhas.append((sep["grupo"][b], (a3 >= 0).sum(), (a5 >= 0).sum(), len(y[0]), t))
    n = np.array([l[1:] for l in linhas], float)
    g = [l[0] for l in linhas]
    r = lambda c: dict(valor=float(n[:, c].sum() / n[:, 2].sum()),
                       ic=reamostrar(g, lambda w: (w * n[:, c]).sum() / max((w * n[:, 2]).sum(), 1)))
    return dict(comparacoes=len(n), iou30=r(0), iou50=r(1), mesmo_tipo=float(n[:, 3].sum() / n[:, 0].sum()))


if __name__ == "__main__":
    s = medir()
    (dados.AQUI / "dados/concordancia.json").write_text(json.dumps(s, indent=1) + "\n")
    print(s)
