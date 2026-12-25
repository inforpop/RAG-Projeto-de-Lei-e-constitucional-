"""Normalização de texto que preserva as posições dos caracteres."""
import unicodedata


def normalizar(texto: str) -> str:
    """Minúsculas e sem acentos, com o MESMO comprimento do original."""
    saida = []
    for c in texto:
        base = unicodedata.normalize("NFD", c)[0].lower()
        saida.append(base if len(base) == 1 else c)
    return "".join(saida)
