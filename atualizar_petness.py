
import os
import re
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
        "url": "https://petness.pt/caes/frontpro/pr-524993",
        "inicio": "Unidades",
        "fim": "Encomende 2 unidades",
        "padrao": r"1\s+comprimido\s+([0-9]+(?:[.,][0-9]{2})?)\s*€"
    },
    {
        "nome": "Seresto",
        "pesquisa": "%seresto%",
        "url": "https://petness.pt/caes/seresto/seresto-colar-antiparasitario-117832",
        "inicio": "Tamanho",
        "fim": "Encomende 2 unidades",
        "padrao": r"38\s*cm\s*/\s*Pequeno:\s*-\s*8\s*Kg\s+([0-9]+(?:[.,][0-9]{2})?)\s*€"
    }
]


def obter_preco(item):
    resposta = requests.get(
        item["url"],
        headers={
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-PT,pt;q=0.9,en;q=0.8"
},
        timeout=30
    )
    resposta.raise_for_status()

    soup = BeautifulSoup(resposta.text, "html.parser")
    texto = soup.get_text(" ", strip=True)

    inicio = texto.find(item["inicio"])
    fim = texto.find(item["fim"], inicio + 1)

    if inicio == -1 or fim == -1 or fim <= inicio:
        raise Exception(
            f"Não foi possível identificar a secção da variante: {item['nome']}"
        )

    secao = texto[inicio:fim]

    resultados = re.findall(
        item["padrao"],
        secao,
        flags=re.IGNORECASE
    )

    if len(resultados) != 1:
        raise Exception(
            f"Não foi possível identificar um único preço "
            f"para a variante correta de {item['nome']}. "
            f"Resultados encontrados: {len(resultados)}"
        )

    preco = float(resultados[0].replace(",", "."))

    if preco <= 0:
        raise Exception(f"Preço inválido para {item['nome']}")

    return preco


def atualizar_produto(item, loja_id):
    print(f"\nA consultar {item['nome']} na Petness...")

    preco = obter_preco(item)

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
        "name", "Petness"
    ).execute()

    if len(lojas.data) != 1:
        raise Exception(
            "Esperava encontrar exatamente uma loja Petness."
        )

    loja_id = lojas.data[0]["id"]

    for item in PRODUTOS:
        atualizar_produto(item, loja_id)

    print("\nAtualização de todos os produtos Petness concluída!")


if __name__ == "__main__":
    main()
