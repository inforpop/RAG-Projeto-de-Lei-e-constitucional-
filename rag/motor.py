"""Une as etapas do RAG: extrair -> recuperar -> avaliar -> gerar parecer."""
import re
import statistics
import time
from collections import Counter

from . import base, parecer, quantico, regras
from .classico import IndiceClassico
from .extrator import interpretar, ler_pdf
from .texto import normalizar

MAX_ARTIGOS_QUANTICO = 30
VIGENCIA = re.compile(r"(entra\w* em vigor|revogam-se as disposicoes)")


def _so_vigencia(texto):
    """Cláusula de vigência não tem conteúdo a comparar com a Constituição."""
    return len(texto) < 170 and bool(VIGENCIA.search(normalizar(texto)))


class Motor:
    def __init__(self):
        self.docs, self.fonte = base.carregar()
        self.indice = IndiceClassico(self.docs)
        self.rotulos = {d["id"]: d["rotulo"] for d in self.docs}
        self.por_id = {d["id"]: d for d in self.docs}

    def _dispositivo(self, d, **extra):
        return {"id": d["id"], "rotulo": d["rotulo"], "texto": d["texto"][:700], **extra}

    def analisar(self, pdf: bytes, esfera="", iniciativa="", usar_ia=False) -> dict:
        texto, paginas = ler_pdf(pdf)
        doc = interpretar(texto)
        if esfera in ("federal", "estadual", "municipal"):
            doc["esfera"] = esfera
        if iniciativa in ("parlamentar", "executivo"):
            doc["iniciativa"] = iniciativa

        t0 = time.perf_counter()
        artigos = []
        alertas = regras.avaliar(doc)
        for a in doc["artigos"]:
            achados = [self._dispositivo(self.docs[i], pontos=round(s, 4)) for i, s in ([] if _so_vigencia(a["texto"]) else self.indice.buscar(a["texto"], 5))]
            proprios = [x for x in alertas if x["artigo"] == a["numero"]]
            artigos.append({"numero": a["numero"], "texto": a["texto"], "recuperados": achados,
                            "alertas": len(proprios), "gravidade": max((x["gravidade"] for x in proprios), default=0),
                            "indice": regras.veredito(proprios)["indice"]})
        ms_classico = (time.perf_counter() - t0) * 1000

        t0 = time.perf_counter()
        quant = []
        for a in [x for x in doc["artigos"] if not _so_vigencia(x["texto"])][:MAX_ARTIGOS_QUANTICO]:
            r = quantico.buscar(self.indice, a["texto"], semente=a["numero"])
            r["numero"] = a["numero"]
            r["linhas"] = [self._dispositivo(self.docs[l.pop("indice")], **{k: (round(v, 4) if isinstance(v, float) else v)
                                                                            for k, v in l.items()}) for l in r["linhas"]]
            quant.append(r)
        ms_quantico = (time.perf_counter() - t0) * 1000

        ver = regras.veredito(alertas)
        citados = Counter(f for a in alertas for f in a["fundamentos"])
        for a in alertas:
            a["fundamentos"] = [self._dispositivo(self.por_id[f]) for f in a["fundamentos"]]
        nomes = [{**a, "fundamentos": [f["id"] for f in a["fundamentos"]]} for a in alertas]

        saida = {
            "projeto": {k: doc[k] for k in ("identificacao", "ementa", "tipo", "esfera", "iniciativa")} | {"paginas": paginas},
            "veredito": ver, "alertas": alertas, "artigos": artigos, "fonte": self.fonte,
            "parecer": parecer.montar(doc, nomes, ver, self.rotulos), "parecer_ia": None, "erro_ia": None,
            "contagem": {v: {str(g): sum(a["vicio"] == v and a["gravidade"] == g for a in alertas) for g in (3, 2, 1)}
                         for v in ("formal", "material")},
            "citados": [{"rotulo": self.rotulos[i], "total": n} for i, n in citados.most_common(8)],
            "quantico": {"artigos": quant, "qubits": 2 * quantico.QUBITS_TEXTO + 1, "shots": quantico.SHOTS,
                         "candidatos": quantico.CANDIDATOS,
                         "concordancia": statistics.mean(q["concordancia"] for q in quant)},
            "tempos": {"classico": round(ms_classico, 1), "quantico": round(ms_quantico, 1)},
        }
        if usar_ia and parecer.ia_disponivel():
            unicos = {r["id"]: {"rotulo": r["rotulo"], "texto": r["texto"]} for a in artigos for r in a["recuperados"][:3]}
            unicos |= {f["id"]: {"rotulo": f["rotulo"], "texto": f["texto"]} for a in alertas for f in a["fundamentos"]}
            try:
                saida["parecer_ia"] = parecer.gerar_com_ia(doc, nomes, list(unicos.values()))
            except Exception as erro:
                saida["erro_ia"] = f"O parecer com IA falhou ({type(erro).__name__}). A análise acima não foi afetada."
        return saida
