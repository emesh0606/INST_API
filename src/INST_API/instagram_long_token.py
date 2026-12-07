import requests
import os
from dotenv import load_dotenv
from inst_token import InstagramToken

load_dotenv()
APP_SECRET = os.getenv("INST_APP_SECRET")
CLIENT_ID = os.getenv("INST_APP_ID")
TOKEN = os.getenv("INST_SHORT_TOKEN")


# https://developers.facebook.com/tools/explorer/ を開いてトークンを取得すること

url = "https://graph.facebook.com/v27.0/oauth/access_token"
params = {
    "grant_type": "fb_exchange_token",
    "client_id": CLIENT_ID,
    "client_secret": APP_SECRET,
    "fb_exchange_token": TOKEN
}

response = requests.get(url, params=params)
print(response.status_code)
result = response.text
InstagramToken().save_token(result)
print("処理が終わりました")
print("------------------------")
print("新しいトークン（他人に見せるな！）:")
print(result)
