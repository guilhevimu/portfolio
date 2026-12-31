<img src="capas/capa.svg" width="100%" alt="Guilherme Vieira Muniz. Uso dados para decidir melhor: a quem vender, quando agir, o que contar. Mapa animado com os casos reais de dengue em 155 cidades do Brasil.">

Sou estatístico, cientista de dados e mestre em Modelos de Decisão e Saúde pela UFPB, em João Pessoa. Cada projeto abaixo diz o que se ganha, como foi medido e onde falha.

<a href="portao"><img src="capas/portao.svg" width="100%" alt="Portão para LLM: com 10 casos, 44% das pioras passam. Pelo Portão passam 0,7%."></a>

**A versão nova do LLM pode ir ao ar?** Portão estatístico para GitHub Actions, testado com 178 sistemas reais. Libera 99% das versões boas e roda 70% menos casos. [Ver projeto](portao)

<a href="prio"><img src="capas/prio.svg" width="100%" alt="PRIO: algoritmo genético que ordena obras e evita 13% mais prejuízo que a planilha, em 30 carteiras simuladas."></a>

**Qual obra da rede elétrica vem antes.** Algoritmo genético com oito regras de negócio, API e troca de arquivos entre AWS e OCI. Carteiras simuladas, comparadas com a melhor solução possível. [Ver projeto](prio)

<a href="sisdrones"><img src="capas/sisdrones.svg" width="100%" alt="SisDrones: acha 75% dos defeitos marcados em isoladores olhando 4% da foto."></a>

**Onde olhar primeiro na rede elétrica.** Defeitos em isoladores fotografados por drone, com o detector rodando no navegador. Também mostra que a separação pública destas fotos infla a nota em 17 pontos. [Ver projeto](sisdrones)

<a href="vendas"><img src="capas/vendas.svg" width="100%" alt="Vendas: mais 852 dólares a cada 1.000 clientes contatados, medidos por sorteio."></a>

**Quanto a campanha vendeu de verdade.** Experimento com sorteio: o ganho fica entre US$ 458 e US$ 1.279 a cada 1.000 clientes. Inclui calculadora de retorno. [Ver projeto](vendas)

<a href="https://github.com/guilhevimu/radar-dengue-brasil"><img src="capas/dengue.svg" width="100%" alt="Radar Dengue Brasil: 6 em cada 10 alertas certos, contra 2,5 repetindo a última semana."></a>

**Agir antes do surto, sem desperdiçar equipe.** Coleta sozinho duas vezes por semana, prevê quatro semanas e registra a previsão antes de o dado sair. [Ver projeto](https://github.com/guilhevimu/radar-dengue-brasil)

<a href="drone"><img src="capas/drone.svg" width="100%" alt="Contagem aérea: mil fotos de drone contadas em 38 minutos."></a>

**Volume de veículos sem montar equipe de contagem.** Fica 12% abaixo da contagem humana no total e erra 24% foto a foto. [Ver projeto](drone)

<a href="https://github.com/guilhevimu/sistema-suporte-psoriase"><img src="capas/psoriase.svg" width="100%" alt="Psoríase no celular: a rede roda no aparelho, sem servidor. Protótipo de pesquisa, não faz diagnóstico."></a>

**Seis redes neurais, uma escolhida para caber no celular.** Pesquisa de mestrado: 7 erros em 122 imagens de teste, sem validação externa. [Ver projeto](https://github.com/guilhevimu/sistema-suporte-psoriase)

<a href="https://guilhevimu.github.io/optcg-connections/lorcana/"><img src="capas/cartas.svg" width="100%" alt="Newsletters de One Piece e Lorcana: o deck campeão dobrou em uma semana, de 6,2% para 12,2%."></a>

**Duas newsletters no ar.** [Lorcana Connections](https://guilhevimu.github.io/optcg-connections/lorcana/), com [laboratório de decks](https://guilhevimu.github.io/optcg-connections/lorcana/laboratorio/), e [OPTCG Connections](https://guilhevimu.github.io/optcg-connections/), com [o mar do meta](https://guilhevimu.github.io/optcg-connections/mar/).

## Como eu trabalho

1. **Regra antes do resultado.** O protocolo entra no histórico antes de abrir o teste.
2. **Contra o mais simples.** Um modelo só fica se vencer a regra de uma linha. Em vendas, a tabela ganhou, e ficou a tabela. No PRIO, a programação inteira empatou, e está escrito.
3. **Ganho em dinheiro, horas ou ação evitada.** Com faixa de incerteza e hipóteses à vista.
4. **O erro aparece ao lado do acerto.**
5. **Tudo se refaz.** Dado público conferido por hash e testes automáticos a cada mudança.

## O que há aqui

| Pasta | Conteúdo |
|---|---|
| [`portao/`](portao) | Portão de liberação para LLM: ferramenta, etapa de GitHub Actions, protocolo e testes |
| [`prio/`](prio) | Ordem de obras: algoritmo genético, API, ponte AWS e OCI, protocolo e testes |
| [`sisdrones/`](sisdrones) | Defeitos em isoladores: treino, detector no navegador, protocolo e testes |
| [`vendas/`](vendas) | Experimento de campanha, página com calculadora, protocolo e testes |
| [`drone/`](drone) | Contagem de veículos, página com varredura, protocolo e testes |
| [`lorcana/`](lorcana) | Cálculo do laboratório de decks |
| [`psoriase/`](psoriase) | Página da corrida das redes |
| `index.html` | Página inicial do portfólio |

Desenvolvido com apoio do Claude, da Anthropic.
