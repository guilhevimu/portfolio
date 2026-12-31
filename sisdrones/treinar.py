"""python treinar.py 0 1 2 distribuido  -> um modelo por argumento. python treinar.py decorar -> confere o código."""
import copy, json, math, sys, time
import cv2
import numpy as np
import torch
import dados, modelo

PASSOS, LOTE, TAXA, AQUECE = 1100, 8, 5e-4, 100
PESOS = dados.AQUI / "pesos"


def aumentar(im, cx, r):
    if r.random() < 0.5:
        im, cx = im[:, ::-1], dados.espelhar_caixas(cx, "h")
    if r.random() < 0.5:
        im, cx = im[::-1], dados.espelhar_caixas(cx, "v")
    e = r.uniform(0.8, 1.25)
    dx, dy = (r.uniform(-0.1, 0.1) * dados.L, r.uniform(-0.1, 0.1) * dados.A)
    tx, ty = dados.L * (1 - e) / 2 + dx, dados.A * (1 - e) / 2 + dy
    im = cv2.warpAffine(np.ascontiguousarray(im), np.float32([[e, 0, tx], [0, e, ty]]), (dados.L, dados.A), borderValue=(114,) * 3)
    c = cx * e + np.array([tx, ty, tx, ty])
    antes = (c[:, 2] - c[:, 0]) * (c[:, 3] - c[:, 1])
    c[:, [0, 2]], c[:, [1, 3]] = c[:, [0, 2]].clip(0, dados.L), c[:, [1, 3]].clip(0, dados.A)
    w, h = c[:, 2] - c[:, 0], c[:, 3] - c[:, 1]
    fica = (w > 3) & (h > 3) & (w * h > 0.4 * antes)
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(np.int16)
    g = r.uniform(-1, 1, 3) * [5, 30, 30]
    hsv[..., 0] = (hsv[..., 0] + int(g[0])) % 180
    hsv[..., 1:] = (hsv[..., 1:] + g[1:].astype(int)).clip(0, 255)
    return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR), c, fica


def lote(itens, idx, r, muda=True):
    X, T = np.zeros((len(idx), 3, modelo.ALT, modelo.LARG), np.float32), np.zeros((len(idx), 40, 5), np.float32)
    for k, i in enumerate(idx):
        im, cx, cl = itens[i]
        if muda:
            im, cx, f = aumentar(im, cx, r)
            cx, cl = cx[f], cl[f]
        X[k] = modelo.quadro(im)[0].transpose(2, 0, 1)
        n = min(len(cx), 40)
        T[k, :n, 0] = cl[:n]
        T[k, :n, 1:3], T[k, :n, 3:5] = ((cx[:, :2] + cx[:, 2:]) / 2)[:n], (cx[:, 2:] - cx[:, :2])[:n]
    return torch.from_numpy(X), torch.from_numpy(T)


def treinar(itens, nome, passos=PASSOS, muda=True):
    torch.manual_seed(1)
    r = np.random.default_rng(1)
    net = modelo.criar().train()
    ema = copy.deepcopy(net).eval()
    p1, p2 = [p for p in net.parameters() if p.ndim > 1], [p for p in net.parameters() if p.ndim <= 1]
    op = torch.optim.AdamW([dict(params=p1, weight_decay=0.02), dict(params=p2, weight_decay=0)], lr=TAXA)
    fila, t0, soma = [], time.time(), []
    for k in range(passos):
        while len(fila) < LOTE:
            fila += list(r.permutation(len(itens)))
        idx, fila = fila[:LOTE], fila[LOTE:]
        lr = TAXA * min((k + 1) / AQUECE, 0.05 + 0.475 * (1 + math.cos(math.pi * k / passos)))
        for g in op.param_groups:
            g["lr"] = lr
        x, t = lote(itens, idx, r, muda)
        perda = net(x, t)["total_loss"]
        op.zero_grad()
        perda.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(), 10)
        op.step()
        d = min(0.998, (1 + k) / (10 + k))
        with torch.no_grad():
            for a, b in zip(ema.state_dict().values(), net.state_dict().values()):
                a.mul_(d).add_(b, alpha=1 - d) if a.is_floating_point() else a.copy_(b)
        soma.append(float(perda.detach()))
        if (k + 1) % 100 == 0:
            print(nome, k + 1, "perda", round(np.mean(soma[-100:]), 2), "min", round((time.time() - t0) / 60, 1), flush=True)
    PESOS.mkdir(exist_ok=True)
    torch.save(ema.state_dict(), PESOS / f"{nome}.pth")
    return ema


def carregar(nome):
    itens = dados.ler()
    if nome == "distribuido":
        sel = [(i["img"], i["caixas"], i["classes"]) for i in itens if i["parte"] == "train"]
    else:
        s = json.loads((dados.AQUI / "dados/separacao.json").read_text())
        p = int(nome)
        fora = set(s["interno"][p])
        sel = [(o["img"], dados.espelhar_caixas(o["caixas"], o["versao"]), o["classes"])
               for b, o in sorted(dados.originais(itens).items()) if s["parte"][b] != p and s["grupo"][b] not in fora]
    return [(cv2.imread(a), c, k) for a, c, k in sel]


if __name__ == "__main__":
    torch.set_num_threads(2)
    for nome in sys.argv[1:]:
        if nome == "decorar":
            it = carregar("0")[:16]
            net = treinar(it, "decorar", 120, False)
            x, _ = lote(it, range(16), None, False)
            with torch.no_grad():
                y = net(x).numpy()
            from medidas import casar
            a = n = 0
            for k in range(16):
                q = modelo.ler_saida(y[k], 1)["defeito"]
                alvo = it[k][1][it[k][2] > 0]
                m = q["nota"] > 0.2
                a += (casar(q["caixas"][m], alvo, 0.3) >= 0).sum()
                n += len(alvo)
            print("decorou", a, "de", n)
        else:
            it = carregar(nome)
            print(nome, "fotos de treino:", len(it), flush=True)
            treinar(it, nome)
