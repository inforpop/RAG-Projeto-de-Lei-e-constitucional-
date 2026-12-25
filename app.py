"""RAG Projeto de Lei: anexe um PDF e veja se há indícios de inconstitucionalidade."""
import logging
import os
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_from_directory
from markupsafe import Markup

import pix
from rag.extrator import ErroPDF
from rag.motor import Motor
from rag.parecer import ia_disponivel

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 15 * 1024 * 1024
app.json.ensure_ascii = False
RAIZ = Path(__file__).resolve().parent
EXEMPLOS = {
    "municipal-com-vicios.pdf": "🏛️ Municipal com vícios",
    "federal-com-vicios.pdf": "🇧🇷 Federal com vícios",
    "municipal-sem-vicios.pdf": "♿ Municipal sem vícios",
}
motor = Motor()
PIX = pix.copia_e_cola()
PIX_SVG = Markup(pix.qrcode_svg(PIX))


@app.get("/")
def inicio():
    return render_template("index.html", pix_codigo=PIX, pix_svg=PIX_SVG, fonte=motor.fonte,
                           total=len(motor.docs), exemplos=EXEMPLOS, ia=ia_disponivel())


@app.post("/api/analisar")
def analisar():
    arquivo = request.files.get("pdf")
    if not arquivo or not arquivo.filename:
        return jsonify(erro="Anexe um arquivo PDF."), 400
    try:
        resultado = motor.analisar(arquivo.read(), request.form.get("esfera", ""),
                                   request.form.get("iniciativa", ""), request.form.get("ia") == "1")
    except ErroPDF as erro:
        return jsonify(erro=str(erro)), 422
    except Exception:
        logging.exception("Falha na análise")
        return jsonify(erro="Erro interno ao analisar o PDF. Tente novamente."), 500
    return jsonify(resultado)


@app.get("/exemplos/<nome>")
def exemplo(nome):
    return send_from_directory(RAIZ / "exemplos", nome, mimetype="application/pdf")


@app.get("/saude")
def saude():
    return jsonify(ok=True, dispositivos=len(motor.docs), fonte=motor.fonte)


@app.errorhandler(413)
def grande(_):
    return jsonify(erro="O PDF passa do limite de 15 MB."), 413


@app.after_request
def seguranca(resposta):
    resposta.headers["X-Content-Type-Options"] = "nosniff"
    resposta.headers["Content-Security-Policy"] = ("default-src 'self'; style-src 'self' 'unsafe-inline'; "
                                                   "img-src 'self' data:; frame-ancestors 'self'")
    return resposta


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)))
