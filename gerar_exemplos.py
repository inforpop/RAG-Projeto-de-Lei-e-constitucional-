"""Cria os PDFs FICTÍCIOS de demonstração (requer: pip install reportlab)."""
from pathlib import Path

from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

AVISO = "DOCUMENTO FICTÍCIO, criado só para demonstração do sistema"
PROJETOS = {
    "municipal-com-vicios.pdf": ("CÂMARA MUNICIPAL DE VILA EXEMPLO", "PROJETO DE LEI Nº 123/2026", "Autoria: Vereador Fulano de Tal",
        "Dispõe sobre a segurança em eventos, cria a Secretaria Municipal de Eventos e dá outras providências.",
        "A CÂMARA MUNICIPAL DE VILA EXEMPLO decreta:", [
        "Art. 1º Fica criada a Secretaria Municipal de Eventos, com dez cargos de assessor.",
        "Art. 2º As manifestações e passeatas em vias públicas dependerão de autorização prévia da Prefeitura.",
        "Art. 3º Constitui crime realizar evento sem alvará. Pena: detenção de seis meses a um ano.",
        "Art. 4º O infrator pagará multa de cinco salários mínimos, aplicada independentemente de defesa prévia.",
        "Art. 5º As vagas de assessor serão reservadas exclusivamente a residentes no Município, sem necessidade de concurso.",
        "Art. 6º O Poder Executivo regulamentará esta Lei no prazo de 90 (noventa) dias.",
        "Art. 7º Esta Lei entra em vigor na data de sua publicação."],
        "O projeto busca organizar os eventos da cidade."),
    "federal-com-vicios.pdf": ("CÂMARA DOS DEPUTADOS", "PROJETO DE LEI Nº 9.999, DE 2026", "Autoria: Deputado Beltrano de Tal",
        "Altera regras penais e trabalhistas e institui o imposto sobre grandes fortunas.",
        "O CONGRESSO NACIONAL decreta:", [
        "Art. 1º O condenado por crime hediondo cumprirá pena de prisão perpétua.",
        "Art. 2º Fica instituído o imposto sobre grandes fortunas, com alíquota de 2% ao ano.",
        "Art. 3º A jornada de trabalho dos empregados do comércio será de 48 horas semanais.",
        "Art. 4º A autoridade policial poderá acessar mensagens e dados telefônicos do investigado sem autorização judicial.",
        "Art. 5º Os veículos de comunicação submeterão matérias jornalísticas sobre segurança à aprovação prévia do Ministério.",
        "Art. 6º É vedada a tortura em qualquer procedimento policial.",
        "Art. 7º Esta Lei entra em vigor na data de sua publicação."],
        "O projeto trata de segurança, trabalho e tributação."),
    "municipal-sem-vicios.pdf": ("CÂMARA MUNICIPAL DE VILA EXEMPLO", "PROJETO DE LEI Nº 124/2026", "Autoria: Vereadora Sicrana de Tal",
        "Institui a Semana Municipal da Acessibilidade e da Inclusão da Pessoa com Deficiência.",
        "A CÂMARA MUNICIPAL DE VILA EXEMPLO decreta:", [
        "Art. 1º Fica instituída a Semana Municipal da Acessibilidade, a ser realizada anualmente em setembro.",
        "Art. 2º São objetivos da Semana: I - divulgar os direitos das pessoas com deficiência; II - incentivar a acessibilidade "
        "em prédios de uso público; III - combater toda forma de discriminação.",
        "Art. 3º A sociedade civil poderá participar da programação de forma voluntária.",
        "Art. 4º Esta Lei entra em vigor na data de sua publicação."],
        "A Semana dará visibilidade à inclusão, assunto de interesse local."),
}


def gerar(pasta: Path):
    base = ParagraphStyle("b", fontName="Times-Roman", fontSize=12, leading=18, alignment=TA_JUSTIFY, spaceAfter=10)
    centro = ParagraphStyle("c", parent=base, fontName="Times-Bold", alignment=TA_CENTER)
    ementa = ParagraphStyle("e", parent=base, leftIndent=200)
    aviso = ParagraphStyle("a", parent=centro, fontSize=9, textColor="#a11")
    for nome, (casa, num, autor, em, formula, artigos, just) in PROJETOS.items():
        partes = [Paragraph(AVISO, aviso), Paragraph(casa, centro), Paragraph(num, centro), Paragraph(autor, centro),
                  Paragraph(em, ementa), Spacer(1, 10), Paragraph(formula, base)]
        partes += [Paragraph(a, base) for a in artigos]
        partes += [Spacer(1, 12), Paragraph("JUSTIFICATIVA", centro), Paragraph(just, base)]
        SimpleDocTemplate(str(pasta / nome), pagesize=A4, title=num, author="Exemplo fictício",
                          leftMargin=70, rightMargin=70).build(partes)


if __name__ == "__main__":
    gerar(Path(__file__).resolve().parent / "exemplos")
