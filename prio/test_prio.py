import json, os, socket, subprocess, sys, threading, time
from pathlib import Path
import numpy as np
import pytest

os.environ.setdefault("PRIO_CHAVE", "chave-de-teste")
import carteira, conferir, exato, motor, plano

AQUI = Path(__file__).parent
RAPIDO = dict(populacao=6, geracoes=2, busca_inicial=400, livres=25, segundos_filho=0.5)


def ids(c, ini):
    return {o["id"]: int(s) for o, s in zip(c["obras"], ini) if s >= 0}


def test_carteira_repete_com_a_mesma_semente():
    assert carteira.gerar(9) == carteira.gerar(9) != carteira.gerar(10)


@pytest.mark.parametrize("s", range(11, 17))
def test_todo_plano_respeita_as_regras(s):
    c = carteira.gerar(s, 60)
    d = motor.matriz(c)
    g = motor.genetico(d, s, RAPIDO, fracao=exato.resolver(d, 10, True)["fracao"])
    assert conferir.violacoes(c, ids(c, g["inicio"])) == []
    assert conferir.valor(c, ids(c, g["inicio"])) == pytest.approx(g["valor"])
    simples = [v for v in conferir.violacoes(c, ids(c, motor.simples(d)[0])) if v[0] != "prazo"]
    assert simples == []


def test_conferidor_pega_cada_regra():
    o = lambda i, **k: dict(id=i, nome="x", regional="R", subestacao="S", custo=10.0, valor_mes=1.0, duracao=2, equipes=1, desligamento=False,
                            exposta=False, prazo=None, depende_de=None, alternativa=None, inicio_fixo=None) | k
    base = lambda *ob, orc=100, eq=9: dict(meses=6, horizonte_valor=12, orcamento=[orc] * 6, equipes={"R": [eq] * 6}, chuva={"R": [3]}, obras=list(ob))
    tipos = lambda c, i: {v[0] for v in conferir.violacoes(c, i)}
    assert tipos(base(o("a")), {"a": 0}) == set()
    assert tipos(base(o("a"), orc=4), {"a": 0}) == {"orçamento"}
    assert tipos(base(o("a", equipes=3), eq=2), {"a": 0}) == {"equipe"}
    assert tipos(base(o("a", exposta=True)), {"a": 2}) == {"chuva"}
    assert tipos(base(o("a", prazo=3)), {"a": 2}) == {"prazo"}
    assert tipos(base(o("a", prazo=3)), {}) == {"prazo"}
    assert tipos(base(o("a", inicio_fixo=0)), {"a": 1}) == {"em andamento"}
    assert tipos(base(o("a"), o("b", depende_de="a")), {"a": 0, "b": 1}) == {"dependência"}
    assert tipos(base(o("a"), o("b", depende_de="a")), {"b": 1}) == {"dependência"}
    assert tipos(base(o("a", alternativa="z"), o("b", alternativa="z")), {"a": 0, "b": 3}) == {"alternativa"}
    assert tipos(base(o("a", desligamento=True), o("b", desligamento=True)), {"a": 0, "b": 1}) == {"desligamento"}
    assert tipos(base(o("a")), {"a": 5}) == {"fora do ano"}


def test_exato_bate_com_forca_bruta():
    """Carteira mínima em que dá para testar todos os planos possíveis."""
    import itertools
    for s in range(3):
        c = carteira.gerar(s, 60)
        c["obras"] = [o for o in c["obras"] if not o["depende_de"] and not o["alternativa"]][:5]
        c["meses"], c["horizonte_valor"] = 4, 8
        for o in c["obras"]:
            o.update(prazo=None, inicio_fixo=None, duracao=min(o["duracao"], 2))
        soma = sum(o["custo"] for o in c["obras"])
        c["orcamento"], c["equipes"] = [soma * 0.35] * 4, {g: [2] * 4 for g in c["equipes"]}
        melhor = 0
        for p in itertools.product(range(-1, 4), repeat=5):
            i = {o["id"]: k for o, k in zip(c["obras"], p) if k >= 0}
            if not conferir.violacoes(c, i):
                melhor = max(melhor, conferir.valor(c, i))
        d = motor.matriz(c)
        e = exato.resolver(d, 10)
        assert e["valor"] == pytest.approx(melhor) and exato.resolver(d, 10, True)["teto"] >= melhor - 1e-6
        g = motor.genetico(d, 0, RAPIDO | dict(livres=5), fracao=None)
        assert g["valor"] == pytest.approx(melhor)


def test_navegador_e_python_dao_o_mesmo_plano_simples(tmp_path):
    cs = [carteira.gerar(s, 80) for s in range(5)]
    (tmp_path / "c.json").write_text(json.dumps(cs))
    js = """const M=require(process.argv[1]),C=JSON.parse(require('fs').readFileSync(process.argv[2]));
    console.log(JSON.stringify(C.map(c=>{const d=M.matriz(c);let u;for(const r of M.genetico(d,1,{populacao:4,geracoes:3,filhos:2,busca_inicial:200,busca_passos:200,parada:9}))u=r;
    return {simples:[...M.simples(d).ini],ini:[...u.ini],v:M.violacoes(c,u.ini),valor:M.valor(c,u.ini)}})))"""
    r = json.loads(subprocess.run(["node", "-e", js, str(AQUI / "motor.js"), str(tmp_path / "c.json")], capture_output=True, text=True, check=True).stdout)
    for c, x in zip(cs, r):
        assert x["simples"] == motor.simples(motor.matriz(c))[0].tolist()
        py = [list(v) for v in conferir.violacoes(c, ids(c, x["ini"]))]
        assert sorted(v[:2] for v in x["v"]) == sorted(v[:2] for v in py)  # os dois conferidores concordam
        assert [v for v in py if v[0] != "prazo"] == []  # com 3 gerações, o prazo apertado ainda pode escapar
        assert x["valor"] == pytest.approx(conferir.valor(c, ids(c, x["ini"])))


# ------------------------------------------------------------- nuvem e API, contra dois emuladores
def porta():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def nuvens():
    ps, ends = [], {}
    for n in ("AWS_S3_ENDPOINT", "OCI_ENDPOINT"):  # um servidor para cada lado, sem nada em comum
        p = porta()
        ps.append(subprocess.Popen([sys.executable, "-m", "moto.server", "-p", str(p)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        ends[n] = f"http://127.0.0.1:{p}"
        for _ in range(100):
            try:
                socket.create_connection(("127.0.0.1", p), 0.2).close()
                break
            except OSError:
                time.sleep(0.2)
    os.environ.update(ends, AWS_ACCESS_KEY_ID="teste", AWS_SECRET_ACCESS_KEY="teste", AWS_DEFAULT_REGION="us-east-1", OCI_CHAVE="teste", OCI_SEGREDO="teste",
                      OCI_REGIAO="us-east-1", PRIO_BALDES="s3://prio-aws,oci://erp-oci")
    import nuvem
    nuvem.cliente("s3").create_bucket(Bucket="prio-aws")
    nuvem.cliente("oci").create_bucket(Bucket="erp-oci")
    yield nuvem
    for p in ps:
        p.terminate()


def test_ponte_confere_e_nao_repete(nuvens):
    nuvens.gravar("oci://erp-oci/a.json", b'{"x":1}')
    r = nuvens.copiar("oci://erp-oci/a.json", "s3://prio-aws/a.json")
    assert r["gravou"] and nuvens.ler("s3://prio-aws/a.json") == b'{"x":1}'
    assert not nuvens.copiar("oci://erp-oci/a.json", "s3://prio-aws/a.json")["gravou"]
    with pytest.raises(Exception):  # os dois lados são servidores diferentes
        nuvens.cliente("s3").get_object(Bucket="erp-oci", Key="a.json")


def test_ponte_recusa_conteudo_trocado_e_balde_estranho(nuvens):
    nuvens.cliente("oci").put_object(Bucket="erp-oci", Key="ruim", Body=b"trocado", Metadata={"sha256": "0" * 64})
    with pytest.raises(nuvens.ErroNuvem, match="SHA-256"):
        nuvens.ler("oci://erp-oci/ruim")
    for e in ("s3://outro-balde/x", "http://prio-aws/x", "s3://prio-aws/../x", "s3://prio-aws/"):
        with pytest.raises(nuvens.ErroNuvem):
            nuvens.separar(e)


def test_endereco_real_da_oci(monkeypatch):
    import nuvem
    monkeypatch.delenv("OCI_ENDPOINT", raising=False)
    monkeypatch.setenv("OCI_NAMESPACE", "meuespaco")
    monkeypatch.setenv("OCI_REGIAO", "sa-saopaulo-1")
    monkeypatch.setenv("OCI_CHAVE", "a")
    monkeypatch.setenv("OCI_SEGREDO", "b")
    u = nuvem.cliente("oci").generate_presigned_url("get_object", Params=dict(Bucket="b1", Key="k"))
    assert u.startswith("https://meuespaco.compat.objectstorage.sa-saopaulo-1.oraclecloud.com/b1/k?")


@pytest.fixture
def web(nuvens, monkeypatch):
    from fastapi.testclient import TestClient
    import api
    monkeypatch.setitem(motor.CFG, "genetico", {**motor.CFG["genetico"], **RAPIDO})
    return TestClient(api.app, headers={"X-Chave": "chave-de-teste"})


def espera(web, rid):
    for _ in range(300):
        r = web.get(f"/rodadas/{rid}").json()
        if r["situacao"] in ("pronta", "erro"):
            return r
        time.sleep(0.2)
    raise TimeoutError


def test_api_le_da_oci_e_grava_na_aws(web, nuvens):
    c = carteira.gerar(21, 60)
    nuvens.gravar("oci://erp-oci/carteira.json", json.dumps(c).encode())
    r = web.post("/rodadas", json=dict(origem="oci://erp-oci/carteira.json", destino="s3://prio-aws/plano.json"), headers={"Idempotency-Key": "k1"})
    assert r.status_code == 202
    r2 = web.post("/rodadas", json=dict(origem="oci://erp-oci/carteira.json", destino="s3://prio-aws/plano.json"), headers={"Idempotency-Key": "k1"})
    assert r2.json()["id"] == r.json()["id"]
    assert web.post("/rodadas", json=dict(origem="oci://erp-oci/outra.json"), headers={"Idempotency-Key": "k1"}).status_code == 409
    f = espera(web, r.json()["id"])
    assert f["situacao"] == "pronta", f
    p = json.loads(nuvens.ler("s3://prio-aws/plano.json"))
    assert p["violacoes"] == [] and p["prejuizo_evitado"] <= p["teto"] + 0.1 and p["prejuizo_evitado"] >= p["planilha"]["prejuizo_evitado"]
    assert len(p["ordem"]) + len(p["fora"]) == 60 and all(x["motivo"] for x in p["fora"])
    linhas = web.get(f"/rodadas/{f['id']}/ordem.csv").text.strip().splitlines()
    assert len(linhas) == 1 + len(p["ordem"]) and linhas[0].startswith("posicao,id")


def test_api_recusa_o_que_nao_deve_entrar(web):
    c = carteira.gerar(22, 60)
    assert web.post("/rodadas", json=dict(carteira=c), headers={"X-Chave": "errada"}).status_code == 401
    assert web.post("/rodadas", json={}).status_code == 422
    assert web.post("/rodadas", json=dict(origem="s3://balde-alheio/x")).status_code == 422
    ruim = json.loads(json.dumps(c))
    ruim["obras"][0]["depende_de"] = ruim["obras"][0]["id"]
    assert "círculo" in web.post("/rodadas", json=dict(carteira=ruim)).text
    ruim["obras"][0]["depende_de"], ruim["obras"][0]["custo"] = None, -1
    assert web.post("/rodadas", json=dict(carteira=ruim)).status_code == 422
    assert web.get("/rodadas/nao-existe").status_code == 404


def test_api_diz_quando_nao_ha_plano(web):
    c = carteira.gerar(23, 60)
    c["orcamento"] = [1.0] * 12
    r = espera(web, web.post("/rodadas", json=dict(carteira=c)).json()["id"])
    assert r["situacao"] == "erro" and "nenhum plano atende" in r["erro"]
