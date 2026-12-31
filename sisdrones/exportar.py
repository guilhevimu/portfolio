"""Leva o modelo da parte 0 para o navegador: ONNX com pesos em meia precisão, conferido contra o original."""
import json
import cv2
import numpy as np
import onnx
import onnxruntime as ort
import torch
from onnx import TensorProto, helper, numpy_helper
import dados, modelo

DESTINO = dados.AQUI / "web/sisdrones.onnx"


def meia_precisao(m):
    """Guarda os pesos grandes em float16 e volta para float32 ao carregar. O arquivo cai pela metade e a conta continua em float32."""
    novos, casts = [], []
    for t in m.graph.initializer:
        a = numpy_helper.to_array(t)
        if a.dtype == np.float32 and a.size > 64:
            novos.append(numpy_helper.from_array(a.astype(np.float16), t.name + "_h"))
            casts.append(helper.make_node("Cast", [t.name + "_h"], [t.name], to=TensorProto.FLOAT, name="volta_" + t.name))
        else:
            novos.append(t)
    del m.graph.initializer[:]
    m.graph.initializer.extend(novos)
    nos = list(m.graph.node)
    del m.graph.node[:]
    m.graph.node.extend(casts + nos)
    return m


def principal():
    net = modelo.criar(coco=False).eval()
    net.load_state_dict(torch.load(dados.AQUI / "pesos/0.pth", weights_only=True))
    DESTINO.parent.mkdir(exist_ok=True)
    x = torch.zeros(1, 3, modelo.ALT, modelo.LARG)
    torch.onnx.export(net, x, str(DESTINO), input_names=["foto"], output_names=["saida"], opset_version=17, dynamo=False)
    m = meia_precisao(onnx.load(str(DESTINO)))
    onnx.checker.check_model(m)
    onnx.save(m, str(DESTINO))
    s = ort.InferenceSession(str(DESTINO), providers=["CPUExecutionProvider"])
    sep = json.loads((dados.AQUI / "dados/separacao.json").read_text())
    orig = dados.originais(dados.ler())
    dif = []
    for b in [b for b in sorted(orig) if sep["parte"][b] == 0][:12]:
        q = modelo.quadro(cv2.imread(orig[b]["img"]))[0].transpose(2, 0, 1)[None].astype(np.float32)
        with torch.no_grad():
            a = net(torch.from_numpy(q)).numpy()[0]
        o = s.run(None, {"foto": q})[0][0]
        a, o = (modelo.ler_saida(z, 1.0, 0.1)["defeito"] for z in (a, o))
        n = min(len(a["nota"]), len(o["nota"]))
        dif.append((abs(len(a["nota"]) - len(o["nota"])), float(np.abs(a["nota"][:n] - o["nota"][:n]).max()) if n else 0))
    print("MB:", round(DESTINO.stat().st_size / 1e6, 1), "maior diferença de confiança:", max(d for _, d in dif), "trechos a mais ou a menos:", sum(k for k, _ in dif))


if __name__ == "__main__":
    principal()
