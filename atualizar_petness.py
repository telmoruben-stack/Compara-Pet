
import os
import re
import json
import requests

from bs4 import BeautifulSoup
from supabase import create_client
from datetime import datetime, timezone


# ==========================================
# CONFIGURAÇÃO
# ==========================================

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_ROLE_KEY"]

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

LOJA = "Petness"

PRODUTOS = [
    {
        "nome": "Frontpro",
        "pesquisa": "%frontpro%",
        "url": "https://petness.pt/caes/frontpro/pr-524993",
        "variante": "1 comprimido"
    },
    {
        "nome": "Seresto",
        "pesquisa": "%seresto%",
        "url": "https://petness.pt/caes/seresto/seresto-colar-antiparasitario-117832",
        "variante": "38 cm"
    }
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/131.0 Safari/537.36"
    ),
    "Accept-Language": "pt-PT,pt;q=0.9"
}


# ==========================================
# EXTRAÇÃO DE PREÇOS
# ==========================================

def converter_preco(texto):
    texto = texto.replace("\xa0", " ").strip()

    match = re.search(
        r"(\d{1,4}(?:\.\d{3})*,\d{2})\s*€|€\s*(\d{1,4}(?:\.\d{3})*,\d{2})",
        texto
    )

    if not match:
        return None

    valor = (match.group(1) or match.group(2))
    return float(valor.replace(".", "").replace(",", "."))


def obter_preco(url, variante):
    print(f"Consultando: {url}")

    resposta = requests.get(
        url,
        headers=HEADERS,
        timeout=30
    )

    resposta.raise_for_status()

    soup = BeautifulSoup(resposta.text, "html.parser")

    # Procura a variante exata na página.
    if variante == "1 comprimido":
        padrao = re.compile(
            r"^\s*1\s*comprimido\s*$",
            re.IGNORECASE
        )
    elif variante == "38 cm":
        padrao = re.compile(
            r"38\s*cm\s*/\s*Pequeno",
            re.IGNORECASE
        )
    else:
        raise Exception("Variante não configurada.")

    candidatos = []

    for elemento in soup.find_all(string=padrao):
        atual = elemento.parent

        # Procura o preço no elemento da variante,
        # evitando recolher preços de outras variantes.
        for _ in range(5):
            if atual is None:
                break

            texto = atual.get_text(" ", strip=True)

            precos = re.findall(
                r"(?<![\d.,])(?:\d{1,4}(?:\.\d{3})*,\d{2})\s*€|"
                r"€\s*(?:\d{1,4}(?:\.\d{3})*,\d{2})",
                texto
            )

            if len(precos) == 1:
                preco = converter_preco(precos[0])

                if preco is not None and preco > 0:
                    candidatos.append(preco)
                    break

            atual = atual.parent

    # Não escolhe arbitrariamente se existirem
    # preços diferentes para a mesma variante.
    candidatos = list(set(candidatos))

    if len(candidatos) != 1:
        raise Exception(
            f"Não foi possível identificar um preço único "
            f"para {variante}. Encontrados: {candidatos}"
        )

    return candidatos[0]


# ==========================================
# ATUALIZAÇÃO NO SUPABASE
# ==========================================

def atualizar_produto(item, loja_id):

    print(f"\nA consultar {item['nome']} na Petness...")

    preco = obter_preco(
        item["url"],
        item["variante"]
    )

    if preco is None or preco <= 0:
        raise Exception("Preço inválido.")

    print(f"Preço encontrado: {preco:.2f} EUR")

    # Procurar produto existente
    produtos = supabase.table("products").select(
        "id, name"
    ).eq(
        "active", True
    ).ilike(
        "name", item["pesquisa"]
    ).execute()

    if len(produtos.data) != 1:
        raise Exception(
            f"Esperava encontrar exatamente um produto "
            f"no Supabase: {item['nome']}. "
            f"Encontrados: {len(produtos.data)}"
        )

    produto = produtos.data[0]

    # Procurar oferta existente da Petness
    ofertas = supabase.table("offers").select(
        "id, price, in_stock"
    ).eq(
        "product_id", produto["id"]
    ).eq(
        "store_id", loja_id
    ).execute()

    if len(ofertas.data) != 1:
        raise Exception(
            f"Esperava encontrar exatamente uma oferta "
            f"Petness para {item['nome']}. "
            f"Encontradas: {len(ofertas.data)}"
        )

    oferta = ofertas.data[0]

    agora = datetime.now(timezone.utc).isoformat()

    # Atualizar preço sem alterar stock
    supabase.table("offers").update({
        "price": preco,
        "currency": "EUR",
        "checked_at": agora
    }).eq(
        "id", oferta["id"]
    ).execute()

    # Guardar histórico
    supabase.table("price_history").insert({
        "offer_id": oferta["id"],
        "price": preco,
        "recorded_at": agora
    }).execute()

    print(f"Produto atualizado: {produto['name']}")
    print(f"Novo preço: {preco:.2f} EUR")
    print("Histórico registado.")


# ==========================================
# EXECUÇÃO PRINCIPAL
# ==========================================

def main():

    print("================================")
    print(" COMPARAPET - ATUALIZAÇÃO PETNESS")
    print("================================")

    lojas = supabase.table("stores").select(
        "id, name"
    ).eq(
        "name", LOJA
    ).execute()

    if len(lojas.data) != 1:
        raise Exception(
            "Esperava encontrar exatamente uma loja Petness."
        )

    loja_id = lojas.data[0]["id"]

    erros = []

    for item in PRODUTOS:
        try:
            atualizar_produto(item, loja_id)

        except Exception as erro:
            mensagem = f"{item['nome']}: {erro}"
            erros.append(mensagem)
            print(f"ERRO: {mensagem}")

    print("\n================================")

    if erros:
        print("ATUALIZAÇÃO TERMINADA COM ERROS:")
        for erro in erros:
            print(erro)
        raise Exception("Nem todos os produtos foram atualizados.")

    print("TODOS OS PRODUTOS FORAM ATUALIZADOS!")
    print("================================")


if __name__ == "__main__":
    main()
