# PRIO: protocolo

Escrito e enviado ao repositório antes da comparação. O que mudar depois entra no fim, com data.

## Pergunta

Uma distribuidora de energia tem mais obras do que dinheiro e equipe. Em que ordem fazer, respeitando as regras, para evitar mais prejuízo? E quanto a ordem escolhida pelo algoritmo genético rende a mais que a planilha ordenada por benefício sobre custo?

## Carteiras

**Todas simuladas.** Nenhum dado, regra ou número veio de empresa. `carteira.py` gera as obras a partir de uma semente, com três famílias de obra (expansão, renovação e melhoria, os nomes usados no Módulo 2 do PRODIST), cinco regionais e doze meses. Os valores servem para comparar métodos na mesma carteira. Não servem para prever economia em reais de uma empresa.

## Regras (todas obrigatórias)

1. Desembolso do mês dentro do orçamento. O custo é dividido por igual pelos meses da obra.
2. Equipes da regional suficientes em cada mês.
3. Obra com prazo legal ou de segurança termina até o prazo.
4. Obra que depende de outra só começa depois que a outra termina.
5. Entre soluções alternativas para o mesmo problema, no máximo uma.
6. Uma obra com desligamento por vez em cada subestação.
7. Obra exposta não roda nos meses de chuva da regional.
8. Obra em andamento fica onde está.

## O que se maximiza

Prejuízo evitado, em R$ mil: valor mensal da obra vezes os meses entre o fim dela e o mês 24. Terminar antes rende mais.

## Métodos

- **Planilha**: ordena por benefício mensal sobre custo e encaixa cada obra no primeiro mês possível, com as mesmas regras. As obrigatórias entram primeiro, por prazo. É a comparação principal, porque é simples e boa.
- **Pontuação**: igual, mas ordena só pelo benefício, sem olhar custo.
- **Genético**: cada indivíduo é um plano pronto, sempre dentro das regras. O filho herda o mês de cada obra de um dos pais, as que sobram entram por benefício sobre custo, e uma busca local troca obras de lugar. Parâmetros fixos em `regras.json`, ajustados só nas carteiras de semente 1 a 5.
- **Genético com partida relaxada**: igual, mas parte da primeira geração nasce da solução da programação linear (a mesma que dá o teto). Se ajudar no ajuste, é a versão testada; a escolha fica registrada em `regras.json` antes do teste.
- **Exato**: programação inteira (HiGHS), com limite de tempo. Dá a melhor solução ou, se o tempo acabar, um teto que nenhum plano passa.

## Teste

30 carteiras de 120 obras, sementes 1001 a 1030, nunca usadas no ajuste. Um conferidor separado, que não divide código com o encaixe, checa as oito regras em todo plano.

Medidas: ganho do genético sobre a planilha, em % (média e intervalo de 95% por reamostragem das carteiras); distância até o teto do exato; violações; variação entre 10 sementes do algoritmo na mesma carteira. À parte, carteiras de 60, 300 e 600 obras, 5 de cada, para ver como escala.

## Regra de decisão

- O genético vale a pena se o limite inferior do ganho sobre a planilha passar de 3% e a distância média ao teto ficar em até 3%.
- Se o exato resolver tudo no mesmo tempo, o texto diz isso com todas as letras e recomenda o exato para estas regras.
- Qualquer violação reprova o método.

## Nuvem

A ponte entre AWS e OCI usa a interface compatível com S3 que as duas oferecem. O teste roda contra dois emuladores locais, um para cada lado. Nada foi implantado em conta real, e a página diz isso.

## Registro de mudanças

30/12/2026, antes de abrir as carteiras de teste, depois do ajuste nas sementes 1 a 5:

- O cruzamento por sorteio ficava a 3,3% do teto, e a 2,2% com a partida relaxada. Foi trocado pelo **cruzamento exato**: onde os dois pais concordam, o filho mantém; onde discordam, uma programação inteira pequena (30 obras soltas, até 1 segundo) acha a melhor combinação. Ficou a 0,57% em 60 segundos. A programação inteira sozinha, com os mesmos 60 segundos, ficou a 0,68%.
- Os dois métodos têm o mesmo limite no teste: 60 segundos por carteira, na mesma máquina, com o mesmo número de processos ao mesmo tempo.
- Como o limite é de tempo, a repetição em outra máquina pode dar planos um pouco diferentes.
- O gerador foi corrigido para nunca criar carteira em que os prazos legais não cabem nem em teoria.
- Comparação acrescentada: diferença entre o genético e a programação inteira, carteira por carteira, com intervalo de 95%. Se o intervalo incluir zero, o texto diz empate.
