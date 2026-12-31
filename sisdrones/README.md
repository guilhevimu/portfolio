<img src="../capas/sisdrones.svg" width="100%" alt="SisDrones: acha 75% dos defeitos marcados em isoladores olhando 4% da foto.">

# SisDrones: onde olhar primeiro na rede elétrica

Procura quebra e marca de descarga em isoladores fotografados por drone e entrega os trechos mais suspeitos, em ordem. A página [`index.html`](index.html) roda o detector no navegador: a foto não sai do aparelho.

## O que se ganha

| Medida, em 400 fotos que o modelo não viu | Resultado |
|---|---|
| Defeitos encontrados, com 5,5 trechos por foto | **75%** (intervalo de 95%: 72% a 79%) |
| Mesmo número de trechos sorteados no isolador | 6% |
| Parte da foto que o especialista examina | 4% |
| Trechos apontados que tinham defeito marcado | 30% |
| Uma pessoa repetindo a marcação de outra | 93% |

**Serve como triagem**, pelo critério gravado antes do treino. Por tipo: 82% das quebras e 72% das marcas de descarga.

## O achado que vale para quem usa este conjunto

Os 1.600 arquivos públicos são 400 fotos em quatro versões espelhadas. Na separação distribuída, **as 160 fotos de teste têm, todas, uma cópia no treino**. Treinei o mesmo modelo dos dois jeitos e medi nos mesmos 144 arquivos:

| Separação | AP50 dos defeitos |
|---|---|
| Distribuída, com cópias | 68,7% |
| Sem repetir cena | 52,2% |

São 17 pontos de ilusão (faixa de 11 a 22). Isso vale para a cópia distribuída pela Supervisely. O artigo original não informa como separou as versões. [`dados/separacao.json`](dados/separacao.json) traz a separação limpa, pronta para usar.

## Limites

- Quase todas as fotos têm defeito. Alarme falso em linha saudável ainda não foi medido.
- Fotos de fora do Brasil, em close, com 640 × 360 pixels.
- Só isolador, só dois tipos de defeito.
- Não substitui a inspeção. Antes de usar, faça um piloto com fotos da sua rede.

O conjunto [InsPLAD](https://github.com/andreluizbvs/InsPLAD), de linhas brasileiras, é o próximo passo natural. Ele fica fora do GitHub e não foi usado aqui.

## Refazer

```bash
pip install -r requirements.txt
python dados.py                      # baixa, confere o hash e separa sem repetir cena
python concordancia.py               # quanto uma marcação humana repete a outra
python treinar.py 0 1 2 distribuido  # quatro treinos, cerca de meia hora cada em dois processadores
python avaliar.py && python exportar.py && python painel.py
```

O [protocolo](PROTOCOLO.md) foi gravado antes do treino.

## Créditos

Fotos: Insulator-Defect Detection, de Zheng, Wu, Zhang, Wang e Xu ([Sensors 2022, 22, 8801](https://doi.org/10.3390/s22228801)), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.pt-br). A página mostra oito fotos do conjunto com as caixas do detector por cima. Detector: [YOLOX](https://github.com/Megvii-BaseDetection/YOLOX), da Megvii, Apache 2.0.
