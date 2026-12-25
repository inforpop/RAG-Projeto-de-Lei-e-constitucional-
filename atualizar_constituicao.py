"""Baixa a Constituição compilada do Planalto e cria dados/constituicao_oficial.json.

Uso:  python atualizar_constituicao.py
      python atualizar_constituicao.py --arquivo pagina.html   (página salva pelo navegador)
Depois, reinicie o aplicativo.
"""
import argparse
import datetime
import json
import re
import sys
import urllib.request
from html.parser import HTMLParser

from rag.base import DADOS, URL_PLANALTO

MINIMO = 1200          # a Constituição tem bem mais dispositivos que isso


class Paragrafos(HTMLParser):
    """Extrai parágrafos e descarta o texto riscado (redação revogada)."""
    RISCO = {"strike", "s", "del", "script", "style"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.linhas, self.atual, self.risco = [], [], 0

    def fechar(self):
        t = re.sub(r"\s+", " ", "".join(self.atual)).strip()
        if t:
            self.linhas.append(t)
        self.atual = []

    def handle_starttag(self, tag, attrs):
        if tag in self.RISCO:
            self.risco += 1
        if tag in ("p", "div", "tr", "h1", "h2", "h3", "table"):
            self.fechar()

    def handle_endtag(self, tag):
        if tag in self.RISCO and self.risco:
            self.risco -= 1
        if tag in ("p", "div", "tr"):
            self.fechar()

    def handle_data(self, dado):
        if not self.risco:
            self.atual.append(dado)


def dividir(html: str) -> dict:
    leitor = Paragrafos()
    leitor.feed(html)
    leitor.fechar()
    docs, raiz, artigo, par, chave = {}, "art", None, None, None
    nota = re.compile(r"\((Reda[çc][ãa]o dad|Inclu[íi]d|Revogad|Vide|Renumerad|Regulamento|Acrescid|Vig[êe]ncia)[^)]*\)", re.I)
    for linha in leitor.linhas:
        if re.match(r"ATO DAS DISPOSI[ÇC][ÕO]ES CONSTITUCIONAIS TRANSIT[ÓO]RIAS", linha, re.I) and artigo and int(re.match(r"\d+", artigo)[0]) > 200:
            raiz, artigo, par, chave = "adct", None, None, None
            continue
        linha = nota.sub("", linha).strip()
        m = re.match(r"Art\.?\s*(\d+)\s*(?:[º°o]\.?(?=[\s\-–A-Z]))?\s*(?:[-–]\s*([A-Z])\b)?\.?\s*[-–.]?\s*(.*)", linha)
        if m:
            artigo, par = m[1] + (f"-{m[2]}" if m[2] else ""), None
            chave, texto = (f"art.{artigo}.caput" if raiz == "art" else f"adct.{artigo}"), m[3]
            docs[chave] = texto
            continue
        if not artigo:
            continue
        prefixo = f"{raiz}.{artigo}"
        m = re.match(r"§\s*(\d+)\s*[º°o]?\.?\s*(?:[-–]\s*([A-Z])\b)?\.?\s*[-–.]?\s*(.*)", linha)
        unico = re.match(r"Par[áa]grafo [úu]nico\.?\s*[-–.]?\s*(.*)", linha, re.I)
        inciso = re.match(r"([IVXLC]+(?:-[A-Z])?)\s*[-–]\s*(.+)", linha)
        if m or unico:
            par = "§único" if unico else "§" + m[1] + (f"-{m[2]}" if m[2] else "")
            chave, texto = f"{prefixo}.{par}", (unico[1] if unico else m[3])
        elif inciso:
            chave = f"{prefixo}.{par}.{inciso[1]}" if par else f"{prefixo}.{inciso[1]}"
            texto = inciso[2]
        elif re.match(r"[a-z]\)", linha) and chave:
            docs[chave] = (docs.get(chave, "") + " " + linha).strip()
            continue
        else:
            continue
        docs[chave] = texto
    return {k: v for k, v in docs.items() if len(v) > 8}


def principal():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--arquivo", help="HTML já salvo da Constituição compilada")
    op = ap.parse_args()
    if op.arquivo:
        bruto = open(op.arquivo, "rb").read()
    else:
        print("Baixando", URL_PLANALTO)
        pedido = urllib.request.Request(URL_PLANALTO, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(pedido, timeout=60) as r:
            bruto = r.read()
    try:
        html = bruto.decode("utf-8")
    except UnicodeDecodeError:
        html = bruto.decode("cp1252", errors="replace")
    docs = dividir(html)
    if len(docs) < MINIMO:
        sys.exit(f"Só {len(docs)} dispositivos foram reconhecidos (esperado: mais de {MINIMO}). "
                 "Nada foi alterado; o sistema segue com a base inicial.")
    saida = {"fonte": URL_PLANALTO, "baixado_em": datetime.date.today().strftime("%d/%m/%Y"), "dispositivos": docs}
    (DADOS / "constituicao_oficial.json").write_text(json.dumps(saida, ensure_ascii=False), encoding="utf-8")
    print(f"Pronto: {len(docs)} dispositivos gravados. Reinicie o aplicativo.")


if __name__ == "__main__":
    principal()
