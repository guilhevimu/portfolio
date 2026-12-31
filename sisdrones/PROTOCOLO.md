# SisDrones: protocolo

Escrito e enviado ao repositório antes de treinar qualquer modelo. O que mudar depois entra no fim, com data.

## Pergunta

Uma equipe voa a linha e volta com milhares de fotos. O programa consegue apontar os trechos do isolador que merecem o olho do especialista, e quantos defeitos escapam se a equipe olhar só esses trechos?

## Fotos

Insulator-Defect Detection (Zheng, Wu, Zhang, Wang e Xu, Sensors 2022, 22, 8801; figshare 10.6084/m9.figshare.21200986, CC BY 4.0), na cópia distribuída pela Supervisely no GitHub. São 1.600 arquivos com isoladores, partes quebradas e marcas de descarga (flashover por poluição). O programa baixa os arquivos e confere o SHA-256.

## O que a auditoria achou antes do treino

1. Os 1.600 arquivos são 400 fotos originais em quatro versões: a original e três espelhadas (`h`, `v` e `d`).
2. A separação distribuída espalha essas versões. Os 160 arquivos de teste têm, todos, uma versão da mesma foto no treino ou na validação.
3. Algumas fotos com números diferentes mostram a mesma cena.
4. As versões espelhadas foram marcadas mais de uma vez. Uma marcação humana repete a outra em 93% dos defeitos com IoU de 0,3 e em 88% com IoU de 0,5. Esse é o teto razoável para qualquer modelo aqui.

Uma nota medida nessa separação mistura detecção com lembrança.

## Separação usada aqui

- Unidade: a foto original. As quatro versões contam como uma.
- Grupo: fotos da mesma cena (8 ou mais pontos SIFT coerentes numa transformação de semelhança) ou com números de arquivo a até 5 de distância ficam sempre juntas.
- 3 partes por sorteio de grupos (semente 20261230). Cada foto é avaliada uma vez, pelo modelo que não viu o grupo dela.
- Dentro de cada treino, 15% dos grupos ficam de fora para escolher o corte de confiança. O teste não escolhe nada.

## Modelo

YOLOX-tiny pré-treinado em COCO, 3 classes (isolador, quebra, descarga), entrada de 640 × 384. AdamW, 1.100 passos de 8 fotos, taxa de 5e-4 com aquecimento de 100 passos e queda em cosseno, média móvel dos pesos (EMA), espelhamento, escala de 0,8 a 1,25, deslocamento e cor. Uma configuração só, sem busca. Antes de treinar, o código é testado decorando 16 fotos; esse teste não gera resultado.

## Medidas

Principal: **parte dos defeitos encontrados quando a equipe olha, em média, 5 trechos por foto**. O corte de confiança sai da parte interna do treino e é aplicado no teste sem ajuste; o número real de trechos por foto é informado junto. Um defeito conta como encontrado se um trecho apontado o cobre com IoU de 0,3 ou mais, um para um, sem exigir o tipo certo.

Secundárias: AP50 por classe; acerto do tipo; defeitos encontrados com 1 a 10 trechos por foto; área da foto que a equipe precisa olhar (trecho com o dobro do lado).

Comparação simples: o mesmo número de trechos, com os mesmos tamanhos, sorteados dentro do isolador que o modelo encontrou.

Intervalos de 95% por reamostragem de grupos (2.000 vezes).

## Quanto a separação distribuída engana

Um quarto modelo, igual em tudo, treina com os arquivos de treino distribuídos e é avaliado nos 144 arquivos de validação distribuídos. Os mesmos 144 arquivos são avaliados pelos modelos separados por grupo. A diferença de AP50 dos defeitos é o tamanho do engano.

## Regra de decisão

- Serve como triagem se o limite inferior do intervalo da medida principal passar de 60% e também do limite superior do sorteio.
- Entre 40% e 60%: ajuda a ordenar as fotos, não dispensa a revisão completa.
- Abaixo de 40%: não serve.

## Limites conhecidos antes do teste

Quase todas as fotos têm defeito. Não dá para medir alarme falso em linha saudável, que é a maior parte de uma inspeção real. As fotos vêm de fora do Brasil, em close e com resolução reduzida (640 × 360). Um piloto com fotos da própria rede é obrigatório antes de usar.
