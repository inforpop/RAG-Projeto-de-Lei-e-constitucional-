"""Recuperação clássica: TF-IDF de palavras + TF-IDF de fragmentos (tolerante a flexões)."""
import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from .texto import normalizar

STOP = """a o as os um uma uns umas de do da dos das em no na nos nas por pelo pela pelos pelas para com sem que se e ou ao aos
sua seu suas seus este esta estes estas desta deste nesta neste lei art artigo paragrafo inciso caput sera serao fica ficam ser sao
nao mais como entre sobre quando qualquer forma termos disposto publicacao data vigor entra decreta dispoe""".split()
DIM = 64                       # 2**6: cabe em 6 qubits na aba quântica


class IndiceClassico:
    def __init__(self, documentos):
        self.docs = documentos
        corpus = [normalizar(d["temas"] + " " + d["temas"] + " " + d["texto"]) for d in documentos]
        self.palavras = TfidfVectorizer(stop_words=STOP, ngram_range=(1, 2), sublinear_tf=True)
        self.fragmentos = TfidfVectorizer(analyzer="char_wb", ngram_range=(4, 5), sublinear_tf=True, min_df=2)
        self.mp = self.palavras.fit_transform(corpus)
        self.mf = self.fragmentos.fit_transform(corpus)
        self.svd = TruncatedSVD(n_components=min(DIM, len(documentos) - 1), random_state=7)
        self.latente = self._completar(self.svd.fit_transform(self.mf))

    @staticmethod
    def _completar(m):
        saida = np.zeros((m.shape[0], DIM))
        saida[:, :m.shape[1]] = m
        return normalize(saida)

    def pontuar(self, consulta: str):
        q = normalizar(consulta)
        sp = (self.mp @ self.palavras.transform([q]).T).toarray().ravel()
        sf = (self.mf @ self.fragmentos.transform([q]).T).toarray().ravel()
        return 0.5 * sp + 0.5 * sf

    def buscar(self, consulta: str, k=5):
        s = self.pontuar(consulta)
        ordem = np.argsort(-s, kind="stable")[:k]
        return [(int(i), float(s[i])) for i in ordem]

    def vetor(self, consulta: str):
        """Vetor de 64 posições (norma 1) usado como amplitudes de um estado quântico."""
        return self._completar(self.svd.transform(self.fragmentos.transform([normalizar(consulta)])))[0]
