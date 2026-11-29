
import os
import requests
from bs4 import BeautifulSoup
from supabase import create_client

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_ROLE_KEY"]

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

url = "https://racivet.pt/produto/frontpro-113-mg-2-4-kg/"

headers = {
    "User-Agent": "Mozilla/5.0"
}

resposta = requests.get(url, headers=headers, timeout=30)
resposta.raise_for_status()

soup = BeautifulSoup(resposta.text, "html.parser")

print("Página consultada:", resposta.status_code)
print("Título:", soup.title.get_text(strip=True) if soup.title else "Sem título")

for elemento in soup.select('[itemprop="price"], .current-price, .product-price'):
    print("Preço encontrado:", elemento.get_text(" ", strip=True))

print("Teste de leitura concluído.")
