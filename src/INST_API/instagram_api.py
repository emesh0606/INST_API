import os
import requests
from datetime import datetime, timezone
from dotenv import load_dotenv
from datetime import datetime, timedelta, timezone
from dateutil import parser

try:
    from .inst_token import InstagramToken
except ImportError:
    from inst_token import InstagramToken

load_dotenv()

APP_SECRET = os.getenv("INST_APP_SECRET")
CLIENT_ID = os.getenv("INST_APP_ID")
MY_IG_USER_ID = os.getenv("INST_MY_IG_USER_ID")
BASE_URL = "https://graph.facebook.com/v27.0"


class TokenRefresh:

    def refresh_long_lived_token(self):
        # トークンの宣言
        token = InstagramToken()
        load_token = token.load_token()

        url = BASE_URL + "/oauth/access_token"
        params = {
            "grant_type": "fb_exchange_token",
            "client_id": CLIENT_ID,
            "client_secret": APP_SECRET,
            "fb_exchange_token": load_token
        }

        response = requests.get(url, params=params)
        data = response.json()

        if "access_token" in data:
            new_token = data["access_token"]

            # .env ファイルを更新（簡易版）
            token.save_token(new_token)
            return new_token
        else:
            print("更新失敗:", data)


class InstagramAPI:
    '''インスタのプロアカウントに登録されてる人の投稿を取得する'''

    def __init__(self, target_username: str):

        # 情報変数
        self.target_username = target_username
        self.is_professional = True
        self.mediadata_response: dict = {}
        self.postdata_response: dict = {}
        self.error_body:  dict = {}

        # トークンを更新する
        self.token = TokenRefresh().refresh_long_lived_token()

    def _convert_time(self, time: str | None) -> str:
        if time is None:
            dt = datetime.now(timezone.utc)
        else:
            dt = datetime.strptime(time, "%Y-%m-%dT%H:%M:%S%z")

        result = dt.strftime("%Y-%m-%dT%H:%M:%S.000Z")

        return result

    def _has_media_data(self) -> bool:
        """
        self.mediadata_response["media"]["data"] が存在し、
        かつ空でないかを判定する
        """
        try:
            data = self.mediadata_response.get("media", {}).get("data")
            return data is not None and data != [] and data != {}
        except AttributeError:
            # self.mediadata_response 自体が None や dict でない場合
            return False

    def _call_api(self, fields: str) -> dict:
        '''インスタのAPIからデータを取得する'''

        # プロフェッショナルアカウントではないなら取得しない
        if not self.is_professional:
            return None

        # データを取得する
        url = f"{BASE_URL}/{MY_IG_USER_ID}"
        params = {
            "fields": fields,
            "access_token": self.token
        }

        try:
            res = requests.get(url, params=params)
            res.raise_for_status()
            return res.json().get("business_discovery", {})
        except requests.exceptions.HTTPError as e:

            # HTTPエラーが発生した場合、エラーメッセージを返す
            status = res.status_code if 'res' in locals() else None
            error_body = res.json() if 'res' in locals() else {}

            if status == 400:
                if error_body["error"]["error_subcode"] == 2207013:
                    print(
                        f"個人アカウントの可能性、または存在しないユーザーです: {self.target_username}")
                else:
                    self.error_body = error_body

                # フラグを下げる
                self.is_professional = False
                return None
            print(f"HTTP Error: {e}")
            return None
        except Exception as e:
            # その他のエラーが発生した場合、エラーメッセージを返す
            print(f"Error: {e}")
            return None

    def get_api_result(self) -> dict | None:
        """error_bodyの中身を出す"""

        return {
            "prof": self.is_professional,
            "body": self.error_body,
        }

    def get_is_professional(self) -> bool:
        """is_professionalの中身を出す"""
        return self.is_professional

    def get_media(self, limit: int = 25) -> dict:
        '''該当するアカウントの投稿を取得する'''

        fields = (
            f"business_discovery.username({self.target_username})"
            "{username,biography,followers_count,media_count,"
            f"media.limit({limit}){{id,caption,media_type,media_url,"
            "children{media_url,media_type},permalink,timestamp,"
            "like_count,comments_count,view_count}}"
        )

        self.mediadata_response = self._call_api(fields)
        return self.mediadata_response

    def _filter_recent_posts(self, lists: list, days: int | None = None) -> list:
        """
        指定日数以内の投稿だけを返す
        """
        # リストがないならエスケープする
        if not lists:
            return []

        # Noneならすべてを取り出す
        if days is None:
            return lists

        # もし0より下なら1に変える
        if days <= 0:
            days = 1

        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        recent_posts = []

        for post in lists:
            # 日付を取得
            ts = post.get("created_at", "")
            if not ts:
                continue

            # パース
            post_time = parser.parse(ts)

            if post_time >= cutoff:
                recent_posts.append(post)

        return recent_posts

    def _get_image_data(self) -> list[dict] | None:
        """取得されたデータを加工する"""
        if not self._has_media_data():
            return None

        processedItems = []

        # アイテムを捕まえる
        items = self.mediadata_response.get("media", {}).get("data", [])
        for item in items:

            # 配列宣言
            image = []

            # 日付を YYYY-MM-DDTHH:MM:SS.fffZ に正規化
            timestamp = self._convert_time(item.get('timestamp'))

            # メディアを取り出し
            media_type = item.get('media_type', None)

            # データの種類の判別
            if media_type == 'CAROUSEL_ALBUM':

                childrens = item.get('children').get('data')
                # カルーセル内のデータの取り出し
                for children in childrens:
                    children_media_url = children.get('media_url', None)
                    # 配列に追加
                    if children_media_url:
                        image.append(children.get('media_url'))

                # childrenを削除
                item.pop("children", None)
            else:
                # カルーセルじゃないならmedia_urlにデータを追加
                tmp_media_url = item.get('media_url', None)
                if tmp_media_url:
                    image.append(tmp_media_url)

            # 不要なデータを削除
            item.pop("timestamp", None)
            item.pop("media_url", None)

            # 変換したデータを格納
            item["files"] = image
            item["created_at"] = timestamp

            # username を取得
            username = None
            if hasattr(self, "user_response") and self.user_response:
                username = self.user_response.get(
                    "name") or self.user_response.get("username")

            item["username"] = username

            processedItems.append(item)

        return processedItems

    def get_metadata(self):
        """他アカウントの基本情報だけ取得"""
        fields = (
            f"business_discovery.username({self.target_username})"
            "{username,name,biography,followers_count,follows_count,media_count,"
            "profile_picture_url,website}"
        )

        self.user_response = self._call_api(fields)
        return self.user_response

    def run(self, limit: int = 25, days_ago: int | None = None) -> list[dict]:
        '''アカウント取得・投稿一覧・データ加工をして戻す'''

        # 基本情報を取得
        self.get_metadata()

        # 投稿一覧を取得
        self.get_media(limit=limit)

        # データを加工する
        result = self._get_image_data()

        # 指定された日数以前のものを指定する
        filter_result = self._filter_recent_posts(lists=result, days=days_ago)

        # 戻す
        return filter_result


if __name__ == "__main__":
    # 例：bluebottle の情報を取得
    target = "__nchisan__"

    # 基本情報
    API = InstagramAPI(target)
    result = API.run(limit=10, days_ago=10000)

    print(result)
