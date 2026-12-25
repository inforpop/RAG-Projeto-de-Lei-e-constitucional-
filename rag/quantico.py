"""Recuperação quântica em simulador de vetor de estado (NumPy).

1. Amplitude encoding: cada texto vira um estado de 6 qubits (64 amplitudes).
2. SWAP test: circuito de 13 qubits que estima a fidelidade |<artigo|dispositivo>|².
3. Busca de Grover: amplifica, em 4 qubits, os dispositivos mais fiéis entre 16 candidatos.

É uma SIMULAÇÃO em computador comum: demonstra o método, sem ganho de velocidade.
"""
import math

import numpy as np

QUBITS_TEXTO = 6
CANDIDATOS = 16
SHOTS = 2048


def swap_test(a, b):
    """Probabilidade exata de medir 0 no qubit auxiliar: (1 + |<a|b>|²) / 2."""
    h = 1 / math.sqrt(2)
    psi = np.zeros((2, a.size, b.size))
    psi[0] = np.outer(a, b)                                          # |0>|a>|b>
    psi = np.stack([(psi[0] + psi[1]) * h, (psi[0] - psi[1]) * h])   # H no auxiliar
    psi[1] = psi[1].T.copy()                                         # SWAP controlado
    psi = np.stack([(psi[0] + psi[1]) * h, (psi[0] - psi[1]) * h])   # H no auxiliar
    return float(np.sum(psi[0] ** 2))


def medir_fidelidade(a, b, rng, shots=SHOTS):
    p0 = min(1.0, max(0.0, swap_test(a, b)))
    zeros = rng.binomial(shots, p0)
    return max(0.0, 2 * zeros / shots - 1), max(0.0, 2 * p0 - 1)


def grover(marcados, n=CANDIDATOS):
    """Evolução da probabilidade de medir um item marcado, por iteração."""
    estado = np.full(n, 1 / math.sqrt(n))
    alvo = np.zeros(n, bool)
    alvo[marcados] = True
    angulo = math.asin(math.sqrt(alvo.sum() / n))
    otimo = max(1, round(math.pi / (4 * angulo) - 0.5))
    curva, final = [float((estado[alvo] ** 2).sum())], None
    for passo in range(1, otimo + 3):
        estado = np.where(alvo, -estado, estado)          # oráculo
        estado = 2 * estado.mean() - estado               # difusor
        curva.append(float((estado[alvo] ** 2).sum()))
        if passo == otimo:
            final = (estado ** 2).tolist()
    return {"curva": curva, "otimo": otimo, "distribuicao": final}


def buscar(indice, consulta, semente=0, k=5):
    rng = np.random.default_rng(semente)
    candidatos = indice.buscar(consulta, CANDIDATOS)
    q = indice.vetor(consulta)
    vazio = not np.any(q)
    linhas = []
    for i, s in candidatos:
        f, exata = (0.0, 0.0) if vazio else medir_fidelidade(q, indice.latente[i], rng)
        linhas.append({"indice": i, "classico": s, "fidelidade": f, "exata": exata})
    ordem = sorted(range(len(linhas)), key=lambda j: -linhas[j]["fidelidade"])
    marcados = [j for j in ordem[:3] if linhas[j]["fidelidade"] >= 0.5 * linhas[ordem[0]]["fidelidade"]]
    g = grover(marcados)
    for j, l in enumerate(linhas):
        l["marcado"] = j in marcados
        l["prob_grover"] = g["distribuicao"][j]
    top_q = {linhas[j]["indice"] for j in ordem[:k]}
    top_c = {i for i, _ in candidatos[:k]}
    return {"linhas": [linhas[j] for j in ordem], "curva": g["curva"], "otimo": g["otimo"],
            "concordancia": len(top_q & top_c) / k}
