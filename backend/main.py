from datetime import datetime

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from backend.destinos import exibir_continentes, lugares
from backend.database import (
    criar_tabela_usuarios,
    criar_tabela_compras,
    cadastrar_usuario,
    buscar_usuario,
    registrar_compra,
    buscar_compra
)
from backend.voos import (
    CLASSES,
    TIPOS_DE_VIAGEM,
    campos_da_busca,
    descrever_busca,
    escolher_voo,
    formatar_preco,
    gerar_voos,
    montar_consulta,
    validar_busca
)

app = FastAPI()
app.mount("/frontend", StaticFiles(directory="frontend"), name="frontend")

templates = Jinja2Templates(directory="frontend")

criar_tabela_usuarios()
criar_tabela_compras()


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


FORMAS_DE_PAGAMENTO = {
    "cartao": "Cartão de crédito (simulado)",
    "pix": "Pix (simulado)",
    "boleto": "Boleto (simulado)"
}


def mostrar_erro(request, mensagem, status_code=400):
    return templates.TemplateResponse(
        request=request,
        name="resultados.html",
        context={"erro": mensagem, "busca": None, "voos": [], "consulta": ""},
        status_code=status_code
    )


def carregar_voo_escolhido(parametros):
    busca, erro = validar_busca(parametros)

    if erro:
        return None, None, erro

    voo = escolher_voo(busca, parametros.get("voo", ""))

    if voo is None:
        return None, None, "Voo não encontrado. Faça a busca novamente."

    return busca, voo, None


def mostrar_pagamento(request, busca, voo, erro=None, status_code=200):
    return templates.TemplateResponse(
        request=request,
        name="pagamento.html",
        context={
            "busca": descrever_busca(busca),
            "voo": voo,
            "campos": campos_da_busca(busca, voo["id"]),
            "consulta_voo": montar_consulta(busca, voo["id"]),
            "formas": FORMAS_DE_PAGAMENTO,
            "erro": erro
        },
        status_code=status_code
    )


@app.get("/buscar-passagens", response_class=HTMLResponse)
def buscar_passagens(request: Request):
    busca, erro = validar_busca(request.query_params)

    if erro:
        return mostrar_erro(request, erro)

    return templates.TemplateResponse(
        request=request,
        name="resultados.html",
        context={
            "erro": None,
            "busca": descrever_busca(busca),
            "voos": gerar_voos(busca),
            "consulta": montar_consulta(busca)
        }
    )


@app.get("/confirmar_compra.html", response_class=HTMLResponse)
def pagina_confirmar_compra(request: Request):
    busca, voo, erro = carregar_voo_escolhido(request.query_params)

    if erro:
        return mostrar_erro(request, erro)

    return templates.TemplateResponse(
        request=request,
        name="confirmar_compra.html",
        context={
            "busca": descrever_busca(busca),
            "voo": voo,
            "consulta": montar_consulta(busca),
            "consulta_voo": montar_consulta(busca, voo["id"])
        }
    )


@app.get("/pagamento.html", response_class=HTMLResponse)
def pagina_pagamento(request: Request):
    busca, voo, erro = carregar_voo_escolhido(request.query_params)

    if erro:
        return mostrar_erro(request, erro)

    return mostrar_pagamento(request, busca, voo)


@app.post("/pagamento")
def finalizar_pagamento(
    request: Request,
    origem: str = Form(""),
    destino: str = Form(""),
    data_ida: str = Form("", alias="data-ida"),
    data_volta: str = Form("", alias="data-volta"),
    classe: str = Form(""),
    passageiros: str = Form(""),
    tipo_viagem: str = Form("", alias="tipo-viagem"),
    voo: str = Form(""),
    forma_pagamento: str = Form(""),
    aceite: str = Form("")
):
    parametros = {
        "origem": origem,
        "destino": destino,
        "data-ida": data_ida,
        "data-volta": data_volta,
        "classe": classe,
        "passageiros": passageiros,
        "tipo-viagem": tipo_viagem,
        "voo": voo
    }

    busca, voo_escolhido, erro = carregar_voo_escolhido(parametros)

    if erro:
        return mostrar_erro(request, erro)

    if forma_pagamento not in FORMAS_DE_PAGAMENTO:
        return mostrar_pagamento(
            request, busca, voo_escolhido,
            "Escolha uma forma de pagamento.", 400
        )

    if aceite != "sim":
        return mostrar_pagamento(
            request, busca, voo_escolhido,
            "Confirme que você entende que este pagamento é apenas uma demonstração.", 400
        )

    codigo = registrar_compra({
        "origem": busca["origem"],
        "destino": busca["destino"],
        "tipo_viagem": busca["tipo_viagem"],
        "data_ida": busca["data_ida"].isoformat(),
        "data_volta": busca["data_volta"].isoformat() if busca["data_volta"] else None,
        "classe": busca["classe"],
        "passageiros": busca["passageiros"],
        "preco_total_centavos": voo_escolhido["preco_total_centavos"],
        "forma_pagamento": FORMAS_DE_PAGAMENTO[forma_pagamento],
        "voo": voo_escolhido
    })

    if codigo is None:
        return mostrar_erro(
            request, "Não foi possível registrar a compra. Tente novamente.", 500
        )

    return RedirectResponse(
        url=f"/compra_concluida.html?codigo={codigo}", status_code=303
    )


@app.get("/compra_concluida.html", response_class=HTMLResponse)
def pagina_compra_concluida(request: Request, codigo: str = ""):
    compra = buscar_compra(codigo)

    if compra is None:
        return mostrar_erro(request, "Compra não encontrada.", 404)

    return templates.TemplateResponse(
        request=request,
        name="compra_concluida.html",
        context={
            "compra": compra,
            "voo": compra["voo"],
            "total": formatar_preco(compra["preco_total_centavos"]),
            "tipo_texto": TIPOS_DE_VIAGEM[compra["tipo_viagem"]],
            "classe_texto": CLASSES[compra["classe"]],
            "data_da_compra": datetime.fromisoformat(compra["criada_em"]).strftime("%d/%m/%Y %H:%M")
        }
    )
