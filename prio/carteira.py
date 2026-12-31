"""Gera carteiras simuladas de obras. Nada aqui veio de empresa."""
import json
import numpy as np
import exato, motor

REGIONAIS = ["Litoral", "Agreste", "Brejo", "Cariri", "Sertão"]
# mês 0 = janeiro. Meses de chuva inventados por regional, só para a regra existir.
CHUVA = {"Litoral": [4, 5, 6], "Agreste": [4, 5, 6], "Brejo": [4, 5, 6], "Cariri": [1, 2, 3], "Sertão": [1, 2, 3]}
TIPOS = {
    # nome: (família, custo mediano R$ mil, benefício mensal por real, duração, equipes, desliga, exposta)
    "Subestação nova": ("expansão", 4200, 0.030, (4, 6), (2, 3), 0.9, 0),
    "Alimentador novo": ("expansão", 1500, 0.036, (2, 4), (1, 3), 0.6, 1),
    "Ligação de alimentadores": ("melhoria", 420, 0.060, (1, 2), (1, 2), 0.7, 1),
    "Religador automático": ("melhoria", 110, 0.085, (1, 1), (1, 1), 0.3, 0),
    "Troca de condutor": ("renovação", 780, 0.044, (2, 3), (1, 2), 0.8, 1),
    "Rede protegida": ("melhoria", 640, 0.048, (1, 3), (1, 2), 0.6, 1),
    "Troca de transformador": ("renovação", 1900, 0.034, (1, 2), (1, 2), 1.0, 0),
    "Troca de postes": ("renovação", 260, 0.040, (1, 2), (1, 2), 0.2, 1),
}
PESO = [4, 12, 18, 20, 14, 14, 6, 12]


def gerar(semente, n=120, meses=12):
    r = np.random.default_rng(semente)
    nomes = list(TIPOS)
    obras = []
    for i in range(n):
        t = nomes[r.choice(len(nomes), p=np.array(PESO) / sum(PESO))]
        fam, med, taxa, dur, eq, desl, exp = TIPOS[t]
        reg = REGIONAIS[r.choice(5, p=[0.3, 0.2, 0.15, 0.15, 0.2])]
        custo = float(np.round(med * np.exp(r.normal(0, 0.45)), 0))
        obras.append(dict(
            id=f"OB-{i + 1:03d}", nome=t, familia=fam, regional=reg,
            subestacao=f"{reg[:3].upper()}-{r.integers(1, max(4, n // 30) + 1)}", custo=custo,
            valor_mes=float(np.round(custo * taxa * np.exp(r.normal(0, 0.6)), 1)),
            duracao=int(r.integers(dur[0], dur[1] + 1)), equipes=int(r.integers(eq[0], eq[1] + 1)),
            desligamento=bool(r.random() < desl), exposta=bool(exp and r.random() < 0.7),
            prazo=None, motivo_prazo=None, depende_de=None, alternativa=None, inicio_fixo=None))
    livres = list(r.permutation(n))
    for _ in range(round(n * 0.08)):  # prazo legal ou de segurança
        o = obras[livres.pop()]
        o["prazo"] = int(r.integers(max(o["duracao"] + 3, 5), meses + 1))
        o["motivo_prazo"] = str(r.choice(["segurança", "ordem do regulador", "ligação obrigatória"]))
        o["valor_mes"] = round(o["valor_mes"] * 0.5, 1)
        if o["exposta"] and o["prazo"] < 9:
            o["exposta"] = False
    for _ in range(round(n * 0.10)):  # dependência na mesma regional
        a = obras[livres.pop()]
        c = [k for k in livres if obras[k]["regional"] == a["regional"] and obras[k]["depende_de"] is None]
        if c:
            a["depende_de"] = obras[c[int(r.integers(len(c)))]]["id"]
    for k in range(round(n * 0.05)):  # duas soluções para o mesmo problema
        a = obras[livres.pop()]
        c = [k2 for k2 in livres if obras[k2]["regional"] == a["regional"] and obras[k2]["alternativa"] is None]
        if c:
            b = obras[c[int(r.integers(len(c)))]]
            a["alternativa"] = b["alternativa"] = f"ALT-{k + 1}"
    for _ in range(max(1, round(n * 0.02))):  # já começou
        o = obras[livres.pop()]
        o["inicio_fixo"], o["exposta"] = 0, False
        o["alternativa"], o["depende_de"] = None, None
        o["desligamento"] = False
    total = sum(o["custo"] for o in obras)
    base = total * 0.42 / meses
    orc = [round(base * f, 0) for f in (0.7, 0.8, 0.9, 1, 1.05, 1.1, 1.1, 1.1, 1.1, 1.1, 1.05, 1.0)][:meses]
    carga = {g: sum(o["equipes"] * o["duracao"] for o in obras if o["regional"] == g) for g in REGIONAIS}
    eqp = {g: max(4, int(np.ceil(carga[g] * 0.60 / meses))) for g in REGIONAIS}
    # o que já começou e o que tem prazo legal precisa caber: o mês nunca vale menos que 1,5 vez esse compromisso
    fixas = [o for o in obras if o["inicio_fixo"] is not None]
    legal = sum(o["custo"] for o in obras if o["prazo"]) / meses
    for t in range(meses):
        piso = 1.5 * (sum(o["custo"] / o["duracao"] for o in fixas if t < o["duracao"]) + legal)
        orc[t] = max(orc[t], round(piso, 0))
    for o in fixas:
        eqp[o["regional"]] = max(eqp[o["regional"]], sum(x["equipes"] for x in fixas if x["regional"] == o["regional"]) + 3)
    c = dict(nome=f"simulada-{n}-{semente}", simulada=True, meses=meses, horizonte_valor=24, orcamento=orc,
                equipes={g: [eqp[g]] * meses for g in REGIONAIS}, chuva=CHUVA, obras=obras)
    # se os prazos legais não cabem juntos nem em teoria, afrouxa o mais caro por mês até caber
    while not _cabem_os_prazos(c):
        o = max((o for o in obras if o["prazo"]), key=lambda o: o["custo"] / o["duracao"])
        o["prazo"] = o["motivo_prazo"] = None
    return c


def _cabem_os_prazos(c):
    por = {o["id"]: o for o in c["obras"]}
    fica = {o["id"] for o in c["obras"] if o["prazo"] or o["inicio_fixo"] is not None}
    for k in list(fica):
        while por[k]["depende_de"]:
            k = por[k]["depende_de"]
            fica.add(k)
    so = dict(c, obras=[{**o, "valor_mes": 1.0, "prazo": o["prazo"] or c["meses"]} for o in c["obras"] if o["id"] in fica])
    return exato.resolver(motor.matriz(so), 60, folga=1.0)["valor"] is not None


if __name__ == "__main__":
    import sys
    print(json.dumps(gerar(int(sys.argv[1]) if len(sys.argv) > 1 else 1), ensure_ascii=False, indent=1))
