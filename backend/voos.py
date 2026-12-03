import hashlib
import unicodedata
from datetime import date, datetime, timedelta
from urllib.parse import urlencode

COMPANHIAS = [
    ("Demo Air", "DA"),
    ("Horizonte Demo", "HD"),
    ("Cometa Demo", "CD"),
    ("Aurora Demo", "AD"),
]

HORAS_DE_SAIDA = [6, 9, 12, 16, 20]
CLASSES = {"economica": "Econômica", "executiva": "Executiva"}
TIPOS_DE_VIAGEM = {"ida": "Somente ida", "ida-volta": "Ida e volta"}
MAXIMO_DE_DIAS = 365
MAXIMO_DE_PASSAGEIROS = 9


def limpar_espacos(texto):
    return " ".join(texto.split())


def normalizar(texto):
    decomposto = unicodedata.normalize("NFKD", texto)
    sem_acentos = "".join(c for c in decomposto if not unicodedata.combining(c))
    return " ".join(sem_acentos.casefold().split())


def ler_data(texto):
    if len(texto) != 10:
        return None

    try:
        return datetime.strptime(texto, "%Y-%m-%d").date()
    except ValueError:
        return None


def formatar_data(data):
    return data.strftime("%d/%m/%Y")


def formatar_preco(centavos):
    reais, resto = divmod(centavos, 100)
    texto = f"{reais:,}".replace(",", ".")
    return f"R$ {texto},{resto:02d}"


def formatar_duracao(minutos):
    horas, resto = divmod(minutos, 60)
    return f"{horas}h {resto:02d}min"


def validar_busca(parametros, hoje=None):
    hoje = hoje or date.today()
    limite = hoje + timedelta(days=MAXIMO_DE_DIAS)

    origem = limpar_espacos(parametros.get("origem", ""))
    destino = limpar_espacos(parametros.get("destino", ""))
    texto_ida = parametros.get("data-ida", "").strip()
    texto_volta = parametros.get("data-volta", "").strip()
    classe = parametros.get("classe", "economica").strip()
    texto_passageiros = parametros.get("passageiros", "1").strip()
    tipo_viagem = parametros.get("tipo-viagem", "").strip()

    if not origem:
        return None, "Informe a cidade de origem."

    if not destino:
        return None, "Informe o destino."

    if len(origem) > 60 or len(destino) > 60:
        return None, "Origem e destino devem ter no máximo 60 caracteres."

    if normalizar(origem) == normalizar(destino):
        return None, "A origem e o destino não podem ser iguais."

    if tipo_viagem == "":
        tipo_viagem = "ida-volta" if texto_volta else "ida"

    if tipo_viagem not in TIPOS_DE_VIAGEM:
        return None, "Tipo de viagem inválido."

    data_ida = ler_data(texto_ida)

    if data_ida is None:
        return None, "Informe uma data de ida válida."

    if data_ida < hoje:
        return None, "A data de ida não pode ser anterior a hoje."

    if data_ida > limite:
        return None, "A data de ida deve estar nos próximos 12 meses."

    data_volta = None

    if tipo_viagem == "ida-volta":
        if not texto_volta:
            return None, "Informe a data de volta."

        data_volta = ler_data(texto_volta)

        if data_volta is None:
            return None, "Informe uma data de volta válida."

        if data_volta <= data_ida:
            return None, "A data de volta deve ser depois da data de ida."

        if data_volta > limite:
            return None, "A data de volta deve estar nos próximos 12 meses."

    if classe not in CLASSES:
        return None, "Classe inválida."

    if not (texto_passageiros.isascii() and texto_passageiros.isdigit()):
        return None, "Informe a quantidade de passageiros."

    passageiros = int(texto_passageiros)

    if passageiros < 1 or passageiros > MAXIMO_DE_PASSAGEIROS:
        return None, f"A quantidade de passageiros deve ser de 1 a {MAXIMO_DE_PASSAGEIROS}."

    busca = {
        "origem": origem,
        "destino": destino,
        "tipo_viagem": tipo_viagem,
        "data_ida": data_ida,
        "data_volta": data_volta,
        "classe": classe,
        "passageiros": passageiros,
    }

    return busca, None


def digerir(texto):
    return hashlib.sha256(texto.encode("utf-8")).digest()


def arredondar_para_10_reais(centavos):
    return max(15000, (centavos + 500) // 1000 * 1000)


def calcular_preco_por_pessoa(preco_base, classe):
    if classe == "executiva":
        preco_base = preco_base * 25 // 10

    return arredondar_para_10_reais(preco_base)


def gerar_trechos(origem, destino, data, classe):
    origem_normal = normalizar(origem)
    destino_normal = normalizar(destino)

    rota = digerir("|".join(sorted([origem_normal, destino_normal])))
    duracao_base = 90 + (rota[0] * 3) % 600

    chave = f"{origem_normal}|{destino_normal}|{data.isoformat()}"
    inicio_do_dia = datetime.combine(data, datetime.min.time())

    trechos = []

    for indice, hora in enumerate(HORAS_DE_SAIDA):
        h = digerir(f"{chave}|{indice}")

        escalas = 1 if (h[1] % 3 == 0 and duracao_base >= 150) else 0
        duracao = duracao_base + h[2] % 25 + escalas * (70 + h[3] % 60)

        saida = inicio_do_dia + timedelta(hours=hora, minutes=(h[0] % 12) * 5)
        chegada = saida + timedelta(minutes=duracao)

        preco_base = 12000 + duracao_base * 230
        preco_base = preco_base * (85 + h[4] % 41) // 100

        if escalas:
            preco_base = preco_base * 88 // 100

        if data.weekday() >= 4:
            preco_base = preco_base * 108 // 100

        preco_pessoa = calcular_preco_por_pessoa(preco_base, classe)

        companhia, sigla = COMPANHIAS[h[5] % len(COMPANHIAS)]
        numero = f"{sigla} {1000 + (h[6] * 256 + h[7]) % 9000}"

        trechos.append({
            "origem": origem,
            "destino": destino,
            "data": formatar_data(data),
            "companhia": companhia,
            "numero": numero,
            "saida": saida.strftime("%H:%M"),
            "chegada": chegada.strftime("%H:%M"),
            "dias_a_mais": (chegada.date() - saida.date()).days,
            "duracao": formatar_duracao(duracao),
            "duracao_minutos": duracao,
            "escalas": "1 escala" if escalas else "Voo direto",
            "preco_pessoa": formatar_preco(preco_pessoa),
            "preco_pessoa_centavos": preco_pessoa,
        })

    return trechos


def gerar_voos(busca):
    idas = gerar_trechos(
        busca["origem"], busca["destino"], busca["data_ida"], busca["classe"]
    )

    voltas = []

    if busca["tipo_viagem"] == "ida-volta":
        voltas = gerar_trechos(
            busca["destino"], busca["origem"], busca["data_volta"], busca["classe"]
        )

    voos = []

    for indice, ida in enumerate(idas):
        trechos = [dict(ida, rotulo="Ida")]

        if voltas:
            trechos.append(dict(voltas[indice], rotulo="Volta"))

        por_pessoa = sum(t["preco_pessoa_centavos"] for t in trechos)
        total = por_pessoa * busca["passageiros"]
        companhias = " / ".join(dict.fromkeys(t["companhia"] for t in trechos))

        voos.append({
            "id": indice + 1,
            "trechos": trechos,
            "companhias": companhias,
            "preco_por_pessoa": formatar_preco(por_pessoa),
            "preco_por_pessoa_centavos": por_pessoa,
            "preco_total": formatar_preco(total),
            "preco_total_centavos": total,
        })

    voos.sort(key=lambda voo: (voo["preco_total_centavos"], voo["id"]))

    return voos


def escolher_voo(busca, voo_id):
    voo_id = str(voo_id).strip()

    if not (voo_id.isascii() and voo_id.isdigit()):
        return None

    for voo in gerar_voos(busca):
        if voo["id"] == int(voo_id):
            return voo

    return None


def campos_da_busca(busca, voo_id=None):
    campos = {
        "origem": busca["origem"],
        "destino": busca["destino"],
        "tipo-viagem": busca["tipo_viagem"],
        "data-ida": busca["data_ida"].isoformat(),
    }

    if busca["data_volta"]:
        campos["data-volta"] = busca["data_volta"].isoformat()

    campos["classe"] = busca["classe"]
    campos["passageiros"] = str(busca["passageiros"])

    if voo_id is not None:
        campos["voo"] = str(voo_id)

    return campos


def montar_consulta(busca, voo_id=None):
    return urlencode(campos_da_busca(busca, voo_id))


def descrever_busca(busca):
    volta = busca["data_volta"]

    return {
        "origem": busca["origem"],
        "destino": busca["destino"],
        "tipo_texto": TIPOS_DE_VIAGEM[busca["tipo_viagem"]],
        "ida_e_volta": busca["tipo_viagem"] == "ida-volta",
        "data_ida": formatar_data(busca["data_ida"]),
        "data_volta": formatar_data(volta) if volta else "",
        "classe_texto": CLASSES[busca["classe"]],
        "passageiros": busca["passageiros"],
    }
