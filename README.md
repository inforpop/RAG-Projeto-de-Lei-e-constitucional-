# ⚖️ RAG Projeto de Lei: é constitucional?

Anexe um Projeto de Lei em PDF. O sistema busca os dispositivos relacionados na Constituição, aponta indícios de
inconstitucionalidade formal e material e monta um parecer preliminar, em um dashboard Flask com duas abas:
**Computação Clássica** e **Computação Quântica**.

> ⚠️ Triagem automática. Não substitui parecer jurídico, a CCJ nem o STF.

## 🚀 Rodar no Windows
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python atualizar_constituicao.py
python app.py
```
Abra http://127.0.0.1:5000. No Linux, ative com `source .venv/bin/activate`.

## 📚 Base de conhecimento
- `dados/constituicao_base.txt`: 145 sínteses de dispositivos, conferidas quanto às ECs 139 a 143/2026.
- `python atualizar_constituicao.py`: baixa o texto oficial do Planalto. Se a página não for reconhecida, nada muda.
  Alternativa: salve a página pelo navegador e use `--arquivo pagina.html`.
- As **regras jurídicas** ficam em `rag/regras.py` e não mudam com o download. Revise-as quando a Constituição mudar.

## 🧠 Como funciona
1. 📄 `rag/extrator.py`: lê o PDF, separa os artigos e detecta esfera e iniciativa. A justificativa não é avaliada.
2. 💻 `rag/classico.py`: recupera dispositivos com TF-IDF.
3. ⚖️ `rag/regras.py`: verifica competência, iniciativa, lei complementar, tributos e direitos fundamentais.
4. ⚛️ `rag/quantico.py`: SWAP test (13 qubits) e busca de Grover (4 qubits), em simulador.
5. 🧾 `rag/parecer.py`: monta o parecer. Com `ANTHROPIC_API_KEY` definida, aparece a opção de parecer pelo Claude.

O índice de 0 a 100 é uma soma ponderada dos indícios, **não** uma probabilidade.

## 💛 Pix
QR Code estático de R$ 100,00 para `inforpop@hotmail.com`. Para mudar: variáveis `PIX_CHAVE`, `PIX_NOME`, `PIX_CIDADE`, `PIX_VALOR`.

## 🟣 Heroku
```
git init && git add . && git commit -m "RAG Projeto de Lei"
heroku create
git push heroku HEAD:main
```
O disco do Heroku é temporário. Para usar o texto oficial lá, retire `dados/constituicao_oficial.json` do `.gitignore` e inclua o arquivo no commit.

## 🖥️ VPS Ubuntu 24.04 (exemplo: projetodelei.inforpop.com)
Crie antes a entrada DNS do subdomínio para o IP da VPS. Envie a pasta para `/var/www/rag-projeto-de-lei` e rode:
```
cd /var/www/rag-projeto-de-lei
sudo apt install -y python3-venv nginx certbot python3-certbot-nginx
sudo python3 -m venv .venv
sudo .venv/bin/pip install -r requirements.txt
sudo .venv/bin/python atualizar_constituicao.py
sudo cp implantacao/projetodelei.service /etc/systemd/system/
sudo systemctl enable --now projetodelei
sudo cp implantacao/projetodelei.nginx /etc/nginx/sites-available/projetodelei
sudo ln -s /etc/nginx/sites-available/projetodelei /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d projetodelei.inforpop.com
```
O serviço usa a porta interna 8021; troque nos dois arquivos se ela já estiver ocupada.

## 🧪 Testes
`python -m unittest discover testes`. Os PDFs de `exemplos/` são fictícios (`gerar_exemplos.py`, requer `reportlab`).

## 📞 Meus Contatos
🌐 [www.inforpop.com](https://www.inforpop.com) · 📱 [55 21 99961-8643](https://wa.me/5521999618643) · ✉️ inforpop@hotmail.com ·
🔗 [Pedro Paulo Ribeiro](https://www.linkedin.com/in/pedro-paulo-ribeiro-pcd-1451498/)
