PLATAFORMAS_NO_WEB = [
    "linktr.ee",
    "facebook.com",
    "instagram.com",
    "wix.com",
    "blogspot.com",
    "weebly.com",
    "squarespace.com",
    "sites.google.com",
]

REDES_SOCIALES_DOMINIOS = [
    "instagram.com",
    "facebook.com",
    "linkedin.com",
    "tiktok.com",
    "youtube.com",
    "twitter.com",
    "x.com",
    "linktr.ee",
]


def tiene_web_real(website_url: str) -> bool:
    if not website_url:
        return False
    url_lower = website_url.lower()
    for plataforma in PLATAFORMAS_NO_WEB:
        if plataforma in url_lower:
            return False
    return True


def detectar_red_social(website_url: str) -> tuple[str | None, str | None]:
    """Retorna (nombre_red, url) si la URL es de una red social conocida."""
    if not website_url:
        return None, None
    url_lower = website_url.lower()
    for dominio in REDES_SOCIALES_DOMINIOS:
        if dominio in url_lower:
            nombre = dominio.split(".")[0].capitalize()
            return nombre, website_url
    return None, None
