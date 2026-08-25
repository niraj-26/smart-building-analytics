import os
import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000",
).rstrip("/")


def get_api_data(endpoint: str, params: dict | None = None):
    response = requests.get(
        f"{BASE_URL}{endpoint}",
        params=params,
        timeout=20,
    )
    response.raise_for_status()
    return response.json()


def post_api_data(endpoint: str, params: dict | None = None):
    response = requests.post(
        f"{BASE_URL}{endpoint}",
        params=params,
        timeout=30,
    )
    response.raise_for_status()
    return response.json()
