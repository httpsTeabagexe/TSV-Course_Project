import json
from urllib.error import URLError
from urllib.request import urlopen

from fastapi import HTTPException


def read_json(url: str):
    try:
        with urlopen(url, timeout=8) as response:
            return json.load(response)
    except (URLError, TimeoutError, ValueError) as exc:
        raise HTTPException(502, "Не удалось получить данные от сервиса") from exc
