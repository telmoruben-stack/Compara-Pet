

import os
import json
import requests
from bs4 import BeautifulSoup
from supabase import create_client
from datetime import datetime, timezone

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_ROLE_KEY"]

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

PRODUTOS = [
    {
        "nome": "Frontpro",
        "pesquisa": "%frontpro%",
        "url": "https://racivet.pt/produto/frontpro-113-mg-2-4-kg/"
    },
    {
        "nome": "Seresto",
        "pesquisa": "%seresto%",
        "url": "https://racivet.pt/produto/seresto-coleira-caes-ate-8-kg/"
    }
]


def procurar_preco(obj):
    if isinstance(obj, dict):
        tipo = obj.get("@type", "")
        if isinstance(tipo, list):
            tipo = " ".join(tipo)

        if "Product" in str(tipo):
            offers = obj.get("offers", {})
            resultados = procurar_preco(offers)
            if resultados is not None:
                return resultados

        if "price" in obj:
            try:
                return float(str(obj["price"]).replace(",", "."))
            except (ValueError, TypeError):
                pass

        for valor in obj.values():
            resultado = procurar_preco(valor)
            if resultado is not None:
                return resultado

    elif isinstance(obj, list):
        for item in obj:
            resultado = procurar_preco(item)
            if resultado is not None:
                return resultado

    return None


def obter_preco(url):
    resposta = requests.get(
        url,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )
    resposta.raise_for_status()

    soup = BeautifulSoup(resposta.text, "html.parser")

    for script in soup.find_all(
        "script", type="application/ld+json"
    ):
        try:
            dados = json.loads(script.string or script.get_text())
            preco = procurar_preco(dados)

            if preco is not None and preco > 0:
                return preco

        except (json.JSONDecodeError, TypeError):
            continue

    return None


def atualizar_produto(item, loja_id):
    print(f"\nA consultar {item['nome']} na Racivet...")

    preco = obter_preco(item["url"])

    if preco is None or preco <= 0:
        raise Exception(
            f"Preço inválido ou não encontrado: {item['nome']}"
        )

    print(f"Preço encontrado: {preco:.2f} EUR")

    produtos = supabase.table("products").select(
        "id, name"
    ).eq(
        "active", True
    ).ilike(
        "name", item["pesquisa"]
    ).execute()

    if len(produtos.data) != 1:
        raise Exception(
            f"Esperava encontrar exatamente um produto: {item['nome']}"
        )

    produto = produtos.data[0]

    ofertas = supabase.table("offers").select(
        "id, price, in_stock"
    ).eq(
        "product_id", produto["id"]
    ).eq(
        "store_id", loja_id
    ).execute()

    if len(ofertas.data) != 1:
        raise Exception(
            f"Esperava encontrar exatamente uma oferta: {item['nome']}"
        )

    oferta = ofertas.data[0]

    agora = datetime.now(timezone.utc).isoformat()

    # Preserva o estado de stock já registado.
    # Não assume que o produto está disponível.
    dados_atualizacao = {
        "price": preco,
        "currency": "EUR",
        "checked_at": agora
    }

    supabase.table("offers").update(
        dados_atualizacao
    ).eq(
        "id", oferta["id"]
    ).execute()

    supabase.table("price_history").insert({
        "offer_id": oferta["id"],
        "price": preco,
        "recorded_at": agora
    }).execute()

    print(f"Oferta atualizada: {produto['name']}")
    print("Histórico de preços registado.")


def main():
    lojas = supabase.table("stores").select(
        "id, name"
    ).eq(
        "name", "Racivet"
    ).execute()

    if len(lojas.data) != 1:
        raise Exception(
            "Esperava encontrar exatamente uma loja Racivet."
        )

    loja_id = lojas.data[0]["id"]

    for item in PRODUTOS:
        atualizar_produto(item, loja_id)

    print("\nAtualização de todos os produtos concluída!")


if __name__ == "__main__":
    main()
