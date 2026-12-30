"""Rodar com: pytest lorcana"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import laboratorio as m
J = json.loads((m.AQUI / "dados" / "laboratorio.json").read_text())


def test_listas_tem_60_cartas_e_no_maximo_4_copias():
    for d in J["decks"]: assert sum(c["q"] for c in d["cartas"]) == 60 and max(c["q"] for c in d["cartas"]) <= 4 and all(c["preco"] is not None for c in d["cartas"])


def test_matriz_e_espelhada():
    P = np.array(J["matriz"]); assert np.allclose(P + P.T, 1, atol=2e-4) and np.allclose(np.diag(P), 0.5) and (np.array(J["n"]) == np.array(J["n"]).T).all()


def test_campos_somam_um_e_vitoria_sai_da_matriz():
    P = np.array(J["matriz"])
    for k, v in J["campo"].items():
        assert abs(sum(v) - 1) < 1e-3
        for q, d in enumerate(J["decks"]): assert abs(P[q] @ np.array(v) - d["ev"][k][0]) < 1e-3 and d["ev"][k][1] < d["ev"][k][0] < d["ev"][k][2]


def test_forca_recupera_ordem_conhecida():
    f = np.array([0.4, 0.0, -0.4]); N = np.full((3, 3), 20000.0); np.fill_diagonal(N, 0); V = N / (1 + np.exp(-(f[:, None] - f[None]))); assert np.allclose(m.forcas(N, V), f, atol=0.01)


def test_melhor_de_3(): assert m.melhor_de_3(0.5) == 0.5 and abs(m.melhor_de_3(0.6) - 0.648) < 1e-9


def test_previsao_vence_o_cara_ou_coroa():
    v = J["validacao"]; assert v["encolhido_200"] < v["so_forca"] < v["meio_a_meio"] and v["erro_medio_pontos"] < v["erro_se_50_50_pontos"] / 2


def test_pagina_mostra_os_dados_gravados():
    h = (m.AQUI / "index.html").read_text(); i = h.index(m.MARCA) + len(m.MARCA); assert json.loads(h[i : h.index("</script>", i)]) == J
