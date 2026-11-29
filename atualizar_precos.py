
import os
import json
import requests
from bs4 import BeautifulSoup
from supabase import create_client
from datetime import datetime, timezone

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_ROLE_KEY"]

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

URL_PRODUTO = "https://racivet.pt/produto/frontpro-113-mg-2-4-kg/"

def obter_preco(url):
    resposta = requests.get(
        url,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )
    resposta.raise_for_status()

    soup = BeautifulSoup(resposta.text, "html.parser")

    def procurar(obj):
        if isinstance(obj, dict):
            if "price" in obj:
                try:
                    return float(str(obj["price"]).replace(",", "."))
                except (ValueError, TypeError):
                    pass

            for valor in obj.values():
                resultado = procurar(valor)
                if resultado is not None:
                    return resultado

        elif isinstance(obj, list):
            for item in obj:
                resultado = procurar(item)
                if resultado is not None:
                    return resultado

        return None

    for script in soup.find_all("script", type="application/ld+json"):
        try:
            dados = json.loads(script.string or script.get_text())
            preco = procurar(dados)
            if preco is not None:
                return preco
        except (json.JSONDecodeError, TypeError):
            continue

    return None

print("A consultar Frontpro na Racivet...")

preco = obter_preco(URL_PRODUTO)

if preco is None or preco <= 0:
    raise Exception("Não foi possível identificar um preço válido.")

print("Preço encontrado:", preco, "EUR")

produtos = supabase.table("products").select(
    "id, name"
).eq("active", True).ilike(
    "name", "%frontpro%"
).execute()

if not produtos.data:
    raise Exception("Produto não encontrado no Supabase.")

produto = produtos.data[0]

lojas = supabase.table("stores").select(
    "id, name"
).eq("name", "Racivet").execute()

if not lojas.data:
    raise Exception("Loja Racivet não encontrada.")

loja = lojas.data[0]

ofertas = supabase.table("offers").select(
    "id, price"
).eq("product_id", produto["id"]).eq(
    "store_id", loja["id"]
).execute()

if len(ofertas.data) != 1:
    raise Exception(
        "Esperava encontrar exatamente uma oferta da Racivet."
    )

oferta = ofertas.data[0]

agora = datetime.now(timezone.utc).isoformat()

supabase.table("offers").update({
    "price": preco,
    "currency": "EUR",
    "checked_at": agora,
    "in_stock": True
}).eq("id", oferta["id"]).execute()

supabase.table("price_history").insert({
    "offer_id": oferta["id"],
    "price": preco,
    "recorded_at": agora
}).execute()

print("Oferta atualizada:", produto["name"])
print("Histórico de preços registado.")
print("Atualização concluída!")
