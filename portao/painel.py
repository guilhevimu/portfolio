"""Leva os resultados para dentro da página."""
import json, re, subprocess, sys, tempfile
from pathlib import Path
import dados

MODELO = re.compile(r"^2026\d{4}_mini-v2\.0\.0_(.+)$")


def trocar(h, a, b, novo):
    i = h.index(a) + len(a)
    return h[:i] + novo + h[h.index(b, i):]


def bonito(n):
    n = n.removesuffix("-high")
    m = re.match(r"claude-4-(\d)-(\w+)", n)
    if m:
        return f"Claude {m[2].capitalize()} 4.{m[1]}"
    for a, b in (("gpt-5-2-codex", "GPT-5.2 Codex"), ("gpt-5-2", "GPT-5.2"), ("gpt-5-mini", "GPT-5 mini"), ("deepseek-3-2", "DeepSeek 3.2"), ("gemini-3-flash", "Gemini 3 Flash"),
                 ("gemini-3-pro", "Gemini 3 Pro"), ("glm-5", "GLM-5"), ("kimi-k2-5", "Kimi K2.5"), ("minimax-2-5", "MiniMax 2.5")):
        if n == a:
            return b
    return n


def principal():
    R = json.loads((dados.AQUI / "dados/resultado.json").read_text())
    nomes, X = dados.swe("verified")
    S = sorted([(bonito(MODELO.match(n)[1]), "".join(f"{int(''.join(map(str, X[i][k:k + 4])), 2):x}" for k in range(0, 500, 4))) for i, n in enumerate(nomes) if MODELO.match(n)])
    ix = [s[0] for s in S]
    par = [ix.index("Claude Sonnet 4.5"), ix.index("Claude Haiku 4.5")]  # caso comum: trocar por um modelo menor do mesmo fabricante
    with tempfile.TemporaryDirectory() as t:  # a saída mostrada é a da ferramenta de verdade
        for nome, k in (("atual", par[0]), ("nova", par[1])):
            bits = [int(b) for h in S[k][1] for b in f"{int(h, 16):04b}"]
            (Path(t) / f"{nome}.jsonl").write_text("".join(json.dumps(dict(caso=f"t{i}", nota=b)) + "\n" for i, b in enumerate(bits)))
        saida = subprocess.run([sys.executable, str(dados.AQUI / "portao.py"), "atual.jsonl", "nova.jsonl"], cwd=t, capture_output=True, text=True).stdout.strip()
    s = R["swe"]
    f = s["faixas"]
    p = lambda x, c=0: f"{x * 100:.{c}f}%".replace(".", ",")
    mil = lambda n: f"{n:,}".replace(",", ".")
    c = lambda n: next(x for x in s["curva"] if x["n"] == n)
    ret = R["tau"]["gpt-4o-retail"]
    lados = [v["por_n"][-1]["nota_barra"] for v in R["tau"].values()]
    d = dict(sistemas=S, par=par, r=s, max=R["config"]["maximo"], saida=saida,
             prova=f"Peguei {s['sistemas']} sistemas reais, com {s['tarefas']} tarefas cada, e sorteei {mil(f['piora']['pares'])} pares em que a candidata é de 5 a 10 pontos pior.",
             prova_nota=(f"Cada par foi avaliado 100 vezes, com casos sorteados. Aqui o Portão dá uma olhada só, para comparar com o mesmo número de casos. Olhando a cada 50, até {mil(R['config']['maximo'])}, "
                         f"passam {p(f['piora']['libera']['valor'], 2)} das pioras (faixa de {p(f['piora']['libera']['ic'][0], 2)} a {p(f['piora']['libera']['ic'][1], 2)}). Quando a piora é do tamanho exato da margem, passam {p(s['borda'], 1)}, como o cálculo prometia. "
                         f"Com 300 casos, a regra da nota também quase não deixa piora passar, mas barra {p(1 - c(300)['igual ou melhor']['nota']['valor'])} das versões boas. "
                         f"A regra “nenhuma falha nova” é pior nisso: com 100 casos, barra {p(1 - c(100)['igual ou melhor']['falha_nova']['valor'])} das versões boas."),
             limites=[f"Agente repetido muda de resposta. No tau-bench, a mesma versão, com as mesmas {ret['tarefas']} tarefas de loja, muda de resultado em {p(ret['tarefas_instaveis'])} delas entre repetições. Comparada consigo mesma, a nota “cai” em {p(min(lados))} a {p(max(lados))} das vezes.",
                      "Com 50 ou 100 tarefas, o Portão quase sempre responde “faltam casos”. Repetir os mesmos casos não resolve. É preciso caso novo.",
                      f"Uma piora menor que a margem de 5 pontos passa em cerca de metade das vezes ({p(f['piora pequena']['libera']['valor'])}). Se isso importa, use margem menor e mais casos.",
                      "Ele só mede o que os seus casos cobrem. Falha que ninguém testou continua invisível.",
                      "Se a nota vem de outro LLM, o erro desse juiz entra na conta sem aviso.",
                      "O teste usou tarefas de programação e de atendimento em inglês, e considerou as 500 tarefas como o mundo inteiro."])
    a = dados.AQUI / "index.html"
    h = a.read_text(encoding="utf-8")
    h = trocar(h, "<script>/*PORTAO*/", "</script>", "\n" + (dados.AQUI / "portao.js").read_text(encoding="utf-8"))
    h = trocar(h, '<script id="dados" type="application/json">', "</script>", json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"))
    a.write_text(h, encoding="utf-8")
    print(ix, saida, d["prova"], d["prova_nota"], *d["limites"], sep="\n")


if __name__ == "__main__":
    principal()
