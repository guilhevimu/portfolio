<img src="../capas/prio.svg" width="100%" alt="PRIO: algoritmo genético que ordena obras e evita 13% mais prejuízo que a planilha, em 30 carteiras simuladas.">

# PRIO: a ordem certa das obras

Uma distribuidora de energia tem mais obras do que dinheiro e equipe. O PRIO decide a ordem, mês a mês, para evitar o máximo de prejuízo sem quebrar regra. A página [`index.html`](index.html) mostra o cronograma evoluindo ao vivo quando você muda orçamento e equipes.

## O que se ganha

| Medida, em 30 carteiras simuladas de 120 obras | Resultado |
|---|---|
| Prejuízo evitado a mais que a planilha | **13,2%** (intervalo de 95%: 11,8% a 14,8%) |
| Distância até o melhor plano possível | 0,84%. A planilha fica a 12,3% |
| Regras quebradas | nenhuma |
| Carteiras em que a planilha perdeu prazo legal | 3 de 30 |
| Tempo por plano | 1 minuto |

A planilha é a regra simples e boa: benefício sobre custo, com os mesmos limites.

**A programação inteira sozinha empatou** (0,76% do teto, no mesmo minuto), em todos os tamanhos testados, de 60 a 600 obras. Com estas oito regras, ela é mais simples de manter. O algoritmo genético se justifica quando alguma regra não vira equação, e isso não foi medido aqui.

**As carteiras são simuladas.** Nenhum dado, regra ou número veio de empresa. O ganho em reais depende da sua carteira.

## Regras

1. Orçamento de cada mês
2. Equipes de cada regional
3. Prazo legal ou de segurança
4. Dependência entre obras
5. Soluções alternativas para o mesmo problema
6. Um desligamento por vez em cada subestação
7. Obra exposta fora dos meses de chuva
8. Obra em andamento não muda

`conferir.py` checa as oito sem usar nada do algoritmo. A API recusa plano que falhar.

## Como funciona

Cada indivíduo é um plano pronto. Metade da primeira geração parte da planilha e metade da solução relaxada. No cruzamento, o que os dois pais têm em comum fica; onde discordam, uma programação inteira pequena acha a melhor combinação. O teto vem da relaxação linear e acompanha todo plano: a resposta diz quanto ainda dá para melhorar.

## Rodar

```bash
pip install -r requirements.txt
PRIO_CHAVE=troque-esta-chave uvicorn api:app
```

```bash
python -c "import json,carteira;print(json.dumps({'carteira':carteira.gerar(1)}))" > pedido.json
curl -H "X-Chave: troque-esta-chave" -H "Content-Type: application/json" -d @pedido.json localhost:8000/rodadas
curl -H "X-Chave: troque-esta-chave" localhost:8000/rodadas/ID
curl -H "X-Chave: troque-esta-chave" localhost:8000/rodadas/ID/ordem.csv
```

A resposta traz a ordem, o gasto por mês, a distância até o teto e o motivo de cada obra que ficou de fora. A documentação interativa fica em `/docs`.

## AWS e OCI

As duas nuvens oferecem armazenamento com a interface S3. `nuvem.py` usa um cliente só para as duas, com endereços `s3://balde/chave` e `oci://balde/chave`, confere o SHA-256 na leitura e na cópia e só aceita baldes da lista `PRIO_BALDES`.

```bash
export PRIO_BALDES="oci://obras,s3://prio-planos"
export OCI_NAMESPACE=... OCI_REGIAO=sa-saopaulo-1   # e OCI_CHAVE / OCI_SEGREDO, de uma Customer Secret Key
python nuvem.py oci://obras/carteira.json s3://prio-planos/carteira.json
```

Na AWS, use o papel da máquina em vez de chave fixa. Guarde os segredos no cofre da nuvem, nunca no repositório.

**Situação:** testado de ponta a ponta contra dois emuladores separados, um por nuvem, e em contêiner a cada mudança. Não foi implantado em conta real. As rodadas ficam na memória do processo. Para produção, falta trocar por fila e banco.

## Refazer

| Arquivo | O que faz |
|---|---|
| [`PROTOCOLO.md`](PROTOCOLO.md) | Pergunta, regras e critério, gravados antes do teste |
| `carteira.py` | Gera as carteiras simuladas |
| `motor.py`, `exato.py` | Algoritmo genético, planilha e programação inteira |
| `experimento.py` | O teste inteiro. `python experimento.py 6` leva cerca de 20 minutos |
| `motor.js` | Versão leve para o navegador, conferida contra a de Python |
| `test_prio.py` | 16 testes: regras, força bruta, nuvem e API |

O limite é de tempo, então outra máquina pode dar planos um pouco diferentes. Os números acima estão em [`dados/resultado.json`](dados/resultado.json).
