"""Roda os modelos treinados nas fotos que cada um não viu e calcula as medidas do protocolo."""
import json, sys
import cv2
import numpy as np
import dados, modelo
from medidas import ap50, casar, iou, reamostrar

SAIDA = dados.AQUI / "dados"
ALVO_TRECHOS, IOU = 5, 0.3


def prever(nome, imgs):
    import torch
    torch.set_num_threads(2)
    net = modelo.criar(coco=False).eval()
    net.load_state_dict(torch.load(dados.AQUI / f"pesos/{nome}.pth", weights_only=True))
    r = []
    with torch.no_grad():
        for i in range(0, len(imgs), 8):
            q = [modelo.quadro(cv2.imread(f)) for f in imgs[i:i + 8]]
            y = net(torch.from_numpy(np.stack([a.transpose(2, 0, 1) for a, _ in q]).astype(np.float32))).numpy()
            r += [modelo.ler_saida(p, e) for p, (_, e) in zip(y, q)]
    return r


def corte_interno(prev, media=ALVO_TRECHOS):
    """Confiança que dá, em média, `media` trechos por foto."""
    s = np.sort(np.concatenate([p["defeito"]["nota"] for p in prev]))[::-1]
    return float(s[min(len(s) - 1, round(media * len(prev)))])


def sorteio(p, n, r, vezes=20):
    """Os mesmos trechos, com os mesmos tamanhos, em lugares sorteados dentro do isolador achado (peso pela confiança dele)."""
    iso, d = p["isolador"], p["defeito"]
    if n == 0 or len(iso["nota"]) == 0:
        return [np.zeros((0, 4))] * vezes
    m = iso["nota"] >= min(0.3, iso["nota"].max())
    cx, pe = iso["caixas"][m], iso["nota"][m]
    area = (cx[:, 2] - cx[:, 0]) * (cx[:, 3] - cx[:, 1]) * pe
    w, h = (d["caixas"][:n, 2] - d["caixas"][:n, 0]), (d["caixas"][:n, 3] - d["caixas"][:n, 1])
    s = []
    for _ in range(vezes):
        k = r.choice(len(cx), n, p=area / area.sum())
        x = cx[k, 0] + r.random(n) * np.maximum(cx[k, 2] - cx[k, 0] - w, 0)
        y = cx[k, 1] + r.random(n) * np.maximum(cx[k, 3] - cx[k, 1] - h, 0)
        s.append(np.stack([x, y, x + w, y + h], 1))
    return s


def area_unida(c, l=dados.L, a=dados.A, fator=2.0):
    """Parte da foto coberta pelos trechos com o lado multiplicado por `fator`."""
    m = np.zeros((a, l), bool)
    for x1, y1, x2, y2 in c:
        w, h = (x2 - x1) * fator / 2, (y2 - y1) * fator / 2
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        m[max(0, int(cy - h)):int(np.ceil(cy + h)), max(0, int(cx - w)):int(np.ceil(cx + w))] = True
    return float(m.mean())


def principal():
    sep = json.loads((SAIDA / "separacao.json").read_text())
    itens = dados.ler()
    orig = dados.originais(itens)
    bases = sorted(orig)
    linhas, prev_por = [], {}
    cortes = []
    for p in range(dados.PARTES):
        fora = set(sep["interno"][p])
        bi = [b for b in bases if sep["parte"][b] != p and sep["grupo"][b] in fora]
        bt = [b for b in bases if sep["parte"][b] == p]
        assert not {sep["grupo"][b] for b in bt} & {sep["grupo"][b] for b in bases if sep["parte"][b] != p}
        c = corte_interno(prever(str(p), [orig[b]["img"] for b in bi]))
        cortes.append(c)
        for b, q in zip(bt, prever(str(p), [orig[b]["img"] for b in bt])):
            prev_por[b] = (q, c)
    r = np.random.default_rng(3)
    guarda = {}
    for b in bases:
        q, c = prev_por[b]
        o = orig[b]
        alvo_tudo = dados.espelhar_caixas(o["caixas"], o["versao"])
        alvo, tipo = alvo_tudo[o["classes"] > 0], o["classes"][o["classes"] > 0]
        d = q["defeito"]
        n = int((d["nota"] >= c).sum())
        k = casar(d["caixas"][:n], alvo, IOU)
        so = np.mean([(casar(s, alvo, IOU) >= 0).sum() for s in sorteio(q, n, r)]) if n else 0
        linhas.append(dict(b=b, g=sep["grupo"][b], n=n, alvo=len(alvo), achou=int((k >= 0).sum()), tipo=int(sum(tipo[j] == d["tipo"][i] for i, j in enumerate(k) if j >= 0)),
                           sorteio=float(so), area=area_unida(d["caixas"][:n]), porquebra=[int(sum(tipo[j] == t for j in k if j >= 0)) for t in (1, 2)],
                           alvoquebra=[int((tipo == t).sum()) for t in (1, 2)], ordem=[int((casar(d["caixas"][:m], alvo, IOU) >= 0).sum()) for m in range(1, 11)],
                           isolador=[int((casar(q["isolador"]["caixas"][q["isolador"]["nota"] > 0.3], alvo_tudo[o["classes"] == 0], 0.5) >= 0).sum()), int((o["classes"] == 0).sum())]))
        guarda[b] = dict(img=o["img"], versao=o["versao"], n=n, caixas=d["caixas"][:n].round(1).tolist(), nota=d["nota"][:n].round(3).tolist(), tipo=d["tipo"][:n].tolist(),
                         todas=d["caixas"][:10].round(1).tolist(), todas_nota=d["nota"][:10].round(3).tolist(), todas_tipo=d["tipo"][:10].tolist(),
                         isolador=q["isolador"]["caixas"][q["isolador"]["nota"] > 0.3].round(1).tolist(), alvo=alvo.round(1).tolist(), alvo_tipo=tipo.tolist(), casou=k.tolist())
    v = lambda c: np.array([x[c] for x in linhas], float)
    g = [x["g"] for x in linhas]
    razao = lambda a, b: dict(valor=float(a.sum() / b.sum()), ic=reamostrar(g, lambda w: (w * a).sum() / max((w * b).sum(), 1e-9)))
    um = np.ones(len(linhas))
    ordem = np.array([x["ordem"] for x in linhas], float)
    fotos = lambda t: [(prev_por[b][0]["defeito"]["caixas"][prev_por[b][0]["defeito"]["tipo"] == t], prev_por[b][0]["defeito"]["nota"][prev_por[b][0]["defeito"]["tipo"] == t],
                        dados.espelhar_caixas(orig[b]["caixas"], orig[b]["versao"])[orig[b]["classes"] == t]) for b in bases]
    todos = [(prev_por[b][0]["defeito"]["caixas"], prev_por[b][0]["defeito"]["nota"], dados.espelhar_caixas(orig[b]["caixas"], orig[b]["versao"])[orig[b]["classes"] > 0]) for b in bases]
    pq, aq = np.array([x["porquebra"] for x in linhas], float), np.array([x["alvoquebra"] for x in linhas], float)
    s = dict(fotos=len(bases), defeitos=int(v("alvo").sum()), cortes=cortes, achados=razao(v("achou"), v("alvo")), sorteio=razao(v("sorteio"), v("alvo")),
             trechos_por_foto=razao(v("n"), um), certos=razao(v("achou"), v("n")), tipo_certo=float(v("tipo").sum() / v("achou").sum()), area=razao(v("area"), um),
             quebra=razao(pq[:, 0], aq[:, 0]), descarga=razao(pq[:, 1], aq[:, 1]), curva=(ordem.sum(0) / v("alvo").sum()).tolist(),
             fotos_com_algum=float(np.mean([x["achou"] > 0 for x in linhas if x["alvo"]])), fotos_com_todos=float(np.mean([x["achou"] == x["alvo"] for x in linhas if x["alvo"]])),
             ap50=dict(quebra=ap50(fotos(1)), descarga=ap50(fotos(2)), defeito=ap50(todos)), isolador=float(sum(x["isolador"][0] for x in linhas) / sum(x["isolador"][1] for x in linhas)))
    # o engano da separação distribuída, nos mesmos 144 arquivos
    val = [i for i in itens if i["parte"] == "val"]
    pv = prever("distribuido", [i["img"] for i in val])
    ph = [None] * len(val)
    for p in range(dados.PARTES):
        ix = [k for k, i in enumerate(val) if sep["parte"][i["base"]] == p]
        for k, q in zip(ix, prever(str(p), [val[k]["img"] for k in ix])):
            ph[k] = q
    def conta(P, w=None, t=None):
        f = []
        for k, (q, i) in enumerate(zip(P, val)):
            m = slice(None) if t is None else q["defeito"]["tipo"] == t
            a = i["caixas"][i["classes"] > 0] if t is None else i["caixas"][i["classes"] == t]
            f += [(q["defeito"]["caixas"][m], q["defeito"]["nota"][m], a)] * (1 if w is None else int(w[k]))
        return ap50(f)
    gv = [sep["grupo"][i["base"]] for i in val]
    s["engano"] = dict(arquivos=len(val), distribuida=conta(pv), por_grupo=conta(ph), diferenca_ic=reamostrar(gv, lambda w: conta(pv, w) - conta(ph, w), 500),
                       por_tipo={n: [conta(pv, t=t), conta(ph, t=t)] for t, n in ((1, "quebra"), (2, "descarga"))})
    (SAIDA / "resultado.json").write_text(json.dumps(s, indent=1) + "\n")
    (dados.AQUI / "bruto/previsoes.json").write_text(json.dumps(guarda))
    print(json.dumps(s, indent=1))


if __name__ == "__main__":
    principal()
