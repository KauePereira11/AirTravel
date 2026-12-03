from html import escape

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from backend.destinos import exibir_continentes, lugares
from backend.database import (
    criar_tabela_usuarios,
    cadastrar_usuario,
    buscar_usuario
)

app = FastAPI()
app.mount("/frontend", StaticFiles(directory="frontend"), name="frontend")

templates = Jinja2Templates(directory="frontend")

criar_tabela_usuarios()


@app.get("/")
def pagina_inicial():
    return RedirectResponse(url="/frontend/index.html")


@app.post("/cadastro")
def cadastro(
    email: str = Form(...),
    senha: str = Form(...),
    cpf: str = Form(...),
    telefone: str = Form(...)
):
    email = email.strip()

    if "@" not in email:
        return HTMLResponse(
            "<h2>E-mail inválido.</h2>"
            '<a href="/frontend/cadastro.html">Voltar</a>',
            status_code=400
        )

    if len(senha) < 6:
        return HTMLResponse(
            "<h2>A senha precisa ter pelo menos 6 caracteres.</h2>"
            '<a href="/frontend/cadastro.html">Voltar</a>',
            status_code=400
        )

    if not (cpf.isdigit() and len(cpf) == 11):
        return HTMLResponse(
            "<h2>CPF inválido. Digite exatamente 11 números.</h2>"
            '<a href="/frontend/cadastro.html">Voltar</a>',
            status_code=400
        )

    if not (telefone.isdigit() and len(telefone) == 11):
        return HTMLResponse(
            "<h2>Telefone inválido. Digite 11 números (DDD + número).</h2>"
            '<a href="/frontend/cadastro.html">Voltar</a>',
            status_code=400
        )

    cadastrado = cadastrar_usuario(email, senha, cpf, telefone)

    if not cadastrado:
        return HTMLResponse(
            "<h2>Este e-mail já está cadastrado.</h2>"
            '<a href="/frontend/login.html">Fazer login</a> | '
            '<a href="/frontend/cadastro.html">Voltar</a>',
            status_code=400
        )

    return RedirectResponse(url="/frontend/login.html", status_code=303)


@app.post("/login")
def login(email: str = Form(...), senha: str = Form(...)):
    usuario = buscar_usuario(email, senha)

    if usuario:
        return RedirectResponse(url="/destinos.html", status_code=303)

    return RedirectResponse(url="/frontend/login.html?erro=1", status_code=303)


@app.get("/destinos.html", response_class=HTMLResponse)
def pagina_destinos(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="destinos.html",
        context={
            "continentes": exibir_continentes()
        }
    )


@app.get("/destino.html", response_class=HTMLResponse)
def pagina_destino(request: Request, destino: str = ""):
    dados = lugares.get(destino)

    if dados is None:
        return HTMLResponse("Destino não encontrado", status_code=404)

    texto = dados["Por que conhecer"]

    descricao = texto.split("Pontos turísticos:")[0].strip()

    atracoes = texto.split("Pontos turísticos:")[1].split("Curiosidade:")[0]

    atracoes = [
        linha.split("-", 1)[1].strip()
        for linha in atracoes.splitlines()
        if linha.strip() and linha.strip()[0].isdigit()
    ]

    curiosidades = texto.split("Curiosidade:")[1].strip()

    return templates.TemplateResponse(
        request=request,
        name="destino.html",
        context={
            "destino": {
                "nome": destino,
                "descricao": descricao,
                "atracoes": atracoes,
                "curiosidades": curiosidades,
            }
        }
    )


@app.get("/pagamento.html", response_class=HTMLResponse)
def pagina_pagamento(request: Request):
    dados_voo = {
        "companhia": request.query_params.get("companhia", ""),
        "origem": request.query_params.get("origem", ""),
        "destino": request.query_params.get("destino", ""),
        "preco": request.query_params.get("preco", ""),
        "ida": request.query_params.get("ida", ""),
        "volta": request.query_params.get("volta", ""),
        "classe": request.query_params.get("classe", ""),
        "passageiros": request.query_params.get("passageiros", ""),
        "horario": request.query_params.get("horario", "")
    }

    return templates.TemplateResponse(
        request=request,
        name="pagamento.html",
        context={"voo": dados_voo}
    )


@app.get("/buscar-passagens", response_class=HTMLResponse)
def buscar_passagens(request: Request):
    origem = escape(request.query_params.get("origem", "").strip())
    destino = escape(request.query_params.get("destino", "").strip())
    data_ida = escape(request.query_params.get("data-ida", ""))
    data_volta = escape(request.query_params.get("data-volta", ""))
    classe = escape(request.query_params.get("classe", "economica"))
    passageiros = escape(request.query_params.get("passageiros", "1"))

    if not origem or not destino:
        return HTMLResponse(
            "<h2>Preencha a origem e o destino.</h2>"
            '<a href="/frontnd/imagenscompra.html">Voltar</a>',
            status_code=400
        )

    return f"""
    <!DOCTYPE html>
    <html lang="pt-BR">
    <head>
        <meta charset="UTF-8">
        <title>Voos encontrados - AirTravel</title>
    </head>
    <body>
        <h1>Voos encontrados</h1>
        <p>Origem: {origem}</p>
        <p>Destino: {destino}</p>
        <p>Data de ida: {data_ida or "Não informada"}</p>
        <p>Data de volta: {data_volta or "Não informada"}</p>
        <p>Classe: {classe}</p>
        <p>Passageiros: {passageiros}</p>

        <h2>Opções de voos</h2>
        <p>AirTravel Express — 08:00 — R$ 850,00</p>
        <p>Voo Nacional — 13:30 — R$ 1.120,00</p>
        <p>Conexão Aérea — 19:15 — R$ 980,00</p>
    
        <a href="/frontnd/imagenscompra.html">Voltar à busca</a>
    </body>
    </html>
    """