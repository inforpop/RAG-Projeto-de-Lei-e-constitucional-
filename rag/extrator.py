"""Lê o PDF do Projeto de Lei e separa metadados e artigos."""
import io
import re

from pypdf import PdfReader

from .texto import normalizar

MAX_PAGINAS = 150
MAX_CARACTERES = 600_000


class ErroPDF(ValueError):
    """Erro explicável ao usuário."""


def ler_pdf(conteudo: bytes) -> tuple[str, int]:
    if b"%PDF" not in conteudo[:1024]:
        raise ErroPDF("O arquivo enviado não é um PDF válido.")
    try:
        leitor = PdfReader(io.BytesIO(conteudo))
        if leitor.is_encrypted and not leitor.decrypt(""):
            raise ErroPDF("O PDF está protegido por senha. Remova a senha e envie de novo.")
        total = len(leitor.pages)
        if total > MAX_PAGINAS:
            raise ErroPDF(f"O PDF tem {total} páginas; o limite é {MAX_PAGINAS}.")
        texto = "\n".join((p.extract_text() or "") for p in leitor.pages)
    except ErroPDF:
        raise
    except Exception as erro:
        raise ErroPDF("Não consegui abrir este PDF; ele pode estar corrompido.") from erro
    if len(texto) > MAX_CARACTERES:
        raise ErroPDF("O texto do PDF é grande demais para a análise.")
    if len(re.sub(r"\W", "", texto)) < 80:
        raise ErroPDF("O PDF não tem texto selecionável; parece ser uma imagem digitalizada. "
                      "Passe um OCR no arquivo e envie de novo.")
    return texto, total


def _limpar(texto: str) -> str:
    texto = texto.replace("\u00ad", "").replace("\r", "\n").replace("\u00a0", " ")
    texto = re.sub(r"(\w)-\n(\w)", r"\1\2", texto)          # palavra quebrada no fim da linha
    texto = re.sub(r"[ \t]+", " ", texto)
    texto = re.sub(r"(?m)^ | $", "", texto)
    return re.sub(r"(?im)^(p[áa]gina )?\d+( de \d+|/\d+)?$\n?", "", texto)


def _tipo(n: str) -> str:
    cab = n[:3000]
    if re.search(r"proposta de emenda (a|à|constitucional)|\bpec n", cab):
        return "PEC"
    if re.search(r"projeto de lei complementar|\bplp\b", cab):
        return "PLP"
    if re.search(r"projeto de lei|\bpl n|\bpls\b", cab):
        return "PL"
    return "INDEFINIDO"


def _esfera(n: str) -> str:
    cab = n[:5000]
    if re.search(r"congresso nacional (decreta|resolve)", n):
        return "federal"
    if re.search(r"assembleia legislativa[^.]{0,60}(decreta|resolve|aprova)", n):
        return "estadual"
    if re.search(r"camara municipal[^.]{0,60}(decreta|resolve|aprova)", n):
        return "municipal"
    pontos = {
        "federal": r"camara dos deputados|senado federal|presidente da republica|deputad[oa] federal|senador",
        "estadual": r"assembleia legislativa|governador|deputad[oa] estadual|camara legislativa",
        "municipal": r"camara municipal|camara de vereadores|prefeit[oa]|vereador|municipio de",
    }
    contagem = {k: len(re.findall(v, cab)) for k, v in pontos.items()}
    melhor = max(contagem, key=contagem.get)
    return melhor if contagem[melhor] else "indefinida"


def _iniciativa(n: str) -> str:
    cab = n[:4000]
    executivo = r"(poder executivo|chefe do executivo|prefeit[oa]|governador|presidente da republica)"
    parlamentar = r"(vereador|deputad[oa]|senador|parlamentar|bancada|mesa diretora|comissao)"
    m = re.search(r"(autor(ia|es|a)?|iniciativa|proponente)\b\s*:?\s*([^\n]{0,80})", cab)
    if m:
        if re.search(executivo, m[3]):
            return "executivo"
        if re.search(parlamentar, m[3]) or re.search(r"\bd[oa]s? sr", m[3]):
            return "parlamentar"
    if re.search(r"mensagem n[^\n]{0,40}\d", cab) and re.search(executivo, cab):
        return "executivo"
    if re.search(r"\((d[oa]s? )?(sr|senhor)|(vereador|deputad[oa]|senador)[a]? [a-z]+", cab):
        return "parlamentar"
    return "indefinida"


def interpretar(texto: str) -> dict:
    texto = _limpar(texto)
    n = normalizar(texto)

    # A justificativa não é texto normativo: fica fora da análise das regras.
    just = re.search(r"(?m)^\W*(justificativa|justificacao|exposicao de motivos)\W*$", n)
    fim = just.start() if just else len(texto)

    inicios = [m for m in re.finditer(r"(?m)^\s*art(\.|igo)\s*(\d+)\s*[ºo°.\-–]?", n[:fim])]
    if not inicios:
        raise ErroPDF("Não encontrei artigos (Art. 1º, Art. 2º...) no PDF. "
                      "Confira se o arquivo é mesmo um Projeto de Lei.")
    artigos, ultimo = [], 0
    for i, m in enumerate(inicios):
        num = int(m[2])
        final = inicios[i + 1].start() if i + 1 < len(inicios) else fim
        corpo = re.sub(r"\s+", " ", texto[m.start():final]).strip()
        # Artigo fora da sequência = texto de outra lei citado sem aspas: fica junto do anterior.
        if artigos and num != ultimo + 1:
            artigos[-1]["texto"] += " " + corpo
            continue
        artigos.append({"numero": num, "texto": corpo})
        ultimo = num

    cab = texto[:inicios[0].start()]
    ncab = n[:inicios[0].start()]
    identificacao = re.search(r"(projeto de lei( complementar)?|proposta de emenda[^\n]{0,20}|\bpec|\bplp?)\s*"
                              r"n[^\d\n]{0,5}[\d.]*[^\n]{0,15}", ncab)
    ementa = re.search(r"(?s)\b((dispoe|institui|altera|cria|estabelece|autoriza|proibe|obriga|veda|acrescenta|"
                       r"concede|determina|define|regulamenta|torna|fixa)\b.{15,500}?\.)(\s|$)", ncab)
    return {
        "identificacao": re.sub(r"\s+", " ", cab[identificacao.start():identificacao.end()]).strip()
        if identificacao else "Projeto sem número identificado",
        "ementa": re.sub(r"\s+", " ", cab[ementa.start(1):ementa.end(1)]) if ementa else "Ementa não identificada",
        "tipo": _tipo(n), "esfera": _esfera(n), "iniciativa": _iniciativa(n),
        "artigos": artigos, "justificativa": texto[just.end():].strip() if just else "",
    }
