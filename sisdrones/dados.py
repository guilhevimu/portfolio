"""Baixa, confere e separa as fotos sem deixar a mesma cena nos dois lados."""
import collections, hashlib, json, re, tarfile, urllib.request
from pathlib import Path
import cv2
import numpy as np

AQUI = Path(__file__).parent
BRUTO = AQUI / "bruto"
BASE = "https://github.com/supervisely-ecosystem/aerial-power-infrastructure-detection-{}-dataset/releases/download/v0.9.0/{}.tar"
ARQUIVOS = {
    "Train": (BASE.format("train", "Train"), "48c9af9652823d978b7e8cf8d0660498c2178a61acd771c9b80825cad8062f76"),
    "Test": (BASE.format("test", "Test"), "fc59fa291474ddecc56f3c63cd48dffb74f106e4302f80d6534c4f5594e07d27"),
}
CLASSES = ["insulator", "broken", "pollution-flashover"]
NOMES = ["isolador", "quebra", "descarga"]
L, A = 640, 360
SEMENTE, PARTES, INTERNO = 20261230, 3, 0.15
SALTO, PONTOS = 5, 8


def baixar():
    BRUTO.mkdir(exist_ok=True)
    for nome, (url, sha) in ARQUIVOS.items():
        tar = BRUTO / f"{nome}.tar"
        if not tar.exists():
            urllib.request.urlretrieve(url, tar)
        h = hashlib.sha256(tar.read_bytes()).hexdigest()
        if h != sha:
            raise SystemExit(f"{nome}.tar mudou na origem: {h}")
        if not (BRUTO / nome).exists():
            with tarfile.open(tar) as t:
                for m in t.getmembers():
                    m.name = m.name.lstrip("/")
                    t.extract(m, BRUTO / nome, filter="data")


def nome_base(arquivo):
    """'160165h.jpg' -> ('160165', 'h')."""
    m = re.fullmatch(r"(\d+A?)([hvd]?)\.jpg", arquivo)
    return m.group(1), m.group(2)


def espelhar_caixas(cx, versao, l=L, a=A):
    """Leva as caixas (x1,y1,x2,y2) da versão espelhada para a original, e vice-versa."""
    c = np.array(cx, float).reshape(-1, 4).copy()
    if versao in ("h", "d"):
        c[:, [0, 2]] = l - c[:, [2, 0]]
    if versao in ("v", "d"):
        c[:, [1, 3]] = a - c[:, [3, 1]]
    return c


def ler():
    """Todos os arquivos, com parte distribuída, foto original, versão e caixas (só treino e validação têm)."""
    itens = []
    for ann in sorted(BRUTO.glob("T*/*/ann/*.json")):
        j = json.loads(ann.read_text())
        arq = ann.name[:-5]
        b, v = nome_base(arq)
        cx, cl = [], []
        for o in j["objects"]:
            p = np.array(o["points"]["exterior"], float)
            cx.append([*p.min(0), *p.max(0)])
            cl.append(CLASSES.index(o["classTitle"]))
        itens.append(dict(parte=ann.parts[-3], arquivo=arq, base=b, versao=v, img=str(ann.parent.parent / "img" / arq),
                          caixas=np.array(cx, float).reshape(-1, 4), classes=np.array(cl, int)))
    return itens


def pontos(bases, img):
    """Pares de fotos que mostram a mesma cena, por pontos SIFT coerentes."""
    s = cv2.SIFT_create(700, contrastThreshold=0.02)
    P = []
    for b in bases:
        k, d = s.detectAndCompute(cv2.resize(cv2.imread(img[b], 0), (L, A), interpolation=cv2.INTER_AREA), None)
        P.append((np.float32([q.pt for q in k]), np.sqrt(d / (d.sum(1, keepdims=True) + 1e-7)).astype(np.float32)))
    pares = []
    for i in range(len(P)):
        for j in range(i + 1, len(P)):
            q = P[i][1] @ P[j][1].T
            o = np.argpartition(-q, 1, 1)[:, :2]
            v = np.take_along_axis(q, o, 1)
            m = v[:, 0] < v[:, 1]
            v[m], o[m] = v[m][:, ::-1], o[m][:, ::-1]
            d = np.sqrt(np.maximum(2 - 2 * v, 0))
            g = d[:, 0] < 0.75 * d[:, 1]
            if g.sum() < PONTOS:
                continue
            _, mk = cv2.estimateAffinePartial2D(P[i][0][g], P[j][0][o[g, 0]], ransacReprojThreshold=5)
            if mk is not None:
                n = min(int(mk.sum()), len(set(o[g, 0][mk.ravel() > 0])))
                if n >= PONTOS:
                    pares.append([bases[i], bases[j], n])
    return pares


def agrupar(bases, pares):
    pai = {b: b for b in bases}

    def raiz(x):
        while pai[x] != x:
            x = pai[x]
        return x

    for a, b, _ in pares:
        pai[raiz(a)] = raiz(b)
    num = {b: int(re.match(r"\d+", b).group()) for b in bases}
    o = sorted(bases, key=lambda b: (len(str(num[b])), num[b]))
    for a, b in zip(o, o[1:]):
        if len(str(num[a])) == len(str(num[b])) and num[b] - num[a] <= SALTO:
            pai[raiz(a)] = raiz(b)
    return {b: raiz(b) for b in bases}


def partir(grupo, k=PARTES, semente=SEMENTE):
    """Sorteia grupos e os põe na parte com menos fotos. Depois tira o conjunto interno de cada treino."""
    r = np.random.default_rng(semente)
    tam = collections.Counter(grupo.values())
    gs = sorted(tam)
    r.shuffle(gs)
    cheio, parte = [0] * k, {}
    for g in gs:
        p = int(np.argmin(cheio))
        parte[g] = p
        cheio[p] += tam[g]
    interno = []
    for p in range(k):
        cand = [g for g in gs if parte[g] != p]
        r.shuffle(cand)
        alvo, s, n = INTERNO * sum(tam[g] for g in cand), [], 0
        for g in cand:
            if n >= alvo:
                break
            s.append(g)
            n += tam[g]
        interno.append(sorted(s))
    return {b: parte[g] for b, g in grupo.items()}, interno


def originais(itens):
    """Uma entrada por foto original. Se a original não tem marcação, usa a de uma versão espelhada, desvirada."""
    por = collections.defaultdict(list)
    for i in itens:
        por[i["base"]].append(i)
    saida = {}
    for b, v in por.items():
        com = sorted((i for i in v if i["parte"] != "test"), key=lambda i: (i["versao"], i["arquivo"]))
        m = com[0]
        saida[b] = dict(img=m["img"], versao=m["versao"], caixas=espelhar_caixas(m["caixas"], m["versao"]), classes=m["classes"])
    return saida


def auditoria(itens):
    parte = collections.defaultdict(set)
    for i in itens:
        parte[i["base"]].add(i["parte"])
    c = collections.Counter(i["parte"] for i in itens)
    com = lambda p, outras: sum(1 for i in itens if i["parte"] == p and parte[i["base"]] & outras)
    return dict(arquivos=len(itens), originais=len(parte), por_parte=dict(c),
                teste_com_copia_no_treino=com("test", {"train"}),
                teste_com_copia_no_treino_ou_validacao=com("test", {"train", "val"}),
                validacao_com_copia_no_treino=com("val", {"train"}))


def preparar():
    baixar()
    itens = ler()
    img = {}
    for i in itens:
        if i["versao"] == "":
            img[i["base"]] = i["img"]
    bases = sorted(img)
    pares = pontos(bases, img)
    g = agrupar(bases, pares)
    parte, interno = partir(g)
    s = dict(auditoria=auditoria(itens), pares_mesma_cena=pares, grupos=len(set(g.values())), grupo=g, parte=parte, interno=interno)
    (AQUI / "dados/separacao.json").write_text(json.dumps(s, ensure_ascii=False, indent=0) + "\n")
    print(json.dumps(s["auditoria"], ensure_ascii=False), "grupos:", s["grupos"], "partes:", collections.Counter(parte.values()))


if __name__ == "__main__":
    preparar()
