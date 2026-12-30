# Protocolo

Gravado antes de abrir o conjunto de teste.

O que já se sabia ao escrever: as médias do experimento inteiro são públicas (cerca de US$ 0,77 a mais por cliente com o e-mail masculino e US$ 0,42 com o feminino). O desempenho das políticas no teste não era conhecido.

**Pergunta.** A quem enviar qual oferta para ganhar mais dinheiro, descontado o custo do contato?

**Dados.** Experimento público MineThatData (Hillstrom, 2008): 64.000 clientes sorteados para receber e-mail de moda masculina, feminina ou nenhum. Desfecho: gasto em dólares nas duas semanas seguintes.

**Divisão.** Metade desenvolvimento, metade teste, estratificada pelo grupo sorteado, semente 2026. O teste roda uma vez.

**Decisão.** Para cada cliente, o contato vale a pena se `margem × gasto incremental > custo`. Só a razão `r = custo ÷ margem` importa, então o resultado é calculado para r de US$ 0 a US$ 2.

**Candidatos.** Regressão linear por grupo; conversão por regressão logística vezes gasto médio de quem compra; conversão por árvores vezes gasto médio; tabela por perfil de compra.
Escolha: maior ganho médio em r de 0 a 1,5, por validação cruzada em cinco partes, só no desenvolvimento.

**Comparações.** Não enviar; enviar a melhor oferta única para todos (escolhida no desenvolvimento, e só se ela se pagar em r); regra simples do comerciante (cada um recebe a oferta do que já comprou).

**Medida.** Ganho por cliente frente a não enviar, estimado pelo sorteio: média do gasto de quem recebeu, por acaso, exatamente o que a política mandaria, dividida pela probabilidade do sorteio. Intervalo de 95% por reamostragem de 2.000 amostras de clientes.

**O que conta como sucesso.** Ganho da política frente à melhor oferta única com intervalo acima de zero. Se não houver, o resultado publicado é esse.
