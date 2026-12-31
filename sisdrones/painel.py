"""Leva resultado, cenas e detector para dentro da página. As cenas saem por regra, não por escolha."""
import json, re
import cv2
import numpy as np
import dados

ORT = "1.31.1"
CENAS = 8


def trocar(h, a, b, novo):
    i = h.index(a) + len(a)
    return h[:i] + novo + h[h.index(b, i):]


def pct(x, c=0):
    return f"{x * 100:.{c}f}%".replace(".", ",")


def cenas(G, sep):
    """Fotos da parte 0 com 2 ou mais defeitos, em ordem da parte encontrada: oito quantis igualmente espaçados."""
    c = []
    for b, g in G.items():
        if sep["parte"][b] == 0 and len(g["alvo"]) >= 2:
            c.append((sum(k >= 0 for k in g["casou"]) / len(g["alvo"]), b))
    c.sort()
    esc = [c[int(q * (len(c) - 1))][1] for q in np.linspace(0.06, 0.94, CENAS)]
    return [esc[i] for i in (5, 2, 7, 0, 4, 6, 1, 3)]  # só a ordem na tela, para misturar acerto e erro


def principal():
    R = json.loads((dados.AQUI / "dados/resultado.json").read_text())
    C = json.loads((dados.AQUI / "dados/concordancia.json").read_text())
    sep = json.loads((dados.AQUI / "dados/separacao.json").read_text())
    G = json.loads((dados.BRUTO / "previsoes.json").read_text())
    web = dados.AQUI / "web"
    web.mkdir(exist_ok=True)
    for f in web.glob("*.jpg"):
        f.unlink()
    L = []
    for b in cenas(G, sep):
        g = G[b]
        im = cv2.imread(g["img"])
        v = g["versao"]  # a foto vai na posição original; as previsões foram feitas nela como está no arquivo
        cv2.imwrite(str(web / f"{b}.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 84])
        L.append(dict(f=b, w=im.shape[1], d=[dict(c=c, s=s, t=t) for c, s, t in zip(g["todas"], g["todas_nota"], g["todas_tipo"])],
                      a=[dict(c=c, t=t) for c, t in zip(g["alvo"], g["alvo_tipo"])]))
    # uma foto do teste distribuído e as três versões dela que estão no treino
    por = {}
    for i in dados.ler():
        por.setdefault(i["base"], []).append(i)
    b = next(b for b, v in sorted(por.items(), key=lambda x: x[0]) if len(b) == 6 and sorted(i["parte"] for i in v) == ["test", "train", "train", "train"])
    fe = []
    for i in sorted(por[b], key=lambda i: i["parte"] != "test"):
        im = cv2.resize(cv2.imread(i["img"]), (640, 360), interpolation=cv2.INTER_AREA)
        cv2.imwrite(str(web / f"copia-{i['versao'] or 'o'}.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 80])
        fe.append(dict(f=f"copia-{i['versao'] or 'o'}", p="teste" if i["parte"] == "test" else "treino"))
    a, s, e, n = R["achados"], R["sorteio"], R["engano"], R["trechos_por_foto"]["valor"]
    n_ = f"{n:.1f}".replace(".", ",")
    passou = a["ic"][0] > 0.6 and a["ic"][0] > s["ic"][1]
    titulo = f"{pct(a['valor'])} dos defeitos, olhando {pct(R['area']['valor'])} da foto"
    dif = e["distribuida"] - e["por_grupo"]
    d = dict(
        r=R, cenas=L, humano=C["iou30"]["valor"], titulo=titulo,
        numeros=[[pct(a["valor"]), f"dos {R['defeitos']} defeitos marcados foram apontados, com {n_} trechos por foto. Faixa de {pct(a['ic'][0])} a {pct(a['ic'][1])}"],
                 [f"{a['valor'] / s['valor']:.0f} vezes", f"o que se acha olhando a mesma quantidade de trechos sorteados no isolador, que é {pct(s['valor'])}"],
                 [pct(R["area"]["valor"]), "da foto é o que o especialista precisa examinar, já com folga em volta de cada trecho"]],
        engano=dict(texto=f"Este conjunto público tem 1.600 arquivos, mas são 400 fotos em quatro versões espelhadas. As 160 do teste têm, todas, uma cópia no treino. Refiz a separação sem repetir cena e medi o tamanho do engano.",
                    fotos=fe, barras=[dict(t="Acerto com a separação distribuída", v=e["distribuida"]), dict(t="Acerto sem repetir cena", v=e["por_grupo"])],
                    nota=f"AP50 dos defeitos nos mesmos {e['arquivos']} arquivos de validação, com o mesmo modelo e o mesmo treino. Diferença de {dif * 100:.0f} pontos, com faixa de {e['diferenca_ic'][0] * 100:.0f} a {e['diferenca_ic'][1] * 100:.0f}. "
                         "Vale para a cópia distribuída pela Supervisely. O artigo original não informa como separou as versões."),
        curva_texto=f"O especialista decide quantos trechos vai olhar. Com 5 por foto, em toda foto, o programa acha {pct(R['curva'][4])}. Com 10, {pct(R['curva'][9])}.",
        curva_nota=f"Parte dos defeitos encontrados, em %. A linha tracejada mostra quanto uma marcação humana repete a outra na mesma foto. Por tipo, com o corte do teste: {pct(R['quebra']['valor'])} das quebras e {pct(R['descarga']['valor'])} das marcas de descarga.",
        limites=["Quase todas as fotos do teste têm defeito. Em linha saudável, o número de alarmes falsos ainda não foi medido.",
                 f"De cada 10 trechos apontados, {round(R['certos']['valor'] * 10)} tinham defeito marcado. Os outros gastam tempo do especialista.",
                 "As fotos são de fora do Brasil, em close, com 640 × 360 pixels. Foto maior ou mais distante muda o resultado.",
                 f"Ele procura dois tipos de defeito em isolador. Não vê corrosão, cabo, cruzeta nem ninho.",
                 "Em " + ("nenhuma" if R["fotos_com_todos"] == 0 else pct(1 - R["fotos_com_todos"])) + " das fotos, ao menos um defeito passou. O programa ordena o trabalho e não substitui a inspeção.",
                 "Antes de usar, faça um piloto com fotos da sua rede, marcadas por duas pessoas, incluindo trechos sem defeito."])
    p = dados.AQUI / "index.html"
    h = p.read_text(encoding="utf-8")
    h = trocar(h, "<script>/*DETECTOR*/", "</script>", "\n" + (dados.AQUI / "detector.js").read_text(encoding="utf-8"))
    h = trocar(h, '<script id="dados" type="application/json">', "</script>", json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"))
    h = re.sub(r"onnxruntime-web@[^/]+/", f"onnxruntime-web@{ORT}/", h)
    p.write_text(h, encoding="utf-8")
    print(titulo, "| passou na regra:", passou, "| engano:", round(dif, 3), "| cenas:", [c["f"] for c in L])


if __name__ == "__main__":
    principal()
