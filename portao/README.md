<img src="../capas/portao.svg" width="100%" alt="Portão para LLM: com 10 casos, 44% das pioras passam. Pelo Portão passam 0,7%.">

# Portão: a versão nova do seu LLM pode ir ao ar?

Compara a versão nova com a atual, caso a caso, e responde **liberar**, **barrar** ou **faltam casos**. Um arquivo Python, sem dependência e sem chave de API. A página [`index.html`](index.html) roda o Portão ao vivo com resultados reais e aceita os seus.

## O que se ganha

Teste com 178 sistemas reais do SWE-bench Verified, 500 tarefas cada. Em cada par, uma versão faz o papel de atual e a outra de candidata.

| | Só 10 casos, "a nota não caiu" | Portão |
|---|---|---|
| Pioras de 5 a 10 pontos que passam | 44% | **0,65%** (0,53% a 0,78%) |
| Versões iguais ou melhores liberadas | 73% | **99%** |
| Casos usados até liberar uma versão boa | 10 | 299 em média, de 1.000 planejados |

Parar assim que a resposta aparece poupa 70% dos casos. Pelo custo mediano publicado por 39 sistemas, US$ 0,33 por tarefa de programação, são cerca de US$ 230 a menos por versão avaliada. É um cenário: troque pelo seu custo na página.

## Usar

```bash
python portao.py atual.jsonl nova.jsonl --margem 0.05
```

Uma linha por caso: `{"caso": "reembolso-12", "nota": 1, "critico": false}`. Repita o caso para registrar várias rodadas. Saída 0 libera, 1 barra, 2 pede mais casos, 3 indica erro no arquivo.

**Caso crítico não entra em média.** Marque `"critico": true` no que nunca pode falhar, como revelar dado pessoal. Uma falha barra. Se nenhum falhar, o relatório diz quanto risco ainda cabe naquela quantidade de casos.

No GitHub Actions:

```yaml
- uses: guilhevimu/portfolio/portao@main
  with:
    atual: avaliacao/atual.jsonl
    candidata: avaliacao/nova.jsonl
    margem: "0.05"
```

## Como decide

Mede a diferença por caso, com ajuste para amostra pequena, e olha a cada 50 casos. Olhar várias vezes aumenta a chance de erro, então os cortes são mais duros no começo (família de Wang e Tsiatis, 5% somando todas as olhadas). Libera quando a piora possível cabe na margem. Barra quando a piora é certa.

## Limites

- A mesma versão, comparada consigo mesma no tau-bench, tem nota menor em 42% a 48% das vezes. Agente repetido muda de resposta.
- Com 50 ou 100 casos, a resposta mais comum é "faltam casos". Repetir os mesmos casos não resolve.
- Piora menor que a margem passa em cerca de metade das vezes.
- Só mede o que os casos cobrem. Se a nota vem de outro LLM, o erro do juiz entra sem aviso.
- Teste com tarefas de programação e atendimento em inglês.

## Refazer

`python experimento.py` baixa os resultados nos commits fixados e refaz tudo em menos de um minuto. O [protocolo](PROTOCOLO.md) foi gravado antes de abrir a parte de teste e registra o que mudou depois. Dados: [SWE-bench Experiments](https://github.com/SWE-bench/experiments) e [tau-bench](https://github.com/sierra-research/tau-bench).
