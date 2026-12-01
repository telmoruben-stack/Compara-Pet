
import requests
import json
import re
from bs4 import BeautifulSoup

URLS = {
    "Frontpro": "https://goldpet.pt/comprimidos/32067-57071-frontpro-comprimido-mastigavel-contra-pulgas-e-carracas-para-caes-de-2-a-4-kg.html",
    "Seresto": "https://goldpet.pt/coleiras/5381-23026-seresto-coleira-antiparasitaria-para-cao-ate-8-kg.html"
}

headers = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "pt-PT,pt;q=0.9,en;q=0.8"
}


def procurar_produtos(obj):
    if isinstance(obj, dict):
        tipo = obj.get("@type", [])
        if isinstance(tipo, str):
            tipo = [tipo]

        if "Product" in tipo:
            print("Produto:", obj.get("name"))
            print("SKU:", obj.get("sku"))
            print("Ofertas:", json.dumps(
                obj.get("offers", {}),
                ensure_ascii=False
            )[:2000])

        for valor in obj.values():
            procurar_produtos(valor)

    elif isinstance(obj, list):
        for item in obj:
            procurar_produtos(item)


for nome, url in URLS.items():
    print("\n==========", nome, "==========")

    resposta = requests.get(
        url,
        headers=headers,
        timeout=30
    )

    print("Estado HTTP:", resposta.status_code)

    if resposta.status_code != 200:
        print("Não foi possível consultar a página.")
        continue

    soup = BeautifulSoup(resposta.text, "html.parser")

    for script in soup.find_all(
        "script",
        type="application/ld+json"
    ):
        try:
            procurar_produtos(
                json.loads(script.string or script.get_text())
            )
        except (json.JSONDecodeError, TypeError):
            pass

    texto = soup.get_text(" ", strip=True)

    for termo in [
        "1 comprimido",
        "3 comprimidos",
        "coleira",
        "38 cm",
        "29,49"
    ]:
        encontrado = re.search(
            re.escape(termo),
            texto,
            re.IGNORECASE
        )

        print(f"{termo}: {'Encontrado' if encontrado else 'Não encontrado'}")
