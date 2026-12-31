"""Leva o motor do navegador e os resultados para dentro da página."""
import json, re
import carteira, plano
from experimento import AQUI

def trocar(h, a, b, novo):
    i = h.index(a) + len(a)
    return h[:i] + novo + h[h.index(b, i):]


def principal(refazer=True):
    R = json.loads((AQUI / "dados/resultado.json").read_text(encoding="utf-8"))
    ex = AQUI / "dados/exemplo.json"
    if refazer or not ex.exists():
        ex.write_text(json.dumps(plano.priorizar(carteira.gerar(1001)), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    P = json.loads(ex.read_text(encoding="utf-8"))
    T = R["teste"]
    n1 = lambda x, c=1: f"{x * 100:.{c}f}%".replace(".", ",")
    k = T["exato_melhor"]
    leitura = (f"PRIO e programação inteira sozinha tiveram o mesmo limite de {R['limite_exato_s']} segundos por carteira. A distância média até o teto foi de {n1(T['distancia_genetico']['media'], 2)} "
               f"para o PRIO e de {n1(T['distancia_exato']['media'], 2)} para a programação inteira, que achou o melhor plano em {k} das {T['carteiras']} carteiras. "
               f"O PRIO usa programação inteira por dentro, em pedaços pequenos. "
               f"A planilha perdeu algum prazo legal em {T['carteiras_com_prazo_perdido_planilha']} carteiras e o PRIO em {'nenhuma' if T['prazos_perdidos_genetico'] == 0 else T['prazos_perdidos_genetico']}.")
    esc = [dict(n=int(n), ganho=e["ganho_sobre_planilha"]["media"], g=e["distancia_genetico"]["media"], e=e["distancia_exato"]["media"] if e["distancia_exato"] else None, s=e["segundos_genetico"])
           for n, e in sorted([*R["escala"].items(), ("120", T)], key=lambda x: int(x[0]))]
    leitura_escala = f"Cinco carteiras de cada tamanho, e {T['carteiras']} na de 120. Tempos medidos com {R['maquina'].split(', ')[1]}."
    lim = [f"Na mesma carteira, dez rodadas com sorteios diferentes variam até {n1(R['estabilidade']['amplitude'], 2)} entre si.",
           "Quando as regras cabem em equações, como aqui, a programação inteira é uma alternativa séria. O PRIO compensa quando a carteira cresce ou quando uma regra não vira equação."]
    d = dict(carteira=carteira.gerar(1001), servidor=dict(valor=P["prejuizo_evitado"], distancia=P["distancia_do_teto"]), teste=T, limite=R["limite_exato_s"],
             carteiras=[dict(p=r["planilha"] / r["teto"], g=r["genetico"] / r["teto"], e=r["exato"] / r["teto"] if r["exato"] else None) for r in R["carteiras"]],
             escala=esc, leitura=leitura, leitura_escala=leitura_escala, limites=lim,
             csv="\n".join(",".join(str(o[c]) for c in ("posicao", "id", "nome", "regional", "mes_inicio", "mes_fim")) for o in P["ordem"][:5]))
    p = AQUI / "index.html"
    h = p.read_text(encoding="utf-8")
    h = trocar(h, "<script>/*MOTOR*/", "</script>", "\n" + (AQUI / "motor.js").read_text(encoding="utf-8"))
    h = trocar(h, '<script id="dados" type="application/json">', "</script>", json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"))
    p.write_text(h, encoding="utf-8")
    print(leitura, leitura_escala, lim, sep="\n")


if __name__ == "__main__":
    import sys
    principal("--so-pagina" not in sys.argv)
