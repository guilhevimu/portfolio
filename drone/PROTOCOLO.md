# Protocolo

Gravado antes de rodar o detector em qualquer imagem.

**Pergunta.** Dá para contar veículos em foto de drone com um modelo pronto e aberto, sem treinar nada, e quanto trabalho manual isso poupa?

**Dados.** VisDrone2019-DET, partição de validação: 548 fotos anotadas à mão. Veículos = carro, van, caminhão e ônibus. Regiões que a anotação manda ignorar ficam fora da conta, nas duas pontas.

**Modelo.** YOLOX-s (Apache 2.0), treinado em fotos comuns (COCO), sem ajuste para drone. Classes usadas: carro, ônibus e caminhão, somadas.

**Divisão.** Por local de filmagem (prefixo do nome), para que o mesmo lugar não apareça dos dois lados. Metade dos locais para escolher, metade para testar, semente 2026.

**Candidatos.** Foto inteira reduzida a 640 px; recortes de 640 px com 20% de sobreposição; recortes de 416 px com 20% de sobreposição, ampliados para 640.
O limiar de confiança de cada um (0,10 a 0,60) é o que dá menor erro absoluto de contagem somado sobre o total, nos locais de escolha. O melhor candidato vai ao teste, junto com a foto inteira como comparação.

**Medidas no teste.** Erro absoluto de contagem sobre o total de veículos; viés da soma; parcela de fotos com erro de até 10%; precisão e revocação com IoU de 0,5; tempo por foto. Intervalos de 95% por reamostragem de locais.

**Referência externa.** O DNIT pede erro abaixo de 5% por faixa em contagem automática de rodovia. Aqui é foto parada, então serve só como régua de exigência.
