<img src="../capas/vendas.svg" width="100%" alt="Vendas: mais 852 dólares a cada 1.000 clientes contatados, medidos por sorteio.">

# Venda a mais: quanto uma campanha rendeu de verdade

**A cada 1.000 clientes contatados, a loja vendeu US$ 852 a mais em duas semanas** (intervalo de 95%: US$ 458 a US$ 1.279). Sem o e-mail, esses clientes teriam gasto US$ 625; com ele, gastaram US$ 1.477. Quem olha só o total credita à campanha 42% de vendas que aconteceriam de qualquer jeito.

[Página com a calculadora de retorno](https://guilhevimu.github.io/portfolio/vendas/) · [Protocolo](PROTOCOLO.md) · [Resultado completo](dados/teste.json)

## Para que serve

- **Marketing:** saber quanto de cada campanha é venda nova.
- **Financeiro:** achar o custo máximo por contato antes de a campanha dar prejuízo.
- **Dados:** um modelo de avaliação de política de contato por dinheiro, pronto para trocar pelo seu experimento.

## O que deu e o que não deu

| Pergunta | Resposta no teste (31.999 clientes) |
|---|---|
| A campanha vende a mais? | Sim. US$ 0,85 por cliente [0,46; 1,28] |
| Escolher a oferta por perfil vende mais que mandar a mesma para todos? | Não ficou provado. Diferença de US$ 0,08 [−0,09; 0,24] |
| E se o contato for caro? | Com custo igual a US$ 0,60 de venda, contatar 54% da base rendeu US$ 0,39 [0,10; 0,71]; contatar todos, US$ 0,25 [−0,17; 0,69]. A diferença entre as duas também não ficou provada |

O modelo escolhido foi o mais simples, uma tabela por perfil de compra. Regressão linear, regressão logística e árvores ficaram atrás no desenvolvimento.

## Refazer

```
pip install -r requirements.txt
python modelo.py desenvolvimento   # escolhe modelo e oferta, só com metade dos clientes
python modelo.py teste             # mede na outra metade
python modelo.py painel            # atualiza a página
pytest
```

| Parte | Onde |
|---|---|
| Regra gravada antes | `PROTOCOLO.md` |
| Dado e conferência | `modelo.py`, `dados()` |
| Modelos candidatos | `efeitos()` |
| Decisão com custo | `politica()` |
| Avaliação em dinheiro | `pontos()`, `intervalo()` |
| Entrega | `index.html` |
| Testes | `test_modelo.py`, rodados a cada mudança |

## Limites

Uma loja de roupas dos Estados Unidos, em 2008, com duas semanas de compras. Não mede cansaço da base, descadastro nem devolução. A calculadora supõe que a sua base reaja igual; o número da sua loja só sai com um grupo de controle sorteado.

## Fonte

Kevin Hillstrom, *MineThatData E-Mail Analytics and Data Mining Challenge*, 2008. O arquivo não é redistribuído aqui: o programa baixa de um [espelho público](https://github.com/W-Tran/uplift-modelling) e confere o SHA-256.
