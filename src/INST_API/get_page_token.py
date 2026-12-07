"""Facebookログイン式のページアクセストークンを取得して画面に表示する（初回・再取得用）"""
import os
import sys
from datetime import datetime
from dotenv import load_dotenv
import requests

load_dotenv()

API_VERSION = "v27.0"
BASE_URL = f"https://graph.facebook.com/{API_VERSION}"

APP_SECRET = os.getenv("INST_APP_SECRET")


def api_get(url, params=None, token=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        response = requests.get(
            url, params=params, headers=headers, timeout=10)
        data = response.json()
    except (requests.RequestException, ValueError) as e:
        # 例外の文面にはトークンを含むURLが入ることがあるので型名だけ出す
        sys.exit(f"通信エラー: {type(e).__name__}")
    if not isinstance(data, dict):
        sys.exit("APIの応答が想定外の形式です")
    if "error" in data:
        err = data["error"]
        sys.exit(f"APIエラー (code={err.get('code')}): {err.get('message')}")
    return data


def exchange_long_lived(app_id, app_secret, user_token):
    data = api_get(f"{BASE_URL}/oauth/access_token", params={
        "grant_type": "fb_exchange_token",
        "client_id": app_id,
        "client_secret": app_secret,
        "fb_exchange_token": user_token,
    })
    return data["access_token"]


def get_pages(user_token):
    me = api_get(f"{BASE_URL}/me", token=user_token)
    url = f"{BASE_URL}/{me['id']}/accounts"
    pages = []
    while url:  # 続きのページもすべて取得する
        data = api_get(url, token=user_token)
        pages.extend(data.get("data", []))
        url = data.get("paging", {}).get("next")
    return pages


def choose_page(pages):
    for i, page in enumerate(pages, 1):
        print(f"{i}: {page.get('name')} (ID: {page.get('id')})")
    while True:
        answer = input("使うページの番号: ").strip()
        if answer.isdecimal() and 1 <= int(answer) <= len(pages):
            return pages[int(answer) - 1]
        print("一覧の番号を入力してください。")


def format_time(timestamp):
    if timestamp is None:
        return "情報なし"
    if timestamp == 0:
        return "なし"
    return datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M")


def check_token(app_id, app_secret, token):
    info = api_get(f"{BASE_URL}/debug_token", params={
        "input_token": token,
        "access_token": f"{app_id}|{app_secret}",
    })["data"]
    print(f"種類: {info.get('type')}")
    print(f"有効: {info.get('is_valid')}")
    print(f"トークンの有効期限: {format_time(info.get('expires_at'))}")
    print(f"データアクセスの期限: {format_time(info.get('data_access_expires_at'))}")
    return info


def main(user_token_key: str):
    app_id = 1110873171713695
    app_secret = APP_SECRET
    user_token = user_token_key

    long_token = exchange_long_lived(app_id, app_secret, user_token)
    pages = get_pages(long_token)
    if not pages:
        sys.exit("ページがありません。権限とページの管理権限を確認してください。")

    page_token = choose_page(pages).get("access_token")
    if not page_token:
        sys.exit("ページトークンを取得できません。権限を確認してください。")

    info = check_token(app_id, app_secret, page_token)
    if not (info.get("is_valid") and info.get("type") == "PAGE"
            and info.get("expires_at") == 0):
        sys.exit("「有効・PAGE・期限なし」を確認できないため、トークンを表示しませんでした。")

    print("\n長期ページトークン（他人に見せないでください）:")
    print(page_token)


# https://developers.facebook.com/tools/explorer/ を開いてトークンを取得すること
if __name__ == "__main__":
    user_token_key = ""
    main(user_token_key)
