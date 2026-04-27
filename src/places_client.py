import time
import requests
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from src.utils import get_logger, get_env, get_env_int, get_env_float

logger = get_logger(__name__)

BASE_URL = "https://places.googleapis.com/v1"

SEARCH_FIELDS = ",".join([
    "places.id",
    "places.displayName",
    "nextPageToken",
])

DETAIL_FIELDS = ",".join([
    "id",
    "displayName",
    "formattedAddress",
    "internationalPhoneNumber",
    "websiteUri",
    "rating",
    "userRatingCount",
    "regularOpeningHours",
    "currentOpeningHours",
    "photos",
    "googleMapsUri",
])


class PlacesClient:
    def __init__(self):
        self.api_key = get_env("GOOGLE_MAPS_API_KEY")
        self.delay = get_env_float("DELAY_ENTRE_REQUESTS", 1.0)
        self.max_reintentos = get_env_int("REINTENTOS_MAX", 3)

    def _headers(self, field_mask: str) -> dict:
        return {
            "X-Goog-Api-Key": self.api_key,
            "X-Goog-FieldMask": field_mask,
            "Content-Type": "application/json",
        }

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(requests.RequestException),
        reraise=True,
    )
    def _post(self, endpoint: str, body: dict, field_mask: str) -> dict:
        resp = requests.post(
            f"{BASE_URL}/{endpoint}",
            json=body,
            headers=self._headers(field_mask),
            timeout=15,
        )
        resp.raise_for_status()
        return resp.json()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(requests.RequestException),
        reraise=True,
    )
    def _get(self, path: str, field_mask: str) -> dict:
        resp = requests.get(
            f"{BASE_URL}/{path}",
            headers=self._headers(field_mask),
            timeout=15,
        )
        resp.raise_for_status()
        return resp.json()

    def buscar_por_texto(self, query: str, max_resultados: int = 60) -> list[str]:
        """Retorna lista de place IDs para el query dado."""
        place_ids = []
        page_token = None
        paginas = 0
        max_paginas = max(1, min(3, max_resultados // 20))

        while paginas < max_paginas:
            body = {"textQuery": query, "maxResultCount": 20}
            if page_token:
                body["pageToken"] = page_token

            try:
                data = self._post("places:searchText", body, SEARCH_FIELDS)
            except Exception as e:
                logger.error(f"Error en Text Search '{query}': {e}")
                break

            for place in data.get("places", []):
                if place_id := place.get("id"):
                    place_ids.append(place_id)

            page_token = data.get("nextPageToken")
            paginas += 1

            if not page_token or len(place_ids) >= max_resultados:
                break

            time.sleep(self.delay)

        return place_ids[:max_resultados]

    def obtener_detalle(self, place_id: str) -> dict | None:
        """Retorna los detalles completos de un place."""
        try:
            data = self._get(f"places/{place_id}", DETAIL_FIELDS)
            time.sleep(self.delay)
            return data
        except Exception as e:
            logger.error(f"Error en Place Details {place_id}: {e}")
            return None

    def foto_url(self, photo_name: str, max_width: int = 800) -> str:
        return f"{BASE_URL}/{photo_name}/media?key={self.api_key}&maxWidthPx={max_width}&skipHttpRedirect=true"
