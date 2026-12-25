"""Carrega a base de conhecimento (Constituição) usada pelo RAG."""
import json
import re
from pathlib import Path

DADOS = Path(__file__).resolve().parent.parent / "dados"
URL_PLANALTO = "https://www.planalto.gov.br/ccivil_03/constituicao/constituicao.htm"


def rotulo(ident: str) -> str:
    """art.61.§1.II -> 'CF, art. 61, § 1º, II'"""
    partes = ident.split(".")
    if partes[0] == "adct":
        return f"ADCT, art. {partes[1]}"

    def ordinal(n):
        m = re.match(r"(\d+)(.*)", n)
        return f"{m[1]}º{m[2]}" if m and int(m[1]) < 10 else n

    saida = [f"CF, art. {ordinal(partes[1])}"]
    for p in partes[2:]:
        if p == "caput":
            continue
        if p == "§único":
            saida.append("parágrafo único")
        elif p.startswith("§"):
            saida.append("§ " + ordinal(p[1:]))
        else:
            saida.append(p)
    return ", ".join(saida)


def carregar():
    """Retorna (lista de dispositivos, descrição da fonte).

    Se dados/constituicao_oficial.json existir (criado por atualizar_constituicao.py),
    o texto oficial é usado; as sínteses contribuem apenas com os temas de busca.
    """
    sinteses = {}
    for linha in (DADOS / "constituicao_base.txt").read_text(encoding="utf-8").splitlines():
        if not linha.strip() or linha.startswith("#"):
            continue
        ident, temas, texto = (x.strip() for x in linha.split("|", 2))
        sinteses[ident] = {"id": ident, "temas": temas, "texto": texto, "oficial": False}

    oficial = DADOS / "constituicao_oficial.json"
    if oficial.exists():
        dados = json.loads(oficial.read_text(encoding="utf-8"))
        docs = {i: {"id": i, "temas": sinteses.get(i, {}).get("temas", ""), "texto": t, "oficial": True}
                for i, t in dados["dispositivos"].items()}
        for i, d in sinteses.items():
            docs.setdefault(i, d)
        fonte = f"Texto oficial do Planalto, baixado em {dados['baixado_em']}"
    else:
        docs = sinteses
        fonte = "Sínteses da Constituição, conferidas até a EC 143/2026"
    lista = list(docs.values())
    for d in lista:
        d["rotulo"] = rotulo(d["id"])
    return lista, fonte
