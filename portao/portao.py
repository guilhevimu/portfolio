"""Portão de liberação para aplicações com LLM. Compara a versão candidata com a atual, caso a caso, e decide: liberar, barrar ou pedir mais casos.

    python portao.py atual.jsonl candidata.jsonl --margem 0.05

Cada linha do JSONL: {"caso": "id", "nota": 0 ou 1 (ou entre 0 e 1), "critico": true/false}. O mesmo caso pode aparecer várias vezes (repetições).
Saída 0 libera, 1 barra, 2 faltam casos, 3 erro de entrada. Só usa a biblioteca padrão.
"""
import argparse, functools, json, math, random, sys

LIBERA, BARRA, FALTA = "liberar", "barrar", "faltam casos"
COD = {LIBERA: 0, BARRA: 1, FALTA: 2}
PADRAO = dict(margem=0.05, alfa=0.05, passo=50, maximo=1000, forma=0.25)


@functools.lru_cache(maxsize=None)
def limites(k, forma=0.25, alfa=0.05):
    """Cortes de z para k olhadas igualmente espaçadas (família de Wang e Tsiatis), com erro total alfa somando todas as olhadas."""
    pts = 161
    phi = lambda x: 0.5 * math.erfc(-x / math.sqrt(2))

    def cruza(c):
        """Chance de passar o corte em alguma olhada quando não há diferença. Soma acumulada na escala de Brown, com passo 1."""
        lim = [c * ((i + 1) / k) ** (forma - 0.5) * math.sqrt(i + 1) for i in range(k)]
        total, grade, dens = 0.0, [0.0], [1.0]
        for b in lim:
            total += sum(d * (1 - phi(b - g)) for g, d in zip(grade, dens))
            a = -6 * math.sqrt(k)
            h = (b - a) / (pts - 1)
            nova = [a + h * j for j in range(pts)]
            soma = [sum(d * math.exp(-0.5 * (x - g) ** 2) for g, d in zip(grade, dens) if abs(x - g) < 8) / math.sqrt(2 * math.pi) for x in nova]
            peso = [h / 2 if j in (0, pts - 1) else h for j in range(pts)]
            grade, dens = nova, [s * w for s, w in zip(soma, peso)]
        return total

    a, b = 1.0, 6.0
    for _ in range(22):
        m = (a + b) / 2
        a, b = (m, b) if cruza(m) > alfa else (a, m)
    return [b * ((i + 1) / k) ** (forma - 0.5) for i in range(k)]


def medida(soma, soma2, n):
    """Diferença média e erro padrão, com o ajuste de Agresti e Min (dois casos fictícios) para não confiar demais em amostra pequena."""
    m = soma / (n + 2)
    return m, math.sqrt(max((soma2 + 1) / (n + 2) - m * m, 1e-12) / (n + 2))


def decidir(dif, **cfg):
    """dif: lista de (nota da candidata - nota da atual), um valor por caso, em ordem sorteada antes. Olha a cada `passo` casos e para quando já sabe."""
    c = {**PADRAO, **cfg}
    k = c["maximo"] // c["passo"]
    z = limites(k, c["forma"], c["alfa"])
    s = s2 = 0.0
    trilha = []
    for i, d in enumerate(dif[: k * c["passo"]], 1):
        s, s2 = s + d, s2 + d * d
        if i % c["passo"] == 0:
            m, ep = medida(s, s2, i)
            q = z[i // c["passo"] - 1]
            trilha.append(dict(n=i, dif=m, baixo=m - q * ep, alto=m + q * ep))
            if m - q * ep > -c["margem"]:
                return dict(decisao=LIBERA, n=i, trilha=trilha)
            if m + q * ep < 0:
                return dict(decisao=BARRA, n=i, trilha=trilha)
    return dict(decisao=FALTA, n=min(len(dif), k * c["passo"]), trilha=trilha)


def ler(caminho):
    r = {}
    with open(caminho, encoding="utf-8") as f:
        for i, l in enumerate(f, 1):
            if not l.strip():
                continue
            try:
                j = json.loads(l)
                nota = float(j["nota"])
                caso = str(j["caso"])
            except (ValueError, KeyError, TypeError):
                raise SystemExit(f"{caminho}, linha {i}: preciso de caso e nota") from None
            if not 0 <= nota <= 1:
                raise SystemExit(f"{caminho}, linha {i}: nota fora de 0 a 1")
            c = r.setdefault(caso, dict(notas=[], critico=False))
            c["notas"].append(nota)
            c["critico"] |= bool(j.get("critico", False))
    return r


def comparar(atual, candidata, semente=0, **cfg):
    comuns = sorted(set(atual) & set(candidata))
    media = lambda v: sum(v) / len(v)
    random.Random(semente).shuffle(comuns)
    dif = [media(candidata[c]["notas"]) - media(atual[c]["notas"]) for c in comuns]
    r = decidir(dif, **cfg)
    criticos = [c for c in comuns if atual[c]["critico"] or candidata[c]["critico"]]
    falhou = sorted(c for c in criticos if min(candidata[c]["notas"]) < 1)
    sumiu = sorted(c for c in atual if atual[c]["critico"] and c not in candidata)
    if falhou or sumiu:  # caso crítico não entra em média: uma falha basta
        r = {**r, "decisao": BARRA}
    n = len(comuns)
    r.update(casos=n, nota_atual=media([media(atual[c]["notas"]) for c in comuns]) if n else None,
             nota_candidata=media([media(candidata[c]["notas"]) for c in comuns]) if n else None,
             criticos=len(criticos), criticos_falhos=falhou, criticos_sumidos=sumiu, sem_par=len(set(atual) ^ set(candidata)),
             teto_falha_critica=1 - 0.05 ** (1 / len(criticos)) if criticos and not falhou else None,
             pioraram=sorted((c for c, d in zip(comuns, dif) if d < 0))[:50])
    return r


def relatorio(r, margem):
    p = lambda x: f"{100 * x:.1f}%".replace(".", ",")
    q = lambda x: f"{100 * x:+.1f}".replace(".", ",")
    t = [f"## Portão: {r['decisao']}", ""]
    if r["criticos_falhos"]:
        t.append(f"{len(r['criticos_falhos'])} caso(s) crítico(s) falharam: {', '.join(r['criticos_falhos'][:10])}. Um basta para barrar.")
    if r["criticos_sumidos"]:
        t.append(f"Casos críticos sem resultado na candidata: {', '.join(r['criticos_sumidos'][:10])}.")
    if r["casos"]:
        t.append(f"Atual {p(r['nota_atual'])}, candidata {p(r['nota_candidata'])}, em {r['casos']} casos comuns.")
    if r["trilha"]:
        u = r["trilha"][-1]
        t.append(f"Depois de {u['n']} casos, a diferença está entre {q(u['baixo'])} e {q(u['alto'])} pontos. A margem aceita é de {q(-margem)}.")
    if r["decisao"] == FALTA:
        t.append("Ainda não dá para separar piora de sorte. Junte mais casos ou aceite uma margem maior.")
    if r["teto_falha_critica"]:
        t.append(f"Nenhuma falha em {r['criticos']} casos críticos. Isso ainda é compatível com até {p(r['teto_falha_critica'])} de falha na vida real.")
    if r["sem_par"]:
        t.append(f"{r['sem_par']} caso(s) sem par ficaram fora da conta.")
    return "\n".join(t) + "\n"


def principal(arg=None):
    a = argparse.ArgumentParser(description="Decide se a versão candidata pode ir ao ar.")
    a.add_argument("atual"); a.add_argument("candidata")
    a.add_argument("--margem", type=float, default=PADRAO["margem"], help="piora máxima aceita, em fração (0.05 = 5 pontos)")
    a.add_argument("--maximo", type=int, default=PADRAO["maximo"], help="maior número de casos planejado; decida antes de olhar")
    a.add_argument("--passo", type=int, default=PADRAO["passo"])
    a.add_argument("--semente", type=int, default=0)
    a.add_argument("--json", action="store_true")
    o = a.parse_args(arg)
    if not 0 < o.margem < 1 or o.passo < 10 or o.maximo < o.passo:
        a.error("margem entre 0 e 1, passo de 10 ou mais, máximo maior que o passo")
    try:
        r = comparar(ler(o.atual), ler(o.candidata), o.semente, margem=o.margem, maximo=o.maximo, passo=o.passo)
    except (OSError, SystemExit) as e:
        print(e, file=sys.stderr)
        return 3
    print(json.dumps(r, ensure_ascii=False, indent=1) if o.json else relatorio(r, o.margem))
    return COD[r["decisao"]]


if __name__ == "__main__":
    sys.exit(principal())
