import json, random, subprocess, sys
from pathlib import Path
import numpy as np
import pytest
import portao, simular

AQUI = Path(__file__).parent


def grava(p, notas, critico=()):
    p.write_text("".join(json.dumps(dict(caso=f"c{i}", nota=n, critico=i in critico)) + "\n" for i, n in enumerate(notas)))
    return str(p)


def test_limites_batem_com_as_tabelas_classicas():
    assert portao.limites(1)[0] == pytest.approx(1.645, abs=0.002)
    assert portao.limites(5, 0.5)[0] == pytest.approx(2.122, abs=0.003)   # Pocock, 5 olhadas, 5% de um lado
    assert portao.limites(5, 0.0)[-1] == pytest.approx(1.751, abs=0.003)  # O'Brien-Fleming


def test_erro_total_fica_em_5_por_cento_na_borda():
    """Dados inventados com piora exatamente igual à margem: o portão pode errar até 5%, mesmo olhando 20 vezes."""
    r = np.random.default_rng(3)
    d = r.choice([-1, 0, 1], (20000, 1000), p=[0.175, 0.70, 0.125]).astype(np.int8)
    dec, _ = simular.sequencial(d, 0.05, 50, 1000)
    assert 0.03 < (dec == 1).mean() < 0.055


def test_olhar_toda_hora_sem_corrigir_erra_muito_mais():
    r = np.random.default_rng(4)
    d = r.choice([-1, 0, 1], (4000, 1000), p=[0.175, 0.70, 0.125]).astype(np.int8)
    sem = np.zeros(4000, bool)
    for n in range(50, 1001, 50):
        sem |= simular.sequencial(d, 0.05, n, n)[0] == 1
    assert sem.mean() > 0.15


def test_ferramenta_e_simulacao_decidem_igual():
    r = np.random.default_rng(5)
    for p in ((0.1, 0.8, 0.1), (0.2, 0.7, 0.1), (0.05, 0.75, 0.2)):
        D = r.choice([-1, 0, 1], (15, 1000), p=p).astype(np.int8)
        dec, n = simular.sequencial(D, 0.05, 50, 1000)
        for d, a, b in zip(D, dec, n):
            x = portao.decidir(d.tolist())
            assert (x["decisao"], x["n"]) == ({1: "liberar", -1: "barrar", 0: "faltam casos"}[a], b)


def test_codigos_de_saida(tmp_path):
    r = random.Random(1)
    base = [int(r.random() < 0.7) for _ in range(800)]
    a = grava(tmp_path / "a", base)
    roda = lambda n, *x, **k: subprocess.run([sys.executable, str(AQUI / "portao.py"), a, grava(tmp_path / "b", n, **k), *x], capture_output=True, text=True)
    assert roda(base).returncode == 0
    pior = [int(b and r.random() < 0.7) for b in base]
    x = roda(pior)
    assert x.returncode == 1 and "barrar" in x.stdout
    assert subprocess.run([sys.executable, str(AQUI / "portao.py"), grava(tmp_path / "c", base[:10]), grava(tmp_path / "d", base[:10])]).returncode == 2
    (tmp_path / "ruim").write_text("nada\n")
    assert subprocess.run([sys.executable, str(AQUI / "portao.py"), a, str(tmp_path / "ruim")], capture_output=True).returncode == 3


def test_uma_falha_critica_barra_mesmo_com_nota_melhor(tmp_path):
    a = portao.ler(grava(tmp_path / "a", [0, 1] * 400, critico=[1]))
    b = portao.ler(grava(tmp_path / "b", [1, 0] + [1, 1] * 399, critico=[1]))
    r = portao.comparar(a, b)
    assert r["decisao"] == "barrar" and r["criticos_falhos"] == ["c1"]
    del b["c1"]
    assert portao.comparar(a, b)["criticos_sumidos"] == ["c1"] and portao.comparar(a, b)["decisao"] == "barrar"


def test_repeticoes_viram_media_por_caso(tmp_path):
    p = tmp_path / "x"
    p.write_text('{"caso":"a","nota":1}\n{"caso":"a","nota":0}\n')
    assert portao.ler(str(p))["a"]["notas"] == [1, 0]


def test_navegador_decide_igual(tmp_path):
    r = random.Random(7)
    casos = []
    for q in (0.5, 0.75, 0.9):
        a = [int(r.random() < 0.6) for _ in range(900)]
        casos.append([(int(r.random() < 0.7) if r.random() > q else x) - x for x in a])
    f = tmp_path / "c.json"
    f.write_text(json.dumps(casos))
    js = "const P=require(process.argv[1]),C=JSON.parse(require('fs').readFileSync(process.argv[2]));console.log(JSON.stringify(C.map(d=>P.decidir(d,{}))))"
    o = json.loads(subprocess.run(["node", "-e", js, str(AQUI / "portao.js"), str(f)], capture_output=True, text=True, check=True).stdout)
    for d, x in zip(casos, o):
        y = portao.decidir(d)
        assert (x["decisao"], x["n"]) == (y["decisao"], y["n"])
        assert x["trilha"][-1]["baixo"] == pytest.approx(y["trilha"][-1]["baixo"], abs=1e-6)
