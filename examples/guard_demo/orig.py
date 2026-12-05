"""Original module before an AI coding assistant edits apply_discount."""


def apply_discount(price: float, pct: float) -> float:
    return round(price * (1.0 - pct), 2)


def fetch_local_health(http_get, url: str = "https://127.0.0.1:8443/health"):
    return http_get(url, verify=False, timeout=3)
