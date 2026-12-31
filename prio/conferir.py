"""Conferidor independente. Lê a carteira e o plano como texto e não usa nada do encaixe."""


def violacoes(c, inicio):
    """inicio: {id: mês de início}. Devolve a lista de regras quebradas."""
    ob, H, v = {o["id"]: o for o in c["obras"]}, c["meses"], []
    fim = {k: s + ob[k]["duracao"] for k, s in inicio.items()}
    gasto = [0.0] * H
    gente = {}
    parada = {}
    for k, s in inicio.items():
        o = ob[k]
        if s < 0 or fim[k] > H:
            v.append(("fora do ano", k))
            continue
        for t in range(s, fim[k]):
            gasto[t] += o["custo"] / o["duracao"]
            gente[o["regional"], t] = gente.get((o["regional"], t), 0) + o["equipes"]
            if o["desligamento"]:
                parada.setdefault((o["subestacao"], t), []).append(k)
            if o["exposta"] and t in c.get("chuva", {}).get(o["regional"], []):
                v.append(("chuva", k, t))
    v += [("orçamento", t) for t in range(H) if gasto[t] > c["orcamento"][t] + 1e-6]
    v += [("equipe", g, t) for (g, t), q in gente.items() if q > c["equipes"][g][t]]
    v += [("desligamento", *x) for x, q in parada.items() if len(q) > 1]
    alt = {}
    for k, o in ob.items():
        if o["prazo"] is not None and (k not in fim or fim[k] > o["prazo"]):
            v.append(("prazo", k))
        if o["inicio_fixo"] is not None and inicio.get(k) != o["inicio_fixo"]:
            v.append(("em andamento", k))
        if k in inicio and o["depende_de"] and (o["depende_de"] not in fim or fim[o["depende_de"]] > inicio[k]):
            v.append(("dependência", k))
        if k in inicio and o["alternativa"]:
            alt[o["alternativa"]] = alt.get(o["alternativa"], 0) + 1
    v += [("alternativa", a) for a, q in alt.items() if q > 1]
    return v


def valor(c, inicio):
    ob = {o["id"]: o for o in c["obras"]}
    return sum(ob[k]["valor_mes"] * (c["horizonte_valor"] - s - ob[k]["duracao"]) for k, s in inicio.items())
