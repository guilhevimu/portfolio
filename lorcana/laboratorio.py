"""Laboratório Lorcana: quais decks e cartas ganham, com que certeza.

python laboratorio.py CAMINHO_lorcana-tools CAMINHO_disney-lorcana-datahub
"""
import collections, glob, json, math, sys
from pathlib import Path
import numpy as np

AQUI = Path(__file__).parent
MARCA = '<script id="dados" type="application/json">'
SEMANAS, MINIMO = 7, 40  # semanas usadas; cartas em comum para ser o mesmo deck
NOMES = {  # nome em português, a partir do nome do simulador e das cores
    ("amber", "sapphire", "Detectives"): "Detetives", ("amber", "emerald", "Circle of Life"): "Ciclo da Vida", ("amethyst", "steel", "Midrange"): "Demona e Shere Khan",
    ("amber", "emerald", "Princess Aggro"): "Princesas agressivas", ("emerald", "steel", "Midrange"): "Evasivos", ("amber", "amethyst", "Midrange"): "Demona e Lionheart",
    ("amethyst", "emerald", "Retro Device"): "Retrô", ("emerald", "ruby", "Action Retro"): "Ações com Olaf", ("amber", "emerald", "Aggro Songs"): "Canções agressivas",
    ("amber", "steel", "Rockstar Aggro"): "Lilo & Stitch agressivo", ("amethyst", "ruby", "Midrange"): "Demona e Mulan", ("sapphire", "steel", "Big Ramp"): "Rampa de Cinderela",
    ("emerald", "sapphire", "Mouse House"): "Mickey e Minnie", ("amber", "sapphire", "Control"): "Controle", ("amber", "amethyst", "Remember Merida"): "Merida",
}
# Parcela de cada deck em mesa física. Fonte: InkDecks, páginas lidas em 30/12/2026. Só os decks que o laboratório cobre.
MUNDO = {"amber-emerald|Circle of Life": 13.7, "emerald-steel|Midrange": 13.5, "amber-sapphire|Detectives": 13.1, "amber-amethyst|Midrange": 5.5, "amethyst-steel|Midrange": 7.3, "emerald-ruby|Action Retro": 5.4, "amethyst-emerald|Retro Device": 5.2, "amber-emerald|Princess Aggro": 6.5, "amethyst-ruby|Midrange": 4.3, "amber-amethyst|Remember Merida": 2.1, "amber-emerald|Aggro Songs": 2.0, "amber-steel|Rockstar Aggro": 4.4, "emerald-sapphire|Mouse House": 2.5, "sapphire-steel|Big Ramp": 1.5}
BRASIL = {"amber-emerald|Circle of Life": 23, "emerald-steel|Midrange": 17, "amber-sapphire|Detectives": 12, "amber-steel|Rockstar Aggro": 11, "emerald-ruby|Action Retro": 10, "amber-emerald|Princess Aggro": 6, "amber-amethyst|Midrange": 6, "amethyst-steel|Midrange": 5, "amethyst-emerald|Retro Device": 4, "emerald-sapphire|Mouse House": 2, "sapphire-steel|Big Ramp": 2, "amber-emerald|Aggro Songs": 2, "amethyst-ruby|Midrange": 2, "amber-amethyst|Remember Merida": 1}

# Vitória em partidas de torneio, em %. Mesma fonte. Onde o InkDecks separa variantes, a média é ponderada pelo número de listas.
TORNEIO = {"amber-emerald|Circle of Life": 56, "emerald-steel|Midrange": 54, "amber-sapphire|Detectives": 55, "amber-amethyst|Midrange": 56, "amethyst-steel|Midrange": 52.5, "emerald-ruby|Action Retro": 55, "amethyst-emerald|Retro Device": 57, "amber-emerald|Princess Aggro": 50, "amethyst-ruby|Midrange": 49, "amber-amethyst|Remember Merida": 53, "amber-emerald|Aggro Songs": 54, "amber-steel|Rockstar Aggro": 46, "emerald-sapphire|Mouse House": 41, "sapphire-steel|Big Ramp": 45}
LISTAS = {"amber-emerald|Circle of Life": 778, "emerald-steel|Midrange": 764, "amber-sapphire|Detectives": 740, "amber-amethyst|Midrange": 313, "amethyst-steel|Midrange": 413, "emerald-ruby|Action Retro": 304, "amethyst-emerald|Retro Device": 293, "amber-emerald|Princess Aggro": 366, "amethyst-ruby|Midrange": 243, "amber-amethyst|Remember Merida": 117, "amber-emerald|Aggro Songs": 116, "amber-steel|Rockstar Aggro": 247, "emerald-sapphire|Mouse House": 143, "sapphire-steel|Big Ramp": 87}


def comum(a, b): return sum(min(n, b.get(c, 0)) for c, n in a.items())


def semanas(raiz, fila):
    return [json.loads(Path(f).read_text()) for f in sorted(glob.glob(f"{raiz}/data/core-{fila}@set-14-core+legendary/weeks/*.json"))][-SEMANAS:]


def agrupar(W):
    """O simulador troca o identificador dos decks toda semana; aqui eles são reconhecidos pelas cartas."""
    G = []
    for w in reversed(W):
        for a in sorted(w["archetypes"], key=lambda a: -a["games"]):
            L = {c.replace("Markey", "Market"): n for c, n in a["cards"] or []}; k = tuple(a["colors"]); c = [(comum(L, g["L"]), i) for i, g in enumerate(G) if g["k"] == k]; m = max(c, default=(0, None))
            if m[0] < MINIMO: G.append(dict(k=k, L=L, nomes=collections.Counter(), id={}, semanas={})); m = (60, len(G) - 1)
            g = G[m[1]]; g["nomes"][a["name"]] += a["games"]; g["id"][w["week"]["startDate"], a["id"]] = 1
            s = g["semanas"].setdefault(w["week"]["startDate"], [0, 0, collections.Counter()]); s[0] += a["games"]; s[1] += a["wins"]
            for c_, n in L.items(): s[2][c_] += n * a["games"]
    for g in G: g["nome"] = g["nomes"].most_common(1)[0][0]; g["chave"] = "-".join(g["k"]) + "|" + str(g["nome"])
    return G


def confrontos(W, G, chaves, datas=None):
    """N[i,j] partidas e V[i,j] vitórias de i contra j."""
    de = {k: chaves.index(g["chave"]) for g in G if g["chave"] in chaves for k in g["id"]}; N = np.zeros((len(chaves),) * 2); V = N.copy()
    for w in W:
        d = w["week"]["startDate"]
        if datas and d not in datas: continue
        for m in w["archetypeMatchups"]:
            i, j = de.get((d, m["archetypeA"])), de.get((d, m["archetypeB"]))
            if i is None or j is None or i == j: continue
            N[i, j] += m["games"]; N[j, i] += m["games"]; V[i, j] += m["winsA"]; V[j, i] += m["games"] - m["winsA"]
    return N, V


def forcas(N, V, pen=5.0):
    """Bradley-Terry: uma força por deck; a chance de i vencer j é a logística da diferença."""
    n = len(N); f = np.zeros(n)
    for _ in range(200):
        P = 1 / (1 + np.exp(-(f[:, None] - f[None]))); g = (V - N * P).sum(1) - pen * f; H = np.diag((N * P * (1 - P)).sum(1) + pen) - N * P * (1 - P); passo = np.linalg.solve(H, g); f += passo
        if np.abs(passo).max() < 1e-10: break
    return f - f.mean()


def encolher(N, V, base, k): return (V + k * base) / (N + k)


def melhor_de_3(p): return p * p * (3 - 2 * p)


def validar(W, G, chaves):
    """Prevê os confrontos das duas últimas semanas só com as anteriores."""
    D = [w["week"]["startDate"] for w in W]; (N, V), (Nt, Vt) = confrontos(W, G, chaves, D[:-2]), confrontos(W, G, chaves, D[-2:]); f = forcas(N, V); B = 1 / (1 + np.exp(-(f[:, None] - f[None])))
    i, j = np.triu_indices(len(chaves), 1); m = Nt[i, j] > 0; i, j = i[m], j[m]; nt, vt = Nt[i, j], Vt[i, j]
    perda = lambda P: float(-(vt * np.log(P[i, j]) + (nt - vt) * np.log(1 - P[i, j])).sum() / nt.sum())
    bruto = np.where(N > 0, np.clip(np.divide(V, N, out=np.full_like(V, 0.5), where=N > 0), 0.02, 0.98), 0.5); R = dict(meio_a_meio=perda(np.full_like(B, 0.5)), so_forca=perda(B), bruto=perda(bruto)); K = {k: perda(encolher(N, V, B, k)) for k in (25, 50, 100, 200, 400, 800, 1600)}
    E = encolher(N, V, B, 200); r = vt / nt; g = nt >= 100; R["encolhido_200"] = K[200]; R["sensibilidade_k"] = K; R["partidas"] = int(nt.sum()); R["pares"] = int(g.sum())
    R["erro_medio_pontos"] = float(100 * np.average(np.abs(E[i, j] - r)[g], weights=nt[g])); R["erro_do_sorteio_pontos"] = float(100 * np.average(np.sqrt(2 / np.pi) * np.sqrt(r * (1 - r) / nt)[g], weights=nt[g])); R["erro_se_50_50_pontos"] = float(100 * np.average(np.abs(0.5 - r)[g], weights=nt[g]))
    R["lado_certo"] = float(((E[i, j] > 0.5) == (r > 0.5))[g & (np.abs(r - 0.5) > 0.03)].mean()); return R


def cartas(hub):
    R = {}
    for f in glob.glob(sorted(glob.glob(f"{hub}/data/raw/lorcast/*"))[-1] + "/**/*.json", recursive=True):
        j = json.loads(Path(f).read_text()); L = j if isinstance(j, list) else j.get("results", j.get("cards", []))
        for c in L if L and isinstance(L[0], dict) and "cost" in L[0] else []:
            n = c["name"] + (" - " + c["version"] if c.get("version") else ""); p = [float(x) for x in (c["prices"].get("usd"), c["prices"].get("usd_foil")) if x]; r = R.setdefault(n.replace("’", "'").lower(), dict(nome=n, custo=c["cost"], tinteiro=c["inkwell"], cores=c["inks"] or [c["ink"]], tipo=c["type"], preco=None))
            if p: r["preco"] = min([r["preco"] or 1e9, *p])
    return R


def lista(L, C):
    """Lista de 60 cartas a partir da média de cópias, com no máximo 4 de cada."""
    q = {c: min(4, int(n)) for c, n in L.items()}
    for c in sorted(L, key=lambda c: -(L[c] - int(L[c])) - 0.001 * L[c]):
        if sum(q.values()) >= 60: break
        if q[c] < 4: q[c] += 1
    while sum(q.values()) < 60: c = max((c for c in q if q[c] < 4), key=lambda c: L[c]); q[c] += 1
    return {c: n for c, n in q.items() if n}


def main(raiz, hub):
    W1, W3 = semanas(raiz, "bo1"), semanas(raiz, "bo3"); G1 = agrupar(W1); G3 = agrupar(W3); tot = {g["chave"]: sum(s[0] for s in g["semanas"].values()) for g in G1}
    vistos = [g for g in sorted(G1, key=lambda g: -tot[g["chave"]]) if (*g["k"], g["nome"]) in NOMES]; chaves = [g["chave"] for g in vistos]
    N, V = confrontos(W1, G1, chaves); f = forcas(N, V); B = 1 / (1 + np.exp(-(f[:, None] - f[None]))); P = encolher(N, V, B, 200); np.fill_diagonal(P, 0.5); val = validar(W1, G1, chaves)
    N3, V3 = confrontos(W3, G3, chaves); i, j = np.triu_indices(len(chaves), 1); m = N3[i, j] >= 100; pv = melhor_de_3(P[i, j][m]); rv = (V3[i, j] / np.maximum(N3[i, j], 1))[m]
    val["bo3"] = dict(pares=int(m.sum()), partidas=int(N3[i, j][m].sum()), correlacao=float(np.corrcoef(pv, rv)[0, 1]), erro_medio_pontos=float(100 * np.average(np.abs(pv - rv), weights=N3[i, j][m])))
    ult = [w["week"]["startDate"] for w in W1][-2:]; ladder = np.array([sum(g["semanas"].get(d, [0])[0] for d in ult) for g in vistos], float); campo = {"simulador": ladder, "mundo": np.array([MUNDO.get(c, 0) for c in chaves], float), "brasil": np.array([BRASIL.get(c, 0) for c in chaves], float)}; campo = {k: v / v.sum() for k, v in campo.items()}
    rng = np.random.default_rng(2026); a = V + 200 * B; b = (N - V) + 200 * (1 - B); S = []
    for _ in range(2000):
        X = np.full_like(P, 0.5); x = rng.beta(a[i, j], b[i, j]); X[i, j] = x; X[j, i] = 1 - x; S.append(X)
    S = np.array(S); C = cartas(hub); Dk = []
    for q, g in enumerate(vistos):
        rec = [g["semanas"][d] for d in ult if d in g["semanas"]]; ng = sum(s[0] for s in rec); L = collections.Counter()
        for s in rec: L.update(s[2])
        L = {c: n / ng for c, n in L.items()}; Q = lista(L, C); X = [dict(n=k, q=v, **{z: C[c.lower()][z] for z in ("custo", "tinteiro", "preco")}, tipo=C[c.lower()]["tipo"][-1] if "Song" in C[c.lower()]["tipo"] else C[c.lower()]["tipo"][0]) for c, v in Q.items() for k in [C[c.lower()]["nome"]]]
        ev = {k: [float(P[q] @ v), *np.quantile(S[:, q] @ v, [0.025, 0.975]).tolist()] for k, v in campo.items()}
        sm = [[d, round(100 * g["semanas"][d][0] / next(w["totalGames"] for w in W1 if w["week"]["startDate"] == d) / 2, 2), round(100 * g["semanas"][d][1] / g["semanas"][d][0], 2)] for d in sorted(g["semanas"])]
        Dk.append(dict(chave=chaves[q], cores=g["k"], nome=NOMES[(*g["k"], g["nome"])], original=g["nome"], partidas=tot[chaves[q]], torneio=TORNEIO.get(chaves[q]), listas=LISTAS.get(chaves[q]), cartas=sorted(X, key=lambda c: (c["custo"], c["n"])), custo_medio=sum(c["custo"] * c["q"] for c in X) / 60, preco=sum((c["preco"] or 0) * c["q"] for c in X), ev=ev, semanas=sm, media={C[c.lower()]["nome"]: round(n, 2) for c, n in L.items()}))
    # Carta: parcela dos decks do simulador que a usam (2 ou mais cópias em média) e vitória esperada desses decks
    K = {}
    for q, d in enumerate(Dk):
        for c, n in d["media"].items():
            r = K.setdefault(c, dict(n=c, decks=[], peso=0.0, v=0.0)); w = campo["simulador"][q] * min(n, 4) / 4; r["peso"] += w; r["v"] += w * d["ev"]["simulador"][0]
            if n >= 2: r["decks"].append(q)
    for c, r in K.items(): r["v"] /= r["peso"]; z = C[c.lower().replace("’", "'")]; r.update(custo=z["custo"], preco=z["preco"], cores=z["cores"], tipo=z["tipo"][-1] if "Song" in z["tipo"] else z["tipo"][0], tinteiro=z["tinteiro"])
    K = sorted((r for r in K.values() if r["decks"]), key=lambda r: -r["peso"]); J = dict(atualizado=W1[-1]["updatedAt"], de=W1[0]["week"]["startDate"], partidas=int(sum(w["totalGames"] for w in W1)), decks=Dk, matriz=P.round(4).tolist(), n=N.astype(int).tolist(), campo={k: v.round(4).tolist() for k, v in campo.items()}, cartas=K, validacao=val)
    for d in Dk: d.pop("media")
    (AQUI / "dados" / "laboratorio.json").write_text(json.dumps(J, ensure_ascii=False, separators=(",", ":")) + "\n"); p = AQUI / "index.html"
    if p.exists(): h = p.read_text(); s = h.index(MARCA) + len(MARCA); p.write_text(h[:s] + json.dumps(J, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + h[h.index("</script>", s):])
    return J


if __name__ == "__main__":
    J = main(*sys.argv[1:3]); print(json.dumps(J["validacao"], indent=1)); print(J["partidas"], [w for w in J["campo"]])
    for d in sorted(J["decks"], key=lambda d: -d["ev"]["brasil"][0]): print(d["cores"], d["nome"], d["partidas"], *("%s %.1f [%.1f;%.1f]" % (k, *(100 * x for x in v)) for k, v in d["ev"].items()), "US$%.0f" % d["preco"], round(d["custo_medio"], 1), sum(c["q"] for c in d["cartas"]))
    for c in J["cartas"][:25]: print(c["n"], round(100 * c["peso"], 1), round(100 * c["v"], 1), [J["decks"][q]["nome"] for q in c["decks"]], c["preco"])
