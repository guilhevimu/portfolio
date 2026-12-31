"""YOLOX-tiny: código e pesos oficiais (Apache-2.0), baixados e conferidos."""
import hashlib, sys, tarfile, urllib.request, warnings
from pathlib import Path
import cv2
import numpy as np

warnings.filterwarnings("ignore")
AQUI = Path(__file__).parent
BRUTO = AQUI / "bruto"
COD = ("https://github.com/Megvii-BaseDetection/YOLOX/archive/refs/tags/0.3.0.tar.gz", "yolox-0.3.0.tgz",
       "972ddb9cb13d508fac3738e814449327cec29bc55fbd8a125c67d9080edfc02d")
PESOS = ("https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_tiny.pth", "yolox_tiny.pth",
         "9de513de589ac98bb92d3bca53b5af7b9acfa9b0bacb831f7999d0f7afaee8f0")
LARG, ALT = 640, 384


def _pega(url, nome, sha):
    BRUTO.mkdir(exist_ok=True)
    d = BRUTO / nome
    if not d.exists():
        urllib.request.urlretrieve(url, d)
    if hashlib.sha256(d.read_bytes()).hexdigest() != sha:
        raise SystemExit(f"{nome} mudou na origem")
    return d


def criar(classes=3, coco=True):
    import torch
    t = _pega(*COD)
    if not (BRUTO / "YOLOX-0.3.0").exists():
        with tarfile.open(t) as z:
            z.extractall(BRUTO, filter="data")
    if str(BRUTO / "YOLOX-0.3.0") not in sys.path:
        sys.path.insert(0, str(BRUTO / "YOLOX-0.3.0"))
    from yolox.models import YOLOPAFPN, YOLOX, YOLOXHead
    net = YOLOX(YOLOPAFPN(0.33, 0.375), YOLOXHead(classes, 0.375))
    for m in net.modules():
        if isinstance(m, torch.nn.BatchNorm2d):
            m.eps, m.momentum = 1e-3, 0.03
    net.head.initialize_biases(1e-2)
    if coco:
        st = torch.load(_pega(*PESOS), map_location="cpu", weights_only=True)["model"]
        meu = net.state_dict()
        net.load_state_dict({k: v for k, v in st.items() if k in meu and v.shape == meu[k].shape}, strict=False)
    return net


def quadro(im):
    """Encaixa a foto em 640 x 384 sem deformar. Devolve o quadro e a escala."""
    e = min(LARG / im.shape[1], ALT / im.shape[0])
    q = np.full((ALT, LARG, 3), 114, np.uint8)
    r = cv2.resize(im, (round(im.shape[1] * e), round(im.shape[0] * e)))
    q[: r.shape[0], : r.shape[1]] = r
    return q, e


def nms(c, s, corte=0.5):
    from medidas import iou
    o, fica = np.argsort(-s, kind="stable"), []
    while len(o):
        fica.append(o[0])
        o = o[1:][iou(c[o[:1]], c[o[1:]])[0] < corte]
    return np.array(fica, int)


def ler_saida(p, e, minimo=0.01):
    """Saída (N, 5+classes) já em pixels. Separa isolador (classe 0) de defeito (1 e 2), sem repetição."""
    cx = np.concatenate([p[:, :2] - p[:, 2:4] / 2, p[:, :2] + p[:, 2:4] / 2], 1) / e
    r = {}
    nota = p[:, 4:5] * p[:, 5:]
    for nome, cols in (("isolador", [0]), ("defeito", [1, 2])):
        s, t = nota[:, cols].max(1), np.array(cols)[nota[:, cols].argmax(1)]
        m = s > minimo
        o = np.argsort(-s[m])[:300]
        c, s, t = cx[m][o], s[m][o], t[m][o]
        k = nms(c, s)[:60]
        r[nome] = dict(caixas=c[k], nota=s[k], tipo=t[k])
    return r
