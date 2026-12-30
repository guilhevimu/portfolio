"""A quem enviar qual oferta. python modelo.py desenvolvimento | teste | painel"""
import hashlib, json, sys, urllib.request
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

AQUI = Path(__file__).parent
FONTE = "https://raw.githubusercontent.com/W-Tran/uplift-modelling/0b9b1787a33a0f67bd66dda6910b08fa67c1564d/data/hillstrom/Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv"
SHA256 = "0e5893329d8b93cefecc571777672028290ab69865718020c78c7284f291aece"
SEMENTE = 2026
MARCA = '<script id="dados" type="application/json">'
R = np.round(np.arange(0, 2.01, 0.05), 2)
BRACOS = ("No E-Mail", "Mens E-Mail", "Womens E-Mail")


def dados() -> pd.DataFrame:
    p = AQUI / "dados" / "hillstrom.csv"
    if not p.exists():
        p.parent.mkdir(exist_ok=True); urllib.request.urlretrieve(FONTE, p)
    # O espelho usa quebra de linha LF; o registro publicado é do original, em CRLF.
    if hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")).hexdigest() != SHA256:
        raise SystemExit("arquivo diferente do registrado")
    d = pd.read_csv(p); d["a"] = d.segment.map({b: i for i, b in enumerate(BRACOS)})
    return d


def variaveis(d: pd.DataFrame) -> np.ndarray:
    X = d[["recency", "mens", "womens", "newbie"]].astype(float).copy()
    X["lhist"] = np.log(d.history); X["ambos"] = X.mens * X.womens
    for c in ("Rural", "Surburban"): X[c] = (d.zip_code == c).astype(float)
    for c in ("Phone", "Web"): X[c] = (d.channel == c).astype(float)
    return X.to_numpy()


def dividir(d: pd.DataFrame) -> np.ndarray:
    """Verdadeiro para teste. Metade de cada grupo sorteado."""
    rng = np.random.default_rng(SEMENTE); t = np.zeros(len(d), bool)
    for a in range(3):
        i = np.where(d.a == a)[0]; t[rng.permutation(i)[: len(i) // 2]] = True
    return t


def efeitos(nome: str, X, a, y, Xn) -> np.ndarray:
    """Gasto incremental previsto de cada oferta para cada cliente novo: [n, 2]."""
    if nome == "linear":
        p = [make_pipeline(StandardScaler(), Ridge(alpha=1000)).fit(X[a == k], y[a == k]).predict(Xn) for k in range(3)]
    elif nome == "tabela":
        cel, celn = (X[:, 1] + 2 * X[:, 2] + 4 * X[:, 3]).astype(int), (Xn[:, 1] + 2 * Xn[:, 2] + 4 * Xn[:, 3]).astype(int); p = []
        for k in range(3):
            g = y[a == k].mean(); v = np.full(8, g)
            for c in np.unique(cel):
                m = (a == k) & (cel == c); v[c] = (y[m].sum() + g * 1000) / (m.sum() + 1000)
            p.append(v[celn])
    else:
        gasto = y[y > 0].mean(); p = []
        for k in range(3):
            m = LogisticRegression(C=0.05, max_iter=500) if nome == "logistica" else HistGradientBoostingClassifier(max_iter=60, learning_rate=0.05, max_leaf_nodes=6, min_samples_leaf=800, random_state=SEMENTE)
            p.append(make_pipeline(StandardScaler(), m).fit(X[a == k], y[a == k] > 0).predict_proba(Xn)[:, 1] * gasto)
    return np.column_stack([p[1] - p[0], p[2] - p[0]])


CANDIDATOS = ("linear", "logistica", "arvores", "tabela")


def politica(tau: np.ndarray, r: float) -> np.ndarray:
    b = tau.argmax(1); return np.where(tau[np.arange(len(tau)), b] > r, b + 1, 0)


def regra(d) -> np.ndarray:
    return np.where(d.mens == 1, 1, 2)


def pontos(pi, a, y, r) -> np.ndarray:
    """Contribuição de cada cliente ao ganho por cliente (em unidades de margem) frente a não enviar."""
    prob = np.bincount(a, minlength=3) / len(a)
    return (a == pi) * y / prob[pi] - (a == 0) * y / prob[0] - r * (pi > 0)


def intervalo(z, rng, n=2000):
    b = np.array([z[i].mean(0) for i in (rng.integers(0, len(z), len(z)) for _ in range(n))]); return np.quantile(b, [0.025, 0.975], axis=0)


def desenvolvimento() -> None:
    d = dados(); d = d[~dividir(d)].reset_index(drop=True); X, a, y = variaveis(d), d.a.to_numpy(), d.spend.to_numpy(); T = {}
    for nome in CANDIDATOS:
        tau = np.zeros((len(d), 2))
        for tr, te in StratifiedKFold(5, shuffle=True, random_state=SEMENTE).split(X, a): tau[te] = efeitos(nome, X[tr], a[tr], y[tr], X[te])
        T[nome] = [pontos(politica(tau, r), a, y, r).mean() for r in R]
    unico = [y[a == k].mean() - y[a == 0].mean() for k in (1, 2)]; faixa = R <= 1.5
    nota = {k: float(np.mean(np.array(v)[faixa])) for k, v in T.items()}; escolhido = max(nota, key=nota.get)
    regra_ = float(np.mean([pontos(regra(d), a, y, r).mean() for r in R[faixa]])); todos = float(np.mean([max(unico[0] - r, 0) for r in R[faixa]]))
    J = dict(clientes=len(d), nota=nota, referencia_oferta_unica=todos, referencia_regra=regra_, efeito_masculino=unico[0], efeito_feminino=unico[1], oferta_unica="Mens E-Mail" if unico[0] > unico[1] else "Womens E-Mail", escolhido=escolhido)
    (AQUI / "dados" / "desenvolvimento.json").write_text(json.dumps(J, ensure_ascii=False, indent=1) + "\n"); print(json.dumps(J, indent=1))


def painel() -> None:
    """Resumo que a página mostra. Só metade de teste, com a oferta já escolhida no desenvolvimento."""
    esc = json.loads((AQUI / "dados" / "desenvolvimento.json").read_text()); T = json.loads((AQUI / "dados" / "teste.json").read_text()); d = dados(); t = dividir(d); tr, te = d[~t], d[t]
    k = BRACOS.index(esc["oferta_unica"]); s, n = te[te.a == k], te[te.a == 0]; rng = np.random.default_rng(SEMENTE)
    cs, cn = (s.spend > 0).to_numpy(float), (n.spend > 0).to_numpy(float); dif = [rng.choice(cs, len(cs)).mean() - rng.choice(cn, len(cn)).mean() for _ in range(2000)]
    tau = efeitos(esc["escolhido"], variaveis(tr), tr.a.to_numpy(), tr.spend.to_numpy(), variaveis(te)); perfis = []
    for (m, w, nb), i in te.reset_index(drop=True).groupby(["mens", "womens", "newbie"]).indices.items():
        perfis.append(dict(masculina=int(m), feminina=int(w), novo=int(nb), parcela=len(i) / len(te), previsto=[float(v) for v in tau[i[0]]]))
    J = dict(clientes=len(te), compra_com=float(cs.mean()), compra_sem=float(cn.mean()), compra_dif=[float(cs.mean() - cn.mean()), *np.quantile(dif, [0.025, 0.975]).tolist()],
             gasto_com=float(s.spend.mean()), gasto_sem=float(n.spend.mean()), ticket=float(te.spend[te.spend > 0].mean()), efeito=T["efeito"], perfis=perfis, curva=T["curva"])
    (AQUI / "dados" / "painel.json").write_text(json.dumps(J, ensure_ascii=False, indent=1) + "\n"); p = AQUI / "index.html"; h = p.read_text()
    i = h.index(MARCA) + len(MARCA); p.write_text(h[:i] + json.dumps(J, ensure_ascii=False, separators=(",", ":")) + h[h.index("</script>", i):]); print(json.dumps({k: v for k, v in J.items() if k != "curva"}, ensure_ascii=False, indent=1))


def teste() -> None:
    esc = json.loads((AQUI / "dados" / "desenvolvimento.json").read_text()); d = dados(); t = dividir(d); tr, te = d[~t], d[t].reset_index(drop=True)
    tau = efeitos(esc["escolhido"], variaveis(tr), tr.a.to_numpy(), tr.spend.to_numpy(), variaveis(te)); a, y = te.a.to_numpy(), te.spend.to_numpy()
    k = BRACOS.index(esc["oferta_unica"]); ef = esc["efeito_masculino" if k == 1 else "efeito_feminino"]; rng = np.random.default_rng(SEMENTE); L = []
    for r in R:
        P = {"modelo": politica(tau, r), "unica": np.full(len(te), k if ef > r else 0), "regra": regra(te)}
        Z = np.column_stack([pontos(p, a, y, r) for p in P.values()]); Z = np.column_stack([Z, Z[:, 0] - Z[:, 1], Z[:, 0] - Z[:, 2]]); lo, hi = intervalo(Z, rng)
        o = dict(r=float(r))
        for j, n in enumerate((*P, "modelo_menos_unica", "modelo_menos_regra")): o[n] = [float(Z[:, j].mean()), float(lo[j]), float(hi[j])]
        o["contatados"] = {n: float((p > 0).mean()) for n, p in P.items()}; o["masculina"] = float((P["modelo"] == 1).mean()); L.append(o)
    Z = np.column_stack([(a == j) * y / (a == j).mean() - (a == 0) * y / (a == 0).mean() for j in (1, 2)]); lo, hi = intervalo(Z, rng)
    J = dict(clientes=len(te), modelo=esc["escolhido"], oferta_unica=esc["oferta_unica"], efeito={n: [float(Z[:, j].mean()), float(lo[j]), float(hi[j])] for j, n in enumerate(("masculino", "feminino"))}, curva=L)
    (AQUI / "dados" / "teste.json").write_text(json.dumps(J, ensure_ascii=False, indent=1) + "\n")
    print({k: v for k, v in J.items() if k != "curva"}); print(pd.DataFrame([dict(r=o["r"], **{n: "%.3f [%.2f; %.2f]" % tuple(o[n]) for n in ("modelo", "unica", "regra", "modelo_menos_unica", "modelo_menos_regra")}, **{"c_" + n: round(v, 2) for n, v in o["contatados"].items()}) for o in L[::4]]).to_string(index=False))


if __name__ == "__main__":
    {"desenvolvimento": desenvolvimento, "teste": teste, "painel": painel}[sys.argv[1]]()
