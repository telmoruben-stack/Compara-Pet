import os
import requests
from supabase import create_client

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_ROLE_KEY"]

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

produtos = supabase.table("products").select(
    "id, name"
).eq("active", True).execute()

for produto in produtos.data:
    print("Produto encontrado:", produto["name"])

print("Ligação ao Supabase concluída!")
