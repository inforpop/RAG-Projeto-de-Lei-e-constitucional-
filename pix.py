"""Gera o "Pix copia e cola" (BR Code estático, padrão EMV do Banco Central) e o QR Code."""
import os
import unicodedata

import segno

CHAVE = os.environ.get("PIX_CHAVE", "inforpop@hotmail.com")
NOME = os.environ.get("PIX_NOME", "PEDRO PAULO RIBEIRO")
CIDADE = os.environ.get("PIX_CIDADE", "RIO DE JANEIRO")
VALOR = os.environ.get("PIX_VALOR", "100.00")


def crc16(texto: str) -> str:
    crc = 0xFFFF
    for byte in texto.encode("ascii"):
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021 if crc & 0x8000 else crc << 1) & 0xFFFF
    return f"{crc:04X}"


def _campo(ident: str, valor: str) -> str:
    return f"{ident}{len(valor):02d}{valor}"


def _ascii(texto: str, limite: int) -> str:
    sem = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return sem.upper().strip()[:limite]


def copia_e_cola(chave=CHAVE, nome=NOME, cidade=CIDADE, valor=VALOR) -> str:
    corpo = (_campo("00", "01")
             + _campo("26", _campo("00", "br.gov.bcb.pix") + _campo("01", chave))
             + _campo("52", "0000") + _campo("53", "986") + _campo("54", f"{float(valor):.2f}")
             + _campo("58", "BR") + _campo("59", _ascii(nome, 25)) + _campo("60", _ascii(cidade, 15))
             + _campo("62", _campo("05", "***")) + "6304")
    return corpo + crc16(corpo)


def qrcode_svg(payload: str) -> str:
    return segno.make(payload, error="l", boost_error=False, micro=False).svg_inline(scale=4, border=2, dark="#000", light="#fff", omitsize=True)
