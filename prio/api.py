"""API do PRIO.  uvicorn api:app

POST /rodadas              manda a carteira (ou o endereço dela em s3:// ou oci://) e recebe o número da rodada
GET  /rodadas/{id}         situação e plano
GET  /rodadas/{id}/ordem.csv
POST /pontes               copia um objeto entre AWS e OCI e confere o SHA-256
GET  /saude
"""
import csv, hashlib, hmac, io, json, os, threading, uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Annotated, Optional
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
import nuvem, plano

MAX_OBRAS, MAX_FILA, MAX_GUARDADAS = 600, 20, 500


class Obra(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1, max_length=40)
    nome: str = Field(max_length=120)
    familia: str = ""
    regional: str
    subestacao: str = ""
    custo: float = Field(gt=0, allow_inf_nan=False)
    valor_mes: float = Field(ge=0, allow_inf_nan=False)
    duracao: int = Field(ge=1, le=36)
    equipes: int = Field(ge=0)
    desligamento: bool = False
    exposta: bool = False
    prazo: Optional[int] = Field(None, ge=1, le=36)
    motivo_prazo: Optional[str] = None
    depende_de: Optional[str] = None
    alternativa: Optional[str] = None
    inicio_fixo: Optional[int] = Field(None, ge=0, le=35)


class Carteira(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(max_length=120)
    simulada: bool = False
    meses: int = Field(ge=1, le=36)
    horizonte_valor: int = Field(ge=1, le=120)
    orcamento: list[Annotated[float, Field(ge=0, allow_inf_nan=False)]]
    equipes: dict[str, list[Annotated[int, Field(ge=0)]]]
    chuva: dict[str, list[int]] = {}
    obras: list[Obra] = Field(min_length=1, max_length=MAX_OBRAS)

    @model_validator(mode="after")
    def coerente(self):
        ids = [o.id for o in self.obras]
        por = {o.id: o for o in self.obras}
        if len(set(ids)) < len(ids):
            raise ValueError("há obras com o mesmo id")
        if len(self.orcamento) != self.meses or any(len(v) != self.meses for v in self.equipes.values()):
            raise ValueError("orçamento e equipes precisam de um valor por mês")
        if self.horizonte_valor < self.meses:
            raise ValueError("horizonte_valor menor que o período")
        for o in self.obras:
            if o.regional not in self.equipes:
                raise ValueError(f"{o.id}: regional sem equipe informada")
            if o.depende_de and o.depende_de not in por:
                raise ValueError(f"{o.id}: depende de obra que não existe")
            if o.prazo and o.prazo > self.meses:
                raise ValueError(f"{o.id}: prazo depois do fim do período")
            if o.inicio_fixo is not None and o.inicio_fixo + o.duracao > self.meses:
                raise ValueError(f"{o.id}: obra em andamento passa do período")
            visto, k = set(), o.id
            while k:
                if k in visto:
                    raise ValueError(f"{o.id}: dependência em círculo")
                visto.add(k)
                k = por[k].depende_de
        return self


class Pedido(BaseModel):
    model_config = ConfigDict(extra="forbid")
    carteira: Optional[Carteira] = None
    origem: Optional[str] = None
    destino: Optional[str] = None
    semente: int = Field(0, ge=0, le=2**31 - 1)

    @model_validator(mode="after")
    def um_ou_outro(self):
        if (self.carteira is None) == (self.origem is None):
            raise ValueError("mande a carteira ou a origem, uma das duas")
        return self


class Ponte(BaseModel):
    origem: str
    destino: str


def chave(x_chave: Annotated[str, Header()] = ""):
    certa = os.environ.get("PRIO_CHAVE", "")
    if not certa:
        raise HTTPException(503, "defina PRIO_CHAVE no servidor")
    if not hmac.compare_digest(x_chave.encode(), certa.encode()):
        raise HTTPException(401, "chave inválida")


app = FastAPI(title="PRIO", version="1.0", description="Ordena obras com algoritmo genético e regras de negócio.")
RODADAS, REPETIDAS, TRAVA = {}, {}, threading.Lock()
FILA = ThreadPoolExecutor(1)


def _executar(rid, p: Pedido):
    r = RODADAS[rid]
    r["situacao"] = "rodando"
    try:
        c = p.carteira or Carteira.model_validate_json(nuvem.ler(p.origem))
        s = plano.priorizar(c.model_dump(), p.semente)
        if s["violacoes"]:
            raise ValueError("o plano quebrou uma regra e foi recusado")
        if p.destino:
            s["gravado_em"] = p.destino
            r["sha256_plano"] = nuvem.gravar(p.destino, json.dumps(s, ensure_ascii=False).encode())
        r.update(situacao="pronta", plano=s)
    except ValidationError as e:
        r.update(situacao="erro", erro="; ".join(x["msg"] for x in e.errors()[:5]))
    except (ValueError, nuvem.ErroNuvem) as e:
        r.update(situacao="erro", erro=str(e))
    except Exception:
        r.update(situacao="erro", erro="falha interna")
        raise


@app.get("/saude")
def saude():
    return {"ok": True}


@app.post("/rodadas", status_code=202, dependencies=[Depends(chave)])
def criar(p: Pedido, idempotency_key: Annotated[Optional[str], Header(max_length=100)] = None):
    corpo = hashlib.sha256(p.model_dump_json().encode()).hexdigest()
    try:
        for e in (p.origem, p.destino):
            if e:
                nuvem.separar(e)
    except nuvem.ErroNuvem as e:
        raise HTTPException(422, str(e))
    with TRAVA:
        if idempotency_key in REPETIDAS and idempotency_key:
            rid, antes = REPETIDAS[idempotency_key]
            if antes != corpo:
                raise HTTPException(409, "mesma Idempotency-Key com outro pedido")
            return dict(id=rid, situacao=RODADAS[rid]["situacao"])
        if sum(r["situacao"] in ("na fila", "rodando") for r in RODADAS.values()) >= MAX_FILA:
            raise HTTPException(429, "fila cheia, tente mais tarde")
        rid = uuid.uuid4().hex
        RODADAS[rid] = dict(id=rid, situacao="na fila")
        if idempotency_key:
            REPETIDAS[idempotency_key] = (rid, corpo)
        for velho in [k for k, r in RODADAS.items() if r["situacao"] in ("pronta", "erro")][: max(0, len(RODADAS) - MAX_GUARDADAS)]:
            del RODADAS[velho]
            for k in [k for k, v in REPETIDAS.items() if v[0] == velho]:
                del REPETIDAS[k]
    FILA.submit(_executar, rid, p)
    return dict(id=rid, situacao="na fila")


def _pega(rid):
    if rid not in RODADAS:
        raise HTTPException(404, "rodada não encontrada")
    return RODADAS[rid]


@app.get("/rodadas/{rid}", dependencies=[Depends(chave)])
def ver(rid: str):
    return _pega(rid)


@app.get("/rodadas/{rid}/ordem.csv", dependencies=[Depends(chave)])
def ordem(rid: str):
    r = _pega(rid)
    if r["situacao"] != "pronta":
        raise HTTPException(409, f"rodada {r['situacao']}")
    b = io.StringIO()
    w = csv.DictWriter(b, list(r["plano"]["ordem"][0]) if r["plano"]["ordem"] else ["posicao"])
    w.writeheader()
    for l in r["plano"]["ordem"]:  # texto que começa como fórmula vira texto comum na planilha
        w.writerow({k: "'" + v if isinstance(v, str) and v[:1] in "=+-@\t\r" else v for k, v in l.items()})
    return Response(b.getvalue(), media_type="text/csv; charset=utf-8")


@app.post("/pontes", dependencies=[Depends(chave)])
def ponte(p: Ponte):
    try:
        return nuvem.copiar(p.origem, p.destino)
    except nuvem.ErroNuvem as e:
        raise HTTPException(422, str(e))
