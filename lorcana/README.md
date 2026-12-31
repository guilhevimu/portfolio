<img src="../capas/cartas.svg" width="100%" alt="Newsletters de One Piece e Lorcana: o deck campeão dobrou em uma semana, de 6,2% para 12,2%.">

# Laboratório Lorcana

Para quem não sabe quais decks e cartas estão fortes. Mostra o que ganha, com que certeza, quanto custa e o que escolher contra o campo que você vai enfrentar.

[Abrir o laboratório](https://guilhevimu.github.io/portfolio/lorcana/) · Dados de 30/12/2026, formato Core, coleção Hyperia City (14)

## O que ele responde

| Pergunta | Onde |
|---|---|
| Por qual deck começo? | Topo da página, com motivo, preço e ponto fraco |
| O que ganha no simulador e o que ganha na mesa? | Mapa com as duas fontes |
| Qual é a lista? | 60 cartas, com botão de copiar |
| O que jogar no meu torneio? | Campo ajustável; começa na final do Circuito Liga Lorcana |
| Quais cartas comprar primeiro? | Presença nos decks mais jogados, com filtro por tinta |

## Como funciona

1. **Reconhecer o deck.** O simulador muda o identificador dos decks toda semana. Aqui, dois são o mesmo quando têm 40 ou mais das 60 cartas em comum.
2. **Estimar o confronto.** Cada par começa na previsão de um modelo de força (Bradley-Terry) e se move para o resultado observado conforme há partidas. O peso é de 200 partidas.
3. **Somar contra o campo.** A vitória esperada de um deck é a média dos confrontos, pesada pelo que se joga.

## O teste

Só com as cinco semanas anteriores, previu os confrontos das semanas de 20 e 27/12: 98 pares com 100 partidas ou mais.

| | Resultado |
|---|---|
| Acertou o favorito, quando a diferença passou de 3 pontos | 90% |
| Erro médio | 2,1 pontos (só o acaso dá 1,5; supor 50% daria 6,6) |
| Correlação com as filas de melhor de 3 | 0,97 em 63 pares |

O peso de 200 foi fixado antes de olhar a tabela de sensibilidade; de 25 a 400 o resultado quase não muda.

## Atualizar

```
git clone https://github.com/AlexandreRivet/lorcana-tools
git clone https://github.com/bertcafecito/disney-lorcana-datahub
pip install numpy pytest
python laboratorio.py ./lorcana-tools ./disney-lorcana-datahub && pytest
```

Os números de torneio (`MUNDO`, `BRASIL`, `TORNEIO`) são lidos à mão. A recomendação do topo também: ao atualizar, confira se ela ainda vale.

## Limites

- As listas são a média do que se joga, não a de um campeão.
- Presença não prova que a carta ganha o jogo: a fonte não separa partidas com e sem ela.
- Os percentuais de torneio vêm de outra base e não se comparam em valor com os do simulador.
- Preços: o menor dos Estados Unidos em 01/12/2026. No Brasil, confira no [Liga Lorcana](https://www.ligalorcana.com.br/).

## Fontes

- Partidas: © [Duels.ink](https://duels.ink/stats), pelo histórico público de [lorcana-tools](https://github.com/AlexandreRivet/lorcana-tools). A parte de torneios desse histórico está marcada como dado de teste e não foi usada.
- Torneios: [InkDecks](https://inkdecks.com/lorcana-metagame), lido em 30/12/2026.
- Cartas e preços: Lorcast, via [Disney Lorcana Data Hub](https://github.com/bertcafecito/disney-lorcana-datahub), MIT.

Projeto de fã, sem ligação com Disney ou Ravensburger. Não usa imagens das cartas.
