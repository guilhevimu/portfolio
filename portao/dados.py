"""Resultados reais por tarefa, publicados: SWE-bench (um sistema por linha) e tau-bench (o mesmo agente repetido)."""
import collections, json, subprocess
from pathlib import Path
import numpy as np

AQUI = Path(__file__).parent
BRUTO = AQUI / "bruto"
FONTES = {"swe": ("https://github.com/SWE-bench/experiments", "df8439f99cfb3f0058bc71206bc294278fa68c65", ["/evaluation/*/*/_stats/"]),
          "tau": ("https://github.com/sierra-research/tau-bench", "59a200c6d575d595120f1cb70fea53cef0632f6b", ["/historical_trajectories/"])}


def baixar():
    BRUTO.mkdir(exist_ok=True)
    for nome, (url, commit, pastas) in FONTES.items():
        d = BRUTO / nome
        if (d / ".ok").exists():
            continue
        g = lambda *a: subprocess.run(["git", "-C", str(d), *a], check=True)
        d.mkdir(exist_ok=True)
        g("init", "-q")
        g("remote", "add", "origin", url)
        g("fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", commit)
        g("config", "core.sparseCheckout", "true")
        (d / ".git/info/sparse-checkout").write_text("\n".join(pastas) + "\n")
        g("checkout", "-q", "FETCH_HEAD")
        (d / ".ok").write_text(commit)


def swe(parte):
    """Matriz sistemas x tarefas. Tarefa sem resultado conta como não resolvida, que é a regra do próprio ranking."""
    r = {f.parts[-3]: json.loads(f.read_text()) for f in sorted((BRUTO / f"swe/evaluation/{parte}").glob("*/_stats/resolved.json"))}
    total = {"lite": 300, "verified": 500}[parte]
    r = {k: v for k, v in r.items() if len(v) >= 0.95 * total}
    tarefas = sorted(set().union(*r.values()))
    assert len(tarefas) == total, len(tarefas)
    nomes = sorted(r)
    return nomes, np.array([[bool(r[n].get(t, False)) for t in tarefas] for n in nomes], dtype=np.int8)


def custo():
    """Custo médio por tarefa, em dólar, dos sistemas que publicaram."""
    r = {}
    for f in sorted((BRUTO / "swe/evaluation/verified").glob("*/_stats/cost.json")):
        v = [x for x in json.loads(f.read_text()).values() if isinstance(x, (int, float))]
        r[f.parts[-3]] = sum(v) / len(v)
    return r


def tau():
    """{agente: matriz tarefas x repetições}"""
    s = {}
    for f in sorted((BRUTO / "tau/historical_trajectories").glob("*.json")):
        t = collections.defaultdict(dict)
        for x in json.loads(f.read_text()):
            t[x["task_id"]][x["trial"]] = float(x["reward"])
        k = min(map(len, t.values()))
        s[f.stem] = np.array([[t[i][j] for j in sorted(t[i])[:k]] for i in sorted(t)])
    return s
