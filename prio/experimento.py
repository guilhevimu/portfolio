"""Teste do protocolo: python experimento.py [processos]. Grava dados/resultado.json."""
import json, platform, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import carteira, conferir, exato, motor

AQUI = Path(__file__).parent


def plano_ids(c, ini):
    return {o["id"]: int(s) for o, s in zip(c["obras"], ini) if s >= 0}


def rodada(a):
    semente, n, segundos = a
    c = carteira.gerar(semente, n)
    d = motor.matriz(c)
    rel = exato.resolver(d, 60, True)
    fr = rel["fracao"] if motor.CFG.get("partida_relaxada") else None
    motor.genetico(d, 0, dict(populacao=2, geracoes=1, busca_inicial=5, busca_passos=5))  # compila antes de medir tempo
    t = time.time()
    g = motor.genetico(d, 0, fracao=fr)
    tg = time.time() - t
    e = exato.resolver(d, segundos)
    s, p = motor.simples(d), motor.simples(d, "valor")
    teto = min(x for x in (e["teto"], rel["teto"]) if x is not None)
    r = dict(semente=semente, n=n, teto=teto, teto_relaxado=rel["teto"], genetico=g["valor"], genetico_s=tg, exato=e["valor"], provado=e["provado"], exato_s=e["segundos"],
             planilha=float(s[1]), planilha_prazos=int(s[2]), pontuacao=float(p[1]), pontuacao_prazos=int(p[2]), feitas=int((g["inicio"] >= 0).sum()),
             feitas_planilha=int((s[0] >= 0).sum()), genetico_prazos=g["falta"])
    viol = {}
    for nome, x in (("genetico", g["inicio"]), ("planilha", s[0]), ("pontuacao", p[0]), ("exato", e["inicio"] if e["valor"] is not None else None)):
        if x is None:
            continue
        ids = plano_ids(c, x)
        viol[nome] = [list(map(str, v)) for v in conferir.violacoes(c, ids)]
        if nome == "genetico":
            assert abs(conferir.valor(c, ids) - g["valor"]) < 1e-3
    r["violacoes"] = viol
    return r


def estabilidade(k):
    d = motor.matriz(carteira.gerar(1001))
    fr = exato.resolver(d, 60, True)["fracao"] if motor.CFG.get("partida_relaxada") else None
    return motor.genetico(d, k, fracao=fr)["valor"]


def ic(x, vezes=5000):
    x, r = np.asarray(x, float), np.random.default_rng(7)
    m = x[r.integers(0, len(x), (vezes, len(x)))].mean(1)
    return dict(media=float(x.mean()), ic=[float(v) for v in np.percentile(m, [2.5, 97.5])], menor=float(x.min()), maior=float(x.max()))


def resumo(R):
    g = lambda k: np.array([r[k] for r in R], float)
    teto = g("teto")
    return dict(carteiras=len(R), ganho_sobre_planilha=ic(g("genetico") / g("planilha") - 1), ganho_sobre_pontuacao=ic(g("genetico") / g("pontuacao") - 1),
                distancia_genetico=ic(1 - g("genetico") / teto), distancia_planilha=ic(1 - g("planilha") / teto),
                distancia_exato=ic([1 - r["exato"] / r["teto"] for r in R if r["exato"]]) if any(r["exato"] for r in R) else None,
                genetico_menos_exato=ic([(r["genetico"] - r["exato"]) / r["teto"] for r in R if r["exato"]]) if any(r["exato"] for r in R) else None,
                exato_sem_plano=sum(r["exato"] is None for r in R), exato_provado=sum(r["provado"] for r in R),
                exato_melhor=sum(r["exato"] is not None and r["exato"] > r["genetico"] + 1e-6 for r in R),
                segundos_genetico=float(np.median(g("genetico_s"))), segundos_exato=float(np.median(g("exato_s"))),
                violacoes_genetico=sum(len(r["violacoes"]["genetico"]) for r in R), prazos_perdidos_genetico=int(g("genetico_prazos").sum()),
                prazos_perdidos_planilha=int(g("planilha_prazos").sum()), carteiras_com_prazo_perdido_planilha=int((g("planilha_prazos") > 0).sum()))


if __name__ == "__main__":
    k = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    seg = motor.CFG["exato"]["segundos"]
    with ProcessPoolExecutor(k) as p:
        R = list(p.map(rodada, [(s, 120, seg) for s in range(1001, 1031)]))
        print("teste", flush=True)
        S = list(p.map(estabilidade, range(10)))
        print("estabilidade", flush=True)
        esc = {n: list(p.map(rodada, [(s, n, seg) for s in range(2001, 2006)])) for n in (60, 300, 600)}
    s = dict(maquina=f"{platform.system()}, {k} processos ao mesmo tempo", limite_exato_s=seg, regras=motor.CFG, teste=resumo(R), carteiras=R,
             estabilidade=dict(valores=S, amplitude=float((max(S) - min(S)) / np.mean(S))), escala={str(n): resumo(x) for n, x in esc.items()})
    (AQUI / "dados").mkdir(exist_ok=True)
    (AQUI / "dados/resultado.json").write_text(json.dumps(s, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in s.items() if k in ("teste", "escala")}, indent=1), S)
