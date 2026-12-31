# Portão de liberação para LLM: protocolo

Escrito e enviado ao repositório antes de abrir a parte de teste. O que mudar depois entra no fim, com data.

## Pergunta

Uma equipe tem uma aplicação com LLM no ar e uma versão nova. Com quantos casos de avaliação dá para liberar sem deixar passar uma piora? E quanto se economiza parando assim que a resposta aparece?

## Dados

Resultados reais e publicados, um por tarefa, sem rodar modelo nenhum aqui:

- **SWE-bench Experiments** (commit df8439f): sistemas que resolvem falhas de software. Desenvolvimento na parte *lite* (80 sistemas, 300 tarefas). Teste na parte *verified* (500 tarefas, todos os sistemas com 95% ou mais das tarefas registradas). As duas partes têm tarefas e sistemas em comum, então o teste é novo em combinações, não em natureza.
- **tau-bench** (commit 59a200c): agentes de atendimento de loja e de companhia aérea, com a mesma versão rodada 4 ou 8 vezes nas mesmas tarefas. Mostra quanto uma versão discorda de si mesma.

## Verdade e sorteio

Para cada par de sistemas (atual, candidata), a verdade é a diferença de acerto nas 500 tarefas. Cada rodada sorteia casos com reposição e aplica as regras. Piora: candidata de 5 a 10 pontos abaixo. Igual ou melhor: de 0 a 5 pontos acima. São 1.500 pares sorteados por faixa e 100 rodadas por par.

## Regras comparadas

- **A nota não caiu**: libera se a candidata acertou pelo menos tantos casos quanto a atual.
- **Nenhuma falha nova**: libera se nenhum caso que passava deixou de passar.
- **Portão**: libera quando o limite inferior da diferença passa de −5 pontos; barra quando o limite superior fica abaixo de zero; senão pede mais casos. Olha a cada 50 casos, até 1.000. Os cortes são de Wang e Tsiatis (forma 0,25), com 5% de erro somando todas as olhadas. A variância é de casos pareados, com o ajuste de Agresti e Min. Margem, passo, máximo e forma foram fixados na parte *lite*.

## Medidas

1. **Piora que passa** (principal): parte das rodadas de piora em que a regra libera. Também na borda, com pares de −5,5 a −4,5 pontos.
2. Versão boa liberada, barrada e sem decisão.
3. Casos usados até decidir, contra os 1.000 planejados, e o custo disso com o preço por tarefa publicado por 39 sistemas.
4. No tau-bench: quantas vezes cada regra barra uma versão idêntica à atual.

Intervalos de 95% por reamostragem de sistemas (500 vezes): sorteiam-se sistemas com reposição, e o peso de um par é o produto das vezes em que seus dois sistemas saíram.

## Critério

O portão serve se deixar passar no máximo 5% das pioras (limite superior do intervalo) e liberar pelo menos 80% das versões iguais ou melhores (limite inferior). Se falhar, a página diz.

## Limites conhecidos antes do teste

As tarefas são de programação e atendimento em inglês. O sorteio com reposição trata as 500 tarefas como o mundo inteiro. Nota dada por outro LLM tem erro próprio, que não está medido aqui. O portão mede o que os casos cobrem e mais nada.

## Registro de mudanças

30/12/2026, depois do teste:

- A medida 4, no tau-bench, tinha um defeito de desenho para o portão. Ressortear com reposição as mesmas 50 ou 115 tarefas trata a sorte de uma rodada como se fosse diferença verdadeira, e o portão "barrava" uma versão idêntica em 16% a 35% das vezes. O número continua em `resultado.json`. A medida correta, sem ressortear, foi acrescentada e está marcada como posterior ao teste. A lição vale para quem usa a ferramenta: repetir os mesmos casos não cria informação nova. As outras duas regras não usam ressorteio e não mudaram.
