# Portfólio de Guilherme Vieira Muniz

Projetos de dados que dizem o que se ganha, e com que certeza.

**Endereço:** https://guilhevimu.github.io/portfolio/

| Projeto | O que se ganha | Como foi medido | Onde está |
|---|---|---|---|
| Vendas: retorno de campanha | US$ 852 em vendas a mais a cada 1.000 clientes contatados [458; 1.279] | Experimento com sorteio, 31.999 clientes no teste | [vendas/](vendas) |
| Radar Dengue Brasil | 6 em cada 10 alertas certos, contra 2,5 repetindo a última semana | Teste de 2022 a 2024, por estado | [radar-dengue-brasil](https://github.com/guilhevimu/radar-dengue-brasil) |
| Drone: contagem de veículos | Mil fotos em 38 minutos, para estimar volume; 12% abaixo da contagem humana no total | 278 fotos de 38 locais separados | [drone/](drone) |
| Psoríase no celular, mestrado na UFPB | Sem custo de servidor e sem enviar a foto; 7 erros em 122 imagens | Teste interno, sem validação externa. Não faz diagnóstico | [sistema-suporte-psoriase](https://github.com/guilhevimu/sistema-suporte-psoriase) |
| OPTCG Connections | Seis semanas de torneios resumidas em uma página | 1.500 inscrições em 18 copas | [optcg-connections](https://github.com/guilhevimu/optcg-connections) |

**Laboratório:** [lorcana/](lorcana) mostra os decks e as cartas fortes de Lorcana, com listas prontas e um simulador do campo.

## O padrão de cada case

1. Protocolo gravado no histórico antes de abrir o teste.
2. Dado público baixado e conferido por hash.
3. Comparação com a regra mais simples que resolveria o problema.
4. Ganho em dinheiro, horas ou ação evitada, com intervalo. O que é hipótese aparece como cenário e pode ser ajustado.
5. Limites publicados ao lado do resultado.
6. Testes automáticos a cada mudança.

`index.html` é a página inicial; `vendas/`, `drone/` e `psoriase/` têm página própria. Desenvolvido com apoio do Claude, da Anthropic.
