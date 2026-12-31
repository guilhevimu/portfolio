import collections, json, subprocess
import numpy as np
import pytest
import dados, modelo
from medidas import ap50, casar, iou, reamostrar

SEP = json.loads((dados.AQUI / "dados/separacao.json").read_text())


def test_nenhuma_cena_dos_dois_lados():
    parte = collections.defaultdict(set)
    for b, p in SEP["parte"].items():
        parte[SEP["grupo"][b]].add(p)
    assert all(len(p) == 1 for p in parte.values())
    for a, b, _ in SEP["pares_mesma_cena"]:
        assert SEP["parte"][a] == SEP["parte"][b]
    for p, g in enumerate(SEP["interno"]):  # o conjunto que escolhe o corte sai do treino, nunca do teste
        assert all(parte[x] != {p} for x in g)


def test_separacao_se_refaz():
    bases = sorted(SEP["grupo"])
    g = dados.agrupar(bases, SEP["pares_mesma_cena"])
    assert g == SEP["grupo"] and len(set(g.values())) == SEP["grupos"]
    parte, interno = dados.partir(g)
    assert parte == SEP["parte"] and interno == SEP["interno"]
    assert max(collections.Counter(parte.values()).values()) - min(collections.Counter(parte.values()).values()) <= 2


def test_auditoria_conta_copias():
    i = lambda p, a: dict(parte=p, base=dados.nome_base(a)[0])
    r = dados.auditoria([i("train", "10.jpg"), i("test", "10h.jpg"), i("val", "10d.jpg"), i("test", "11.jpg"), i("val", "12v.jpg")])
    assert r["originais"] == 3 and r["teste_com_copia_no_treino"] == 1 and r["validacao_com_copia_no_treino"] == 1
    a = SEP["auditoria"]
    assert a["arquivos"] == 1600 and a["originais"] == 400 and a["teste_com_copia_no_treino"] == a["por_parte"]["test"] == 160


@pytest.mark.parametrize("v", ["", "h", "v", "d"])
def test_espelhar_ida_e_volta(v):
    c = np.array([[10.0, 20, 50, 90], [0, 0, 640, 360]])
    e = dados.espelhar_caixas(c, v)
    assert (e[:, 2] > e[:, 0]).all() and (e[:, 3] > e[:, 1]).all()
    assert np.allclose(dados.espelhar_caixas(e, v), c)


def test_casar_e_um_para_um():
    alvo = np.array([[0, 0, 10, 10], [20, 0, 30, 10.0]])
    assert iou(alvo[:1], [[5, 0, 15, 10]])[0, 0] == pytest.approx(1 / 3)
    assert casar(np.array([[0, 0, 10, 10], [1, 0, 10, 10], [20, 0, 30, 9.0]]), alvo, 0.5).tolist() == [0, -1, 1]
    assert casar(np.zeros((0, 4)), alvo, 0.5).tolist() == []


def test_ap50_em_casos_conhecidos():
    a = np.array([[0, 0, 10, 10.0]])
    longe = np.array([[50, 50, 60, 60.0]])
    assert ap50([(a, [0.9], a)]) == 1
    assert ap50([(longe, [0.9], a)]) == 0
    assert ap50([(np.vstack([longe, a]), [0.9, 0.8], a)]) == pytest.approx(0.5)
    assert ap50([(a, [0.9], a), (np.zeros((0, 4)), [], a)]) == pytest.approx(0.5)


def test_reamostragem_por_grupo_e_mais_larga():
    x = np.repeat([0.0, 1.0], 50)
    f = lambda w: (w * x).sum() / w.sum()
    junto, solto = reamostrar(np.repeat(range(10), 10), f, 500), reamostrar(range(100), f, 500)
    assert junto[1] - junto[0] > solto[1] - solto[0]


def test_navegador_le_a_saida_igual_ao_python(tmp_path):
    r = np.random.default_rng(0)
    s = np.concatenate([r.uniform(50, 500, (400, 2)), r.uniform(8, 90, (400, 2)), r.random((400, 4))], 1).astype(np.float32)
    s.tofile(tmp_path / "s.bin")
    js = "const S=require(process.argv[1]),b=require('fs').readFileSync(process.argv[2]);const f=new Float32Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.length));console.log(JSON.stringify(S.ler(f,0.5)))"
    o = json.loads(subprocess.run(["node", "-e", js, str(dados.AQUI / "detector.js"), str(tmp_path / "s.bin")], capture_output=True, text=True, check=True).stdout)
    p = modelo.ler_saida(s, 0.5)
    for k in ("isolador", "defeito"):
        assert len(o[k]) == len(p[k]["nota"])
        assert np.allclose([x["s"] for x in o[k]], p[k]["nota"], atol=1e-5) and np.allclose([x["c"] for x in o[k]], p[k]["caixas"], atol=1e-2)
        assert [x["t"] for x in o[k]] == p[k]["tipo"].tolist()


def test_resultado_e_coerente():
    a = dados.AQUI / "dados/resultado.json"
    if not a.exists():
        pytest.skip("modelos ainda em treino")
    r = json.loads(a.read_text())
    assert r["fotos"] == 400 and r["achados"]["ic"][0] <= r["achados"]["valor"] <= r["achados"]["ic"][1]
    assert all(x <= y + 1e-9 for x, y in zip(r["curva"], r["curva"][1:]))
