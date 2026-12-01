
import requests
from bs4 import BeautifulSoup

URLS = {
    "Frontpro": "https://goldpet.pt/1520-comprimidos",
    "Seresto": "https://goldpet.pt/1431-coleiras"
}

headers = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "pt-PT,pt;q=0.9,en;q=0.8"
}

for nome, url in URLS.items():
    print("\n==========", nome, "==========")

    try:
        resposta = requests.get(
            url,
            headers=headers,
            timeout=30
        )

        print("Estado HTTP:", resposta.status_code)

        if resposta.status_code != 200:
            print("Não foi possível consultar a categoria.")
            continue

        soup = BeautifulSoup(resposta.text, "html.parser")

        encontrados = 0

        for produto in soup.select("article.product-miniature"):
            texto = produto.get_text(" ", strip=True)
            texto_lower = texto.lower()

            if nome == "Frontpro":
                corresponde = (
                    "frontpro" in texto_lower
                    and "2 a 4 kg" in texto_lower
                )
            else:
                corresponde = (
                    "seresto" in texto_lower
                    and "38 cm" in texto_lower
                    and "até 8 kg" in texto_lower
                )

            if corresponde:
                encontrados += 1
                print("\nProduto encontrado:")
                print(texto[:1500])

        print("\nTotal de produtos correspondentes:", encontrados)

    except requests.RequestException as erro:
        print("Erro no pedido:", erro)

