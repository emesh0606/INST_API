# core.py の関数を、パッケージ直下からインポートできるようにする
from .instagram_api import InstagramAPI
from .instagram_post import InstagramPOST
# from my_package import * でインポートされる対象を指定する

__all__ = [
    "InstagramAPI",
    "InstagramPOST",
]
