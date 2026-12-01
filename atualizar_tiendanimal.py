
import os
import re
import requests
from bs4 import BeautifulSoup
from supabase import create_client
from datetime import datetime, timezone

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_ROLE_KEY"]

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

PRODUTO = {
    "nome": "Seresto",
    "pesquisa": "%seresto%",
    "url": "https://www.tiendanimal.pt/seresto-coleira-antiparasitaria-para-caes/BAY83883961_M.html",
    "variante": "1 coleira x 38 cm (até 8 kg)"
}

OUTRAS_VARIANTES = [
    "2 coleiras x 38 cm (até 8 kg)",
    "1 coleira x 70 cm (mais de 8 kg)",
    "2 coleiras x 70 cm (mais de 8 kg)",
    "1 coleira x 38 cm + 1 coleira x 70 cm"
]


def obter_preco(item):
    print("A consultar Seresto na Tiendanimal...")

    resposta = requests.get(
        item["url"],
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept": (
                "text/html,application/xhtml+xml,"
                "application/xml;q=0.9,*/*;q=0.8"
            ),
            "Accept-Language": "pt-PT,pt;q=0.9,en;q=0.8"
        },
        timeout=30
    )

    resposta.raise_for_status()

    soup = BeautifulSoup(resposta.text, "html.parser")
    texto = soup.get_text(" ", strip=True)
    texto = re.sub(r"\s+", " ", texto)

    variante = item["variante"]

    ocorrencias = list(
        re.finditer(re.escape(variante), texto, re.IGNORECASE)
    )

    if len(ocorrencias) != 1:
        raise Exception(
            "Não foi possível identificar uma única opção "
            "de 1 coleira x 38 cm."
        )

    inicio = ocorrencias[0].end()

    # Limita a pesquisa ao texto anterior à próxima variante.
    proximas = []

    for outra in OUTRAS_VARIANTES:
        posicao = texto.lower().find(outra.lower(), inicio)

        if posicao != -1:
            proximas.append(posicao)

    fim = min(proximas) if proximas else inicio + 200
    secao = texto[inicio:fim]

    precos = re.findall(
        r"(?<!\d)(\d{1,3}(?:[.,]\d{2}))\s*€",
        secao
    )

    if len(precos) != 1:
        raise Exception(
            "Não foi possível identificar um único preço "
            "para a opção de 1 coleira x 38 cm. "
            f"Preços encontrados: {precos}"
        )

    preco = float(precos[0].replace(",", "."))

    if preco <= 0:
        raise Exception("Preço inválido.")

    print(f"Preço da variante correta: {preco:.2f} EUR")

    return preco


def atualizar_produto(item, loja_id):
    preco = obter_preco(item)

    produtos = supabase.table("products").select(
        "id, name"
    ).eq(
        "active", True
    ).ilike(
        "name", item["pesquisa"]
    ).execute()

    if len(produtos.data) != 1:
        raise Exception(
            "Esperava encontrar exatamente um produto Seresto ativo."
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
            "Esperava encontrar exatamente uma oferta Seresto "
            "da Tiendanimal."
        )

    oferta = ofertas.data[0]

    agora = datetime.now(timezone.utc).isoformat()

    # Não altera nem assume o estado do stock.
    supabase.table("offers").update({
        "price": preco,
        "currency": "EUR",
        "checked_at": agora
    }).eq(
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
        "name", "Tiendanimal"
    ).execute()

    if len(lojas.data) != 1:
        raise Exception(
            "Esperava encontrar exatamente uma loja Tiendanimal."
        )

    loja_id = lojas.data[0]["id"]

    atualizar_produto(PRODUTO, loja_id)

    print("\nAtualização Tiendanimal concluída!")


if __name__ == "__main__":
    main()
