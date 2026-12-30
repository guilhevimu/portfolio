"""Rodar com: pytest vendas"""
import json, sys
from pathlib import Path
import numpy as np
import pytest
sys.path.insert(0, str(Path(__file__).parent))
import modelo as m


@pytest.fixture(scope="module")
def d(): return m.dados()


def test_dado_integro(d):
    assert len(d) == 64000 and d.segment.value_counts().to_dict() == {"Womens E-Mail": 21387, "Mens E-Mail": 21307, "No E-Mail": 21306}


def test_divisao_fixa_e_equilibrada(d):
    t = m.dividir(d); assert (t == m.dividir(d)).all() and t.sum() == 31999
    for a in range(3): assert abs(t[d.a == a].mean() - 0.5) < 1e-3


def test_ganho_da_oferta_unica_e_a_diferenca_de_medias(d):
    a, y = d.a.to_numpy(), d.spend.to_numpy(); z = m.pontos(np.full(len(d), 1), a, y, 0.1)
    assert np.isclose(z.mean(), y[a == 1].mean() - y[a == 0].mean() - 0.1)


def test_nao_enviar_vale_zero(d):
    assert np.allclose(m.pontos(np.zeros(len(d), int), d.a.to_numpy(), d.spend.to_numpy(), 0.5).mean(), 0)


def test_estimador_recupera_efeito_conhecido():
    rng = np.random.default_rng(1); n = 300000; a = rng.integers(0, 3, n); x = rng.random(n) < 0.5
    y = 1 + 2.0 * ((a == 1) & x) + 1.0 * ((a == 2) & ~x) + rng.normal(0, 1, n); pi = np.where(x, 1, 2)
    assert abs(m.pontos(pi, a, y, 0.25).mean() - 1.25) < 0.03


def test_politica_respeita_o_custo():
    tau = np.array([[0.5, 0.2], [0.1, 0.4]]); assert m.politica(tau, 0.3).tolist() == [1, 2] and m.politica(tau, 0.45).tolist() == [1, 0]


def test_pagina_mostra_os_numeros_gravados():
    h = (m.AQUI / "index.html").read_text(); i = h.index(m.MARCA) + len(m.MARCA); assert json.loads(h[i : h.index("</script>", i)]) == json.loads((m.AQUI / "dados" / "painel.json").read_text())
