"""Contagem de veículos em foto de drone. python contar.py detectar | escolha | teste | posterior | tempo | painel"""
import gzip, hashlib, json, sys, time, urllib.request, zipfile
from pathlib import Path
import cv2
import numpy as np
import onnxruntime as ort

AQUI = Path(__file__).parent; BRUTO = AQUI / "bruto"; DADOS = AQUI / "dados"
FONTES = {
    "VisDrone-val.zip": ("https://github.com/ultralytics/assets/releases/download/v0.0.0/VisDrone2019-DET-val.zip", "abeea063037e5d20398837deb11084e652402a34ddf4f207bdf541a6f2a35ef9"),
    "yolox_s.onnx": ("https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_s.onnx", "c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063"),
}
SEMENTE, LADO, COCO = 2026, 640, (2, 5, 7)
VEICULOS = {4: "carro", 5: "van", 6: "caminhão", 9: "ônibus"}
MODOS = {"inteira": None, "recorte640": 640, "recorte416": 416}
LIMIARES = np.round(np.arange(0.10, 0.601, 0.05), 2)


def baixar() -> None:
    BRUTO.mkdir(exist_ok=True)
    for nome, (url, sha) in FONTES.items():
        p = BRUTO / nome
        if not p.exists(): urllib.request.urlretrieve(url, p)
        if hashlib.sha256(p.read_bytes()).hexdigest() != sha: raise SystemExit(f"{nome}: arquivo diferente do registrado")
    if not (BRUTO / "VisDrone2019-DET-val").exists(): zipfile.ZipFile(BRUTO / "VisDrone-val.zip").extractall(BRUTO)


def fotos() -> list[Path]:
    return sorted((BRUTO / "VisDrone2019-DET-val" / "images").glob("*.jpg"))


def local(nome: str) -> str:
    return nome.split("_")[0]


def dividir(nomes) -> dict[str, bool]:
    """local -> verdadeiro se for de teste."""
    L = sorted({local(n) for n in nomes}); o = np.random.default_rng(SEMENTE).permutation(len(L)); t = set(o[: len(L) // 2].tolist())
    return {l: i in t for i, l in enumerate(L)}


def verdade(foto: Path):
    """(veículos [x,y,w,h], classes, regiões ignoradas)."""
    V, C, I = [], [], []
    for l in (foto.parent.parent / "annotations" / f"{foto.stem}.txt").read_text().splitlines():
        x, y, w, h, nota, c = [int(v) for v in l.strip().strip(",").split(",")[:6]]
        if c == 0 or nota == 0: I.append((x, y, w, h))
        elif c in VEICULOS: V.append((x, y, w, h)); C.append(c)
    return np.array(V, float).reshape(-1, 4), C, np.array(I, float).reshape(-1, 4)


def dentro(B, I) -> np.ndarray:
    """Centro da caixa em região ignorada."""
    if not len(B) or not len(I): return np.zeros(len(B), bool)
    cx, cy = B[:, 0] + B[:, 2] / 2, B[:, 1] + B[:, 3] / 2
    return ((cx[:, None] >= I[:, 0]) & (cx[:, None] <= I[:, 0] + I[:, 2]) & (cy[:, None] >= I[:, 1]) & (cy[:, None] <= I[:, 1] + I[:, 3])).any(1)


class Detector:
    def __init__(self):
        self.s = ort.InferenceSession(str(BRUTO / "yolox_s.onnx"), providers=["CPUExecutionProvider"]); self.e = self.s.get_inputs()[0].name
        g, p = [], []
        for s in (8, 16, 32):
            n = LADO // s; yy, xx = np.mgrid[:n, :n]; g.append(np.stack([xx, yy], -1).reshape(-1, 2)); p.append(np.full((n * n, 1), s))
        self.g, self.p = np.concatenate(g), np.concatenate(p)

    def ver(self, img, x0=0, y0=0):
        h, w = img.shape[:2]; k = min(LADO / h, LADO / w); q = np.full((LADO, LADO, 3), 114, np.uint8)
        r = cv2.resize(img, (round(w * k), round(h * k)), interpolation=cv2.INTER_LINEAR); q[: r.shape[0], : r.shape[1]] = r
        o = self.s.run(None, {self.e: q.transpose(2, 0, 1)[None].astype(np.float32)})[0][0]
        n = (o[:, 4:5] * o[:, 5:])[:, COCO].max(1); m = n >= LIMIARES[0]; o, n = o[m], n[m]
        c, t = (o[:, :2] + self.g[m]) * self.p[m] / k, np.exp(o[:, 2:4]) * self.p[m] / k
        return np.column_stack([c - t / 2 + (x0, y0), t, n])


def cortes(tam: int, lado: int):
    if tam <= lado: return [0]
    n = int(np.ceil((tam - lado) / (lado * 0.8))) + 1; return np.linspace(0, tam - lado, n).round().astype(int).tolist()


def unir(D):
    """Junta detecções repetidas: supressão por IoU de 0,5 e por caixa quase toda contida em outra."""
    D = D[np.argsort(-D[:, 4], kind="stable")]; fica = []
    while len(D):
        a, D = D[0], D[1:]; fica.append(a)
        if len(D):
            i = np.clip(np.minimum(a[0] + a[2], D[:, 0] + D[:, 2]) - np.maximum(a[0], D[:, 0]), 0, None) * np.clip(np.minimum(a[1] + a[3], D[:, 1] + D[:, 3]) - np.maximum(a[1], D[:, 1]), 0, None)
            A, B = a[2] * a[3], D[:, 2] * D[:, 3]; D = D[(i / (A + B - i) < 0.5) & (i / np.minimum(A, B) < 0.8)]
    return np.array(fica).reshape(-1, 5)


def analisar(det, img, modo):
    lado = MODOS[modo]
    if lado is None: return unir(det.ver(img))
    h, w = img.shape[:2]
    return unir(np.concatenate([det.ver(img[y : y + lado, x : x + lado], x, y) for y in cortes(h, lado) for x in cortes(w, lado)]))


def detectar() -> None:
    baixar(); det = Detector(); F = fotos(); DADOS.mkdir(exist_ok=True)
    for modo in MODOS:
        S = {}; t0 = time.time()
        for f in F:
            img = cv2.imread(str(f)); t = time.perf_counter(); d = analisar(det, img, modo); dt = time.perf_counter() - t
            S[f.stem] = dict(t=round(dt, 4), tam=[img.shape[1], img.shape[0]], d=d.round(3).tolist())
        with gzip.open(DADOS / f"deteccoes_{modo}.json.gz", "wt") as g: json.dump(S, g)
        print(modo, len(S), "fotos", round(time.time() - t0), "s", flush=True)


def casar(V, D) -> int:
    """Acertos com IoU >= 0,5, um para um, por ordem de confiança."""
    if not len(V) or not len(D): return 0
    i = np.clip(np.minimum(V[:, None, 0] + V[:, None, 2], D[None, :, 0] + D[None, :, 2]) - np.maximum(V[:, None, 0], D[None, :, 0]), 0, None) * np.clip(np.minimum(V[:, None, 1] + V[:, None, 3], D[None, :, 1] + D[None, :, 3]) - np.maximum(V[:, None, 1], D[None, :, 1]), 0, None)
    iou = i / ((V[:, 2] * V[:, 3])[:, None] + (D[:, 2] * D[:, 3])[None] - i); livre = np.ones(len(V), bool); n = 0
    for j in range(len(D)):
        c = np.where(livre, iou[:, j], 0); k = c.argmax()
        if c[k] >= 0.5: livre[k] = False; n += 1
    return n


def carregar(modo): return json.load(gzip.open(DADOS / f"deteccoes_{modo}.json.gz", "rt"))


def tabela(modo, limiar, nomes):
    """Por foto: verdadeiro, contado, acertos, tempo."""
    S = carregar(modo); base = BRUTO / "VisDrone2019-DET-val" / "images"; L = []
    for n in nomes:
        V, _, I = verdade(base / f"{n}.jpg"); V = V[~dentro(V, I)]; D = np.array(S[n]["d"]).reshape(-1, 5); D = D[D[:, 4] >= limiar]; D = D[~dentro(D, I)]
        L.append((len(V), len(D), casar(V, D), S[n]["t"]))
    return np.array(L, float)


def medidas(T):
    v, c, a, t = T.T; m = v > 0
    return dict(erro=np.abs(c - v).sum() / v.sum(), vies=c.sum() / v.sum() - 1, ate10=(np.abs(c - v)[m] <= 0.1 * v[m]).mean(), precisao=a.sum() / max(c.sum(), 1), revocacao=a.sum() / v.sum(), segundos=float(np.median(t)))


def escolha() -> None:
    N = [f.stem for f in fotos()]; D = dividir(N); dev = [n for n in N if not D[local(n)]]; R = {}
    for modo in MODOS:
        E = {float(l): medidas(tabela(modo, l, dev)) for l in LIMIARES}; l = min(E, key=lambda k: E[k]["erro"]); R[modo] = dict(limiar=l, **E[l]); print(modo, {k: round(float(v), 3) for k, v in R[modo].items()})
    J = dict(locais=sum(not v for v in D.values()), fotos=len(dev), candidatos=R, escolhido=min(R, key=lambda k: R[k]["erro"]))
    (DADOS / "escolha.json").write_text(json.dumps(J, ensure_ascii=False, indent=1) + "\n"); print(J["escolhido"], J["locais"], J["fotos"])


def teste() -> None:
    E = json.loads((DADOS / "escolha.json").read_text()); N = [f.stem for f in fotos()]; D = dividir(N); te = [n for n in N if D[local(n)]]; loc = np.array([local(n) for n in te]); U = np.unique(loc); rng = np.random.default_rng(SEMENTE)
    J = dict(locais=len(U), fotos=len(te), escolhido=E["escolhido"], modos={}, por_foto={})
    for modo in dict.fromkeys((E["escolhido"], "inteira")):
        T = tabela(modo, E["candidatos"][modo]["limiar"], te); P = [T[loc == u] for u in U]
        B = [medidas(np.concatenate([P[i] for i in rng.integers(0, len(P), len(P))])) for _ in range(2000)]; m = medidas(T)
        J["modos"][modo] = dict(limiar=E["candidatos"][modo]["limiar"], veiculos=int(T[:, 0].sum()), contados=int(T[:, 1].sum()), **{k: [float(m[k]), *np.quantile([b[k] for b in B], [0.025, 0.975]).tolist()] for k in m})
        J["por_foto"][modo] = {n: [int(v) for v in T[i, :3]] for i, n in enumerate(te)}
    (DADOS / "teste.json").write_text(json.dumps(J, ensure_ascii=False) + "\n")
    for k, v in J["modos"].items(): print(k, json.dumps({a: (b if not isinstance(b, list) else [round(x, 3) for x in b]) for a, b in v.items()}))


MARCA = '<script id="dados" type="application/json">'


def casados(V, D):
    """Quais veículos e quais detecções formaram par."""
    a, b = np.zeros(len(V), int), np.zeros(len(D), int)
    for j in range(len(D)):
        L = [k for k in range(len(V)) if not a[k] and casar(V[k : k + 1], D[j : j + 1])]
        if L:
            k = max(L, key=lambda k: _iou(V[k], D[j])); a[k] = b[j] = 1
    return a, b


def _iou(v, d) -> float:
    i = max(0, min(v[0] + v[2], d[0] + d[2]) - max(v[0], d[0])) * max(0, min(v[1] + v[3], d[1] + d[3]) - max(v[1], d[1])); return i / (v[2] * v[3] + d[2] * d[3] - i)


def painel() -> None:
    """Dados da página. As cenas saem por regra, não por escolha: entre as fotos de teste com 30 ou mais veículos, as que ficam nos decis 1, 3, 5, 7 e 9 do erro relativo."""
    J = json.loads((DADOS / "teste.json").read_text()); m = J["escolhido"]; P = J["por_foto"][m]; S = carregar(m); lim = J["modos"][m]["limiar"]; base = BRUTO / "VisDrone2019-DET-val" / "images"
    O = sorted((n for n, p in P.items() if p[0] >= 30), key=lambda n: (abs(P[n][1] - P[n][0]) / P[n][0], n)); cenas = []
    for q in (0.1, 0.3, 0.5, 0.7, 0.9):
        n = O[int(q * (len(O) - 1))]; V, _, I = verdade(base / f"{n}.jpg"); V = V[~dentro(V, I)]; D = np.array(S[n]["d"]).reshape(-1, 5); D = D[D[:, 4] >= lim]; D = D[~dentro(D, I)]; a, b = casados(V, D)
        cenas.append(dict(decil=round(q * 10), foto=n, tam=S[n]["tam"], lado=MODOS[m], v=[[*map(int, x), int(k)] for x, k in zip(V, a)], d=[[*map(round, x[:4]), int(k)] for x, k in zip(D, b)]))
    X = np.array([P[n][:2] for n in P]); r = dict(modos=J["modos"], escolhido=m, fotos=J["fotos"], locais=J["locais"], media=float(X[:, 0].mean()), pontos=X.tolist(), cenas=cenas, tempo=json.loads((DADOS / "tempo.json").read_text()), posterior=json.loads((DADOS / "posterior.json").read_text()))
    p = AQUI / "index.html"; h = p.read_text(); i = h.index(MARCA) + len(MARCA); p.write_text(h[:i] + json.dumps(r, ensure_ascii=False, separators=(",", ":")) + h[h.index("</script>", i):]); print([(c["decil"], c["foto"], len(c["v"]), len(c["d"])) for c in cenas], round(r["media"], 1))


def posterior() -> None:
    """Fora do protocolo, decidido depois de ver o teste: fator de correção do total, calculado só nos locais de escolha, e diferença pareada entre os modos."""
    E = json.loads((DADOS / "escolha.json").read_text()); m = E["escolhido"]; N = [f.stem for f in fotos()]; D = dividir(N); te = [n for n in N if D[local(n)]]; loc = np.array([local(n) for n in te]); U = np.unique(loc); rng = np.random.default_rng(SEMENTE)
    k = 1 / (1 + E["candidatos"][m]["vies"]); A, B = (tabela(x, E["candidatos"][x]["limiar"], te) for x in (m, "inteira")); G = [np.where(loc == u)[0] for u in U]; b, d = [], []
    for _ in range(2000):
        i = np.concatenate([G[j] for j in rng.integers(0, len(G), len(G))]); b.append(A[i, 1].sum() * k / A[i, 0].sum() - 1); d.append(medidas(A[i])["erro"] / medidas(B[i])["erro"] - 1)
    q = lambda v: np.quantile(v, [0.025, 0.975]).tolist(); r = dict(fator=k, vies_corrigido=[A[:, 1].sum() * k / A[:, 0].sum() - 1, *q(b)], erro_corrigido=float(np.abs(A[:, 1] * k - A[:, 0]).sum() / A[:, 0].sum()), reducao_do_erro=[medidas(A)["erro"] / medidas(B)["erro"] - 1, *q(d)])
    (DADOS / "posterior.json").write_text(json.dumps(r, indent=1) + "\n"); print(r)


def tempo() -> None:
    """Segundos por foto, em 30 fotos, com a máquina sem outra tarefa."""
    baixar(); det = Detector(); F = fotos()[::18][:30]; I = [cv2.imread(str(f)) for f in F]; import os; r = {}
    for modo in MODOS:
        t = []
        for i in I: a = time.perf_counter(); analisar(det, i, modo); t.append(time.perf_counter() - a)
        r[modo] = float(np.median(t))
    r["nucleos"] = os.cpu_count(); (DADOS / "tempo.json").write_text(json.dumps(r) + "\n"); print(r)


if __name__ == "__main__":
    {"detectar": detectar, "escolha": escolha, "teste": teste, "posterior": posterior, "tempo": tempo, "painel": painel}[sys.argv[1]]()
