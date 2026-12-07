import os
import requests
from dotenv import load_dotenv

try:
    from .inst_token import InstagramToken
except ImportError:
    from inst_token import InstagramToken

load_dotenv()
ACCESS_TOKEN = os.getenv("INST_API_KEY")
MY_IG_USER_ID = os.getenv("INST_MY_IG_USER_ID")


class InstagramPOST:
    def __init__(self, url: str, caption: str):
        self.caption = caption
        self.image_url = url

    def _req(self, url: str, params: dict):
        try:
            response = requests.post(url, params=params)
            return response
        except Exception as e:
            print(f"予期しないエラーが発生しました: {e}")
            return None

    def post(self):

        # トークンの宣言
        token = InstagramToken()
        access_token = token.load_token()

        url = {
            'media': f"https://graph.facebook.com/v27.0/{MY_IG_USER_ID}/media",
            "pubish": f"https://graph.facebook.com/v27.0/{MY_IG_USER_ID}/media_publish"
        }

        # 1. メディアコンテナ作成
        params = {
            "image_url": self.image_url,
            "caption": self.caption,
            "access_token": access_token
        }
        response = self._req(url["media"], params=params)

        if response.status_code == 200:
            container_id = response.json()["id"]

            # 2. 公開
            publish_params = {
                "creation_id": container_id,
                "access_token": access_token
            }
            response = self._req(url["pubish"], params=publish_params)

            return True
        else:
            print(response.content)
            return False


if __name__ == "__main__":
    pass
