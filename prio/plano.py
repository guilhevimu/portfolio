"""Da carteira ao plano explicado: roda o genético, calcula o teto, confere as regras e diz por que cada obra ficou de fora."""
import hashlib, json
import numpy as np
import conferir, exato, motor

REGRA = {"orçamento": "falta orçamento", "equipe": "falta equipe na regional", "desligamento": "subestação já tem obra com desligamento",
         "chuva": "obra exposta em mês de chuva", "prazo": "não termina no prazo", "dependência": "depende de obra que não entrou a tempo",
         "alternativa": "a outra solução do mesmo problema entrou"}


def motivo(c, inicio, o):
    """Tenta a obra em cada mês do plano final e devolve a regra que barra no mês menos ruim."""
    if o["alternativa"] and any(k in inicio and x["alternativa"] == o["alternativa"] for k, x in ((x["id"], x) for x in c["obras"])):
        return REGRA["alternativa"], None
    melhor = None
    for s in range(c["meses"] - o["duracao"] + 1):
        v = [x for x in conferir.violacoes(c, {**inicio, o["id"]: s}) if x[0] in REGRA]
        t = sorted({x[0] for x in v})
        if melhor is None or (len(t), len(v)) < melhor[0]:
            melhor = ((len(t), len(v)), t, s)
    if melhor is None:
        return "dura mais que o período", None
    if not melhor[1]:
        return "caberia, mas não foi escolhida", melhor[2]
    return " e ".join(REGRA[x] for x in melhor[1]), melhor[2]


def priorizar(c, semente=0, cfg=None, avisa=None):
    d = motor.matriz(c)
    rel = exato.resolver(d, 30, True)
    if rel["teto"] is None:
        raise ValueError("nenhum plano atende aos prazos com esse orçamento e essas equipes")
    fr = rel["fracao"] if motor.CFG.get("partida_relaxada") else None
    g = motor.genetico(d, semente, cfg, avisa, fr)
    ini = {o["id"]: int(s) for o, s in zip(c["obras"], g["inicio"]) if s >= 0}
    v = conferir.violacoes(c, ini)
    s0, v0, falta0 = motor.simples(d)
    ordem = sorted(ini, key=lambda k: (ini[k], -next(o["valor_mes"] / o["custo"] for o in c["obras"] if o["id"] == k)))
    ob = {o["id"]: o for o in c["obras"]}
    H = c["meses"]
    gasto = [round(sum(ob[k]["custo"] / ob[k]["duracao"] for k, s in ini.items() if s <= t < s + ob[k]["duracao"]), 1) for t in range(H)]
    fora = []
    for o in c["obras"]:
        if o["id"] not in ini:
            m, s = motivo(c, ini, o)
            fora.append(dict(id=o["id"], nome=o["nome"], motivo=m, mes_mais_perto=None if s is None else s + 1))
    return dict(
        carteira=c["nome"], sha256_carteira=hashlib.sha256(json.dumps(c, sort_keys=True).encode()).hexdigest(), semente=semente,
        prejuizo_evitado=round(conferir.valor(c, ini), 1), planilha=dict(prejuizo_evitado=round(float(v0), 1), prazos_perdidos=int(falta0)),
        teto=round(rel["teto"], 1), distancia_do_teto=round(1 - g["valor"] / rel["teto"], 4), violacoes=[list(map(str, x)) for x in v],
        ordem=[dict(posicao=i + 1, id=k, nome=ob[k]["nome"], regional=ob[k]["regional"], mes_inicio=ini[k] + 1, mes_fim=ini[k] + ob[k]["duracao"],
                    custo=ob[k]["custo"], prazo=ob[k]["prazo"]) for i, k in enumerate(ordem)],
        fora=fora, gasto_por_mes=gasto, orcamento=c["orcamento"], segundos=round(g["segundos"], 2))
