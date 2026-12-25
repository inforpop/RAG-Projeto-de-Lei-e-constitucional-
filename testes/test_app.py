"""Rode com: python -m unittest discover testes"""
import io
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import numpy as np

import pix
from app import app, motor
from atualizar_constituicao import dividir
from rag import quantico, regras
from rag.extrator import interpretar


def ids(texto, tipo="PL", esfera="federal", iniciativa="parlamentar"):
    ctx = {"tipo": tipo, "esfera": esfera, "iniciativa": iniciativa, "artigos": [{"numero": 1, "texto": texto}]}
    return {a["regra"] for a in regras.avaliar(ctx)}


class Regras(unittest.TestCase):
    def test_fundamentos_existem(self):
        for r in regras.REGRAS:
            for f in r.fundamentos:
                self.assertIn(f, motor.por_id, r.id)

    def test_detecta(self):
        casos = [("Fica instituída a pena de morte para homicídio.", {}, "penas-vedadas"),
                 ("O fiscal poderá ingressar no domicílio do contribuinte sem mandado judicial.", {}, "domicilio"),
                 ("Fica autorizado o Poder Executivo a construir hospital. Fica o Poder Executivo autorizado a contratar.", {}, "autorizativa"),
                 ("Fica instituída a taxa de iluminação pública.", {"esfera": "municipal"}, "taxa-iluminacao"),
                 ("As operadoras de telefonia deverão instalar bloqueadores.", {"esfera": "estadual"}, "competencia-telecom"),
                 ("A decisão não poderá ser questionada em juízo ou perante o Poder Judiciário.", {}, "judiciario"),
                 ("Os contratados temporários serão efetivados nos cargos.", {}, "concurso"),
                 ("Serão destinados 5% da arrecadação do ICMS ao Fundo do Esporte.", {"esfera": "estadual"}, "vinculacao-receita"),
                 ("Fica proibido o transporte por aplicativo no Município.", {"esfera": "municipal"}, "transporte-aplicativo"),
                 ("A jornada de trabalho será de 44 horas semanais.", {}, "jornada"),
                 ("Fica instituído o auxílio mensal de R$ 300,00 às famílias.", {}, "impacto")]
        for texto, ctx, regra in casos:
            self.assertIn(regra, ids(texto, **ctx), texto)

    def test_nao_acusa(self):
        for texto, ctx in [
            ("É vedada a pena de morte e a prisão perpétua.", {}),
            ("É vedada a discriminação por motivo de culto ou manifestação religiosa.", {}),
            ("A multa será aplicada após processo administrativo, sem prejuízo da ampla defesa.", {}),
            ("A manifestação independe de autorização.", {}),
            ("Não haverá censura prévia.", {}),
            ("É vedado o ingresso em domicílio sem mandado judicial.", {}),
            ("A jornada de trabalho não excederá 40 horas semanais.", {}),
            ("Ficam isentos da taxa de inscrição em concurso os doadores de sangue.", {}),
            ("Fica proibida a discriminação contra mulheres e pessoas com deficiência.", {}),
            ("Constitui crime maltratar animais. Pena: detenção de um ano.", {}),
            ("O Poder Executivo regulamentará esta Lei.", {}),
            ("Fica criada a Secretaria de Esportes, com cinco cargos.", {"iniciativa": "executivo"}),
            ("Terão direito ao programa famílias com renda de até dois salários mínimos.", {})]:
            self.assertEqual(ids(texto, **ctx), set(), texto)


class Extracao(unittest.TestCase):
    def test_justificativa_fica_fora_e_lei_citada_nao_vira_artigo(self):
        d = interpretar("PROJETO DE LEI Nº 1/2026\nAutor: Senador X\nAltera a Lei.\nO Congresso Nacional decreta:\n"
                        "Art. 1º A Lei passa a vigorar com:\nArt. 121 Matar alguém.\nArt. 2º Entra em vigor hoje.\n"
                        "JUSTIFICAÇÃO\nArt. 3º pena de morte é proibida.")
        self.assertEqual([a["numero"] for a in d["artigos"]], [1, 2])
        self.assertIn("Art. 121", d["artigos"][0]["texto"])
        self.assertEqual((d["esfera"], d["iniciativa"], d["tipo"]), ("federal", "parlamentar", "PL"))


class Quantico(unittest.TestCase):
    def test_swap_test(self):
        g = np.random.default_rng(1)
        for _ in range(20):
            a, b = g.normal(size=(2, 64))
            a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
            self.assertAlmostEqual(quantico.swap_test(a, b), (1 + (a @ b) ** 2) / 2)

    def test_grover(self):
        r = quantico.grover([3])
        self.assertEqual(r["otimo"], 3)
        self.assertAlmostEqual(r["curva"][3], 0.9613, places=3)
        self.assertAlmostEqual(sum(r["distribuicao"]), 1)


class Pix(unittest.TestCase):
    def test_crc_e_campos(self):
        self.assertEqual(pix.crc16("123456789"), "29B1")
        c = pix.copia_e_cola()
        self.assertEqual(pix.crc16(c[:-4]), c[-4:])
        self.assertIn("0120inforpop@hotmail.com", c)
        self.assertIn("5406100.00", c)


class Atualizador(unittest.TestCase):
    def test_divide_e_ignora_riscado(self):
        d = dividir("<p>Art. 5º Todos são iguais perante a lei:</p><p>XLVI-A - texto novo; (Incluído pela EC 142)</p>"
                    "<p>§ 1º As normas têm aplicação imediata.</p><p><strike>Art. 6o Redação antiga revogada.</strike></p>"
                    "<p>Art. 164-B. Os Poderes devem agir.</p><p>Parágrafo único. Regra única.</p><p>§ 8º-A. Polícia municipal.</p>"
                    "<p>Art. 250. Último artigo da parte.</p><p>ATO DAS DISPOSIÇÕES CONSTITUCIONAIS TRANSITÓRIAS</p><p>Art. 113. A proposição legislativa.</p>")
        self.assertEqual(set(d), {"art.5.caput", "art.5.XLVI-A", "art.5.§1", "art.164-B.caput", "art.164-B.§único",
                                  "art.164-B.§8-A", "art.250.caput", "adct.113"})
        self.assertEqual(d["art.5.XLVI-A"], "texto novo;")


class Web(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def enviar(self, conteudo, **campos):
        return self.c.post("/api/analisar", data={"pdf": (io.BytesIO(conteudo), "x.pdf"), **campos})

    def test_pagina(self):
        h = self.c.get("/").get_data(as_text=True)
        for t in ("Contribuição Voluntária", "Computação Clássica", "Computação Quântica", "55 21 99961-8643"):
            self.assertIn(t, h)

    def test_exemplos(self):
        esperado = {"municipal-com-vicios": "inconstitucional", "federal-com-vicios": "inconstitucional", "municipal-sem-vicios": "constitucional"}
        for nome, codigo in esperado.items():
            r = self.enviar((RAIZ / "exemplos" / f"{nome}.pdf").read_bytes())
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.json["veredito"]["codigo"], codigo)

    def test_erros(self):
        self.assertEqual(self.c.post("/api/analisar").status_code, 400)
        self.assertEqual(self.enviar(b"nao sou pdf").status_code, 422)
        self.assertEqual(self.enviar(b"%PDF-1.4 quebrado").status_code, 422)
        self.assertEqual(self.c.get("/exemplos/../app.py").status_code, 404)


if __name__ == "__main__":
    unittest.main()
