
import os
import requests
import json
from bs4 import BeautifulSoup
from supabase import create_client

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_ROLE_KEY"]

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

url = "https://racivet.pt/produto/frontpro-113-mg-2-4-kg/"

headers = {"User-Agent": "Mozilla/5.0"}

resposta = requests.get(url, headers=headers, timeout=30)
resposta.raise_for_status()

soup = BeautifulSoup(resposta.text, "html.parser")

print("Página consultada:", resposta.status_code)
print("Título:", soup.title.get_text(strip=True) if soup.title else "Sem título")

print("\nA procurar preços...")

for script in soup.find_all("script", type="application/ld+json"):
    try:
        dados = json.loads(script.string or script.get_text())

        def procurar_preco(obj):
            if isinstance(obj, dict):
                if "price" in obj:
                    print("Preço encontrado:", obj["price"])
                    print("Moeda:", obj.get("priceCurrency", "Não indicada"))
                for valor in obj.values():
                    procurar_preco(valor)
            elif isinstance(obj, list):
                for item in obj:
                    procurar_preco(item)

        procurar_preco(dados)

    except (json.JSONDecodeError, TypeError):
        pass

print("\nTeste de leitura concluído.")
