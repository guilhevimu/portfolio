"""Rodar com: pytest drone. Não baixa as fotos."""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import contar as c


def test_cortes_cobrem_a_foto_inteira():
    for tam in (300, 416, 540, 765, 1360, 1920):
        for lado in (416, 640):
            x = c.cortes(tam, lado); assert x[0] == 0 and x[-1] + lado >= tam and all(b - a <= lado * 0.8 + 1 for a, b in zip(x, x[1:]))


def test_unir_tira_repetida_e_mantem_vizinha():
    D = np.array([[0, 0, 100, 50, 0.9], [4, 2, 100, 50, 0.6], [10, 5, 30, 30, 0.5], [150, 0, 100, 50, 0.8]], float)
    assert c.unir(D)[:, 0].tolist() == [0, 150] and len(c.unir(np.zeros((0, 5)))) == 0


def test_casar_e_um_para_um():
    V = np.array([[0, 0, 10, 10], [20, 0, 10, 10]], float); D = np.array([[0, 0, 10, 10, 0.9], [1, 0, 10, 10, 0.8], [50, 50, 10, 10, 0.7]], float); assert c.casar(V, D) == 1


def test_regiao_ignorada():
    assert c.dentro(np.array([[0, 0, 10, 10], [100, 100, 10, 10]], float), np.array([[0, 0, 20, 20]], float)).tolist() == [True, False]


def test_medidas():
    m = c.medidas(np.array([[10, 8, 7, 1.0], [10, 12, 9, 3.0]])); assert np.isclose(m["erro"], 0.2) and np.isclose(m["vies"], 0) and np.isclose(m["precisao"], 0.8)


def test_locais_nao_se_misturam():
    J = json.loads((c.DADOS / "teste.json").read_text()); E = json.loads((c.DADOS / "escolha.json").read_text()); n = list(J["por_foto"][J["escolhido"]])
    assert len(n) == J["fotos"] == 278 and len({c.local(x) for x in n}) == J["locais"] == 38 and J["fotos"] + E["fotos"] == 548


def test_resumo_bate_com_as_fotos_e_com_a_pagina():
    J = json.loads((c.DADOS / "teste.json").read_text())
    for m, o in J["modos"].items():
        X = np.array(list(J["por_foto"][m].values())); assert X[:, 0].sum() == o["veiculos"] and X[:, 1].sum() == o["contados"] and np.isclose(np.abs(X[:, 1] - X[:, 0]).sum() / X[:, 0].sum(), o["erro"][0])
    h = (c.AQUI / "index.html").read_text(); i = h.index(c.MARCA) + len(c.MARCA); assert json.loads(h[i : h.index("</script>", i)])["modos"] == J["modos"]
