from pathlib import Path
import os
import tempfile

TOKEN_PATH_FILE = "inst_token.conf"


class InstagramToken:
    def __init__(self):
        # トークンを読み込む
        self.token_path = Path(__file__).resolve().parent / TOKEN_PATH_FILE
        try:
            self.token = self.token_path.read_text(encoding="utf-8").strip()
        except (FileNotFoundError, UnicodeDecodeError):
            self.token = None

    def load_token(self) -> str | None:
        '''トークンを読み込む'''
        return self.token

    def save_token(self, token: str) -> None:
        '''トークンを書き込む'''
        self.token_path.parent.mkdir(parents=True, exist_ok=True)

        tmp = None
        try:
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", dir=self.token_path.parent,
                suffix=".tmp", delete=False,
            ) as f:
                tmp = Path(f.name)
                f.write(token)
                f.flush()
                os.fsync(f.fileno())
            tmp.replace(self.token_path)  # ファイルを閉じてから置き換える
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)
