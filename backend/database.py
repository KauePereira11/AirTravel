import hashlib
import hmac
import json
import os
import secrets
import shutil
import sqlite3
from datetime import datetime

ITERACOES = 600000


def conectar_banco():
    conexao = sqlite3.connect("airtravel.db")
    return conexao


def gerar_hash(senha):
    salt = os.urandom(16)
    hash_senha = hashlib.pbkdf2_hmac(
        "sha256", senha.encode("utf-8"), salt, ITERACOES
    )
    return salt.hex() + "$" + hash_senha.hex()


def senha_ja_protegida(senha_guardada):
    if len(senha_guardada) != 97 or senha_guardada[32] != "$":
        return False

    try:
        bytes.fromhex(senha_guardada[:32])
        bytes.fromhex(senha_guardada[33:])
    except ValueError:
        return False

    return True


def verificar_senha(senha, senha_guardada):
    if not senha_ja_protegida(senha_guardada):
        return False

    salt = bytes.fromhex(senha_guardada[:32])
    hash_guardado = senha_guardada[33:]

    hash_senha = hashlib.pbkdf2_hmac(
        "sha256", senha.encode("utf-8"), salt, ITERACOES
    )

    return hmac.compare_digest(hash_senha.hex(), hash_guardado)


def criar_tabela_usuarios():
    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL,
            senha TEXT NOT NULL,
            cpf TEXT NOT NULL,
            telefone TEXT NOT NULL
        )
    """)

    conexao.commit()
    conexao.close()

    atualizar_banco_antigo()


def atualizar_banco_antigo():
    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute("""
        SELECT name FROM sqlite_master
        WHERE type = 'index' AND name = 'indice_email_unico'
    """)
    indice_existe = cursor.fetchone() is not None

    cursor.execute("SELECT senha FROM usuarios")
    senhas = [linha[0] for linha in cursor.fetchall()]
    senhas_sem_hash = [s for s in senhas if not senha_ja_protegida(s)]

    if indice_existe and not senhas_sem_hash:
        conexao.close()
        return

    if not senhas:
        cursor.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS indice_email_unico
            ON usuarios (email)
        """)
        conexao.commit()
        conexao.close()
        return

    conexao.close()

    shutil.copy("airtravel.db", "airtravel_backup.db")

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute("UPDATE usuarios SET email = LOWER(TRIM(email))")

    cursor.execute("""
        DELETE FROM usuarios
        WHERE id NOT IN (SELECT MAX(id) FROM usuarios GROUP BY email)
    """)
    emails_repetidos_removidos = cursor.rowcount

    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS indice_email_unico
        ON usuarios (email)
    """)

    senhas_protegidas = 0

    cursor.execute("SELECT id, senha FROM usuarios")
    for id_usuario, senha in cursor.fetchall():
        if not senha_ja_protegida(senha):
            cursor.execute(
                "UPDATE usuarios SET senha = ? WHERE id = ?",
                (gerar_hash(senha), id_usuario)
            )
            senhas_protegidas += 1

    conexao.commit()
    conexao.close()

    print("Banco de dados atualizado:")
    print(f"- {emails_repetidos_removidos} cadastro(s) com e-mail repetido removido(s)")
    print(f"- {senhas_protegidas} senha(s) protegida(s) com hash")
    print("- copia de seguranca salva em airtravel_backup.db")


def cadastrar_usuario(email, senha, cpf, telefone):
    email = email.strip().lower()
    senha_protegida = gerar_hash(senha)

    conexao = conectar_banco()
    cursor = conexao.cursor()

    try:
        cursor.execute("""
            INSERT INTO usuarios (email, senha, cpf, telefone)
            VALUES (?, ?, ?, ?)
        """, (email, senha_protegida, cpf, telefone))

        conexao.commit()
        cadastrado = True

    except sqlite3.IntegrityError:
        cadastrado = False

    conexao.close()

    return cadastrado


def listar_usuarios():
    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute("SELECT * FROM usuarios")
    usuarios = cursor.fetchall()

    conexao.close()

    return usuarios


def buscar_usuario(email, senha):
    email = email.strip().lower()

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute("SELECT * FROM usuarios WHERE email = ?", (email,))
    usuario = cursor.fetchone()

    conexao.close()

    if usuario and verificar_senha(senha, usuario[2]):
        return usuario

    return None


def criar_tabela_compras():
    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS compras (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT NOT NULL UNIQUE,
            origem TEXT NOT NULL,
            destino TEXT NOT NULL,
            tipo_viagem TEXT NOT NULL,
            data_ida TEXT NOT NULL,
            data_volta TEXT,
            classe TEXT NOT NULL,
            passageiros INTEGER NOT NULL,
            preco_total_centavos INTEGER NOT NULL,
            forma_pagamento TEXT NOT NULL,
            status TEXT NOT NULL,
            criada_em TEXT NOT NULL,
            detalhes TEXT NOT NULL
        )
    """)

    conexao.commit()
    conexao.close()


def registrar_compra(dados):
    conexao = conectar_banco()
    cursor = conexao.cursor()

    codigo = None

    for _ in range(5):
        tentativa = "AT-" + secrets.token_hex(4).upper()

        try:
            cursor.execute("""
                INSERT INTO compras (
                    codigo, origem, destino, tipo_viagem, data_ida, data_volta,
                    classe, passageiros, preco_total_centavos, forma_pagamento,
                    status, criada_em, detalhes
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                tentativa,
                dados["origem"],
                dados["destino"],
                dados["tipo_viagem"],
                dados["data_ida"],
                dados["data_volta"],
                dados["classe"],
                dados["passageiros"],
                dados["preco_total_centavos"],
                dados["forma_pagamento"],
                "Confirmada (demonstração)",
                datetime.now().isoformat(timespec="seconds"),
                json.dumps(dados["voo"], ensure_ascii=False),
            ))

            conexao.commit()
            codigo = tentativa
            break

        except sqlite3.IntegrityError:
            conexao.rollback()

    conexao.close()

    return codigo


def buscar_compra(codigo):
    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute("""
        SELECT codigo, origem, destino, tipo_viagem, data_ida, data_volta,
               classe, passageiros, preco_total_centavos, forma_pagamento,
               status, criada_em, detalhes
        FROM compras
        WHERE codigo = ?
    """, (codigo.strip().upper(),))

    linha = cursor.fetchone()

    conexao.close()

    if linha is None:
        return None

    return {
        "codigo": linha[0],
        "origem": linha[1],
        "destino": linha[2],
        "tipo_viagem": linha[3],
        "data_ida": linha[4],
        "data_volta": linha[5],
        "classe": linha[6],
        "passageiros": linha[7],
        "preco_total_centavos": linha[8],
        "forma_pagamento": linha[9],
        "status": linha[10],
        "criada_em": linha[11],
        "voo": json.loads(linha[12]),
    }
