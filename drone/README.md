<img src="../capas/drone.svg" width="100%" alt="Contagem aérea: mil fotos de drone contadas em 38 minutos.">

# Contagem aérea: veículos em foto de drone

**Mil fotos contadas em 38 minutos, em computador comum.** À mão, a 2 segundos por veículo, seriam 18 horas. No teste, o programa contou 8.070 veículos onde pessoas contaram 9.217, 12% abaixo. Serve para estimar volume; contagem exata por foto ainda pede conferência.

[Página com a varredura e a calculadora](https://guilhevimu.github.io/portfolio/drone/) · [Protocolo](PROTOCOLO.md) · [Resultado completo](dados/teste.json)

## Para que serve

- **Trânsito e obras:** ter o volume aproximado de uma região sem montar equipe de contagem.
- **Pátio e estacionamento:** acompanhar ocupação ao longo do dia.
- **Dados:** uma base aberta para comparar com o seu detector, com regra de avaliação pronta.

## Resultado no teste: 278 fotos, 38 locais

| | Foto inteira | Em recortes de 416 px |
|---|---|---|
| Erro de contagem sobre o total | 37% [30; 45] | **24% [20; 28]** |
| Diferença no total | −29% [−40; −17] | **−12% [−20; −3]** |
| Veículos encontrados | 48% | **66%** |
| Marcações que batem com um veículo anotado | 68% | **75%** |
| Fotos com erro de até 10% | 21% | **29%** |
| Tempo por foto, 2 núcleos | 0,2 s | 2,3 s |

Entre colchetes, intervalos de 95% por reamostragem de locais. Só cortar a foto já reduz o erro em 36% [24; 44], sem treinar nada.

**Fora do protocolo.** Depois de ver o teste, calculei um fator de correção usando só os locais de escolha (1,105). Com ele, a diferença no total fica em −3% [−12; 7]. O erro por foto não melhora.

## Refazer

```
pip install -r requirements.txt
python contar.py detectar    # baixa e confere os arquivos; cerca de 35 minutos sem placa de vídeo
python contar.py escolha     # modo e limiar, só nos locais de escolha
python contar.py teste       # mede nos outros locais
python contar.py posterior && python contar.py tempo && python contar.py painel
pytest
```

| Parte | Onde |
|---|---|
| Regra gravada antes | `PROTOCOLO.md` |
| Arquivos e conferência | `baixar()`, `verdade()` |
| Detecção e recortes | `Detector`, `cortes()`, `unir()` |
| Avaliação | `casar()`, `medidas()`, `escolha()`, `teste()` |
| Entrega | `index.html` |
| Testes | `test_contar.py` |

## Limites

Fotos paradas de cidades da China. Não mede fluxo, velocidade nem placa. O erro se concentra nas cenas cheias: as 64 fotos com 50 veículos ou mais somam 56% dele e saem 25% abaixo; nas outras 214, o total quase bate (−0,1%), com erro foto a foto de 21%. Treinar com fotos de drone é o próximo passo natural e exige placa de vídeo.

## Fontes e licenças

- **VisDrone2019-DET**, equipe AISKYEYE, Universidade de Tianjin. Uso não comercial. As fotos não são redistribuídas; a página desenha apenas caixas.
- **YOLOX-s**, Megvii, licença Apache 2.0.
