from datetime import datetime
from src.places_client import PlacesClient
from src.utils import get_logger, get_env_int
from config.filtros import tiene_web_real, detectar_red_social
from config.rubros import RUBROS

RUBRO_RESTAURANTE = "Restaurantes / cafeterías pequeñas"
MAX_RESENAS_RESTAURANTE = 200

logger = get_logger(__name__)


def _parsear_negocio(raw: dict, rubro_es: str, ciudad: str, pais: str, client: PlacesClient) -> dict:
    nombre = raw.get("displayName", {}).get("text", "")
    direccion = raw.get("formattedAddress", "")
    telefono = raw.get("internationalPhoneNumber", "")
    website = raw.get("websiteUri", "")
    rating = raw.get("rating")
    resenas = raw.get("userRatingCount", 0)
    maps_url = raw.get("googleMapsUri", "")
    place_id = raw.get("id", "")

    horarios_raw = raw.get("regularOpeningHours", {}).get("weekdayDescriptions", [])
    horarios = " | ".join(horarios_raw) if horarios_raw else ""

    estado_actual = ""
    if current := raw.get("currentOpeningHours"):
        estado_actual = "Abierto" if current.get("openNow") else "Cerrado"

    fotos = []
    for foto in raw.get("photos", [])[:5]:
        if name := foto.get("name"):
            fotos.append(client.foto_url(name))
    fotos_urls = ", ".join(fotos)

    red_social, red_social_url = detectar_red_social(website)

    if website and not tiene_web_real(website):
        tipo_web = "Sin web" if not website else red_social or "Red social"
    elif not website:
        tipo_web = "Sin web"
    else:
        tipo_web = "Web propia"

    return {
        "nombre": nombre,
        "rubro": rubro_es,
        "ciudad": ciudad,
        "pais": pais,
        "direccion": direccion,
        "telefono": telefono,
        "website_raw": website,
        "tipo_web": tipo_web,
        "rating": rating,
        "cantidad_resenas": resenas,
        "horarios": horarios,
        "estado_actual": estado_actual,
        "red_social_detectada": red_social or "",
        "red_social_url": red_social_url or "",
        "fotos_urls": fotos_urls,
        "google_maps_url": maps_url,
        "place_id": place_id,
        "fecha_extraccion": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }


class Extractor:
    def __init__(self):
        self.client = PlacesClient()
        self.min_resenas = get_env_int("MIN_RESENAS", 30)
        self.max_resenas = get_env_int("MAX_RESENAS", 100)
        self._leads: list[dict] = []
        self._place_ids_vistos: set[str] = set()
        self._stats = {"descartados_resenas": 0, "descartados_telefono": 0, "descartados_web": 0, "incluidos": 0}

    def buscar(self, rubro_es: str, ciudad: str, pais: str, max_resultados: int = 60) -> list[dict]:
        rubro_en = RUBROS.get(rubro_es)
        if not rubro_en:
            logger.error(f"Rubro no encontrado en config: {rubro_es}")
            return []

        query = f"{rubro_en} in {ciudad}, {pais}"
        logger.info(f"Buscando: {query}")

        place_ids = self.client.buscar_por_texto(query, max_resultados)
        logger.info(f"  {len(place_ids)} resultados en Text Search")

        nuevos = []
        for place_id in place_ids:
            if place_id in self._place_ids_vistos:
                continue

            raw = self.client.obtener_detalle(place_id)
            if not raw:
                continue

            resenas = raw.get("userRatingCount", 0)
            max_resenas = MAX_RESENAS_RESTAURANTE if rubro_es == RUBRO_RESTAURANTE else self.max_resenas
            if resenas < self.min_resenas or resenas > max_resenas:
                self._stats["descartados_resenas"] += 1
                continue

            telefono = raw.get("internationalPhoneNumber", "")
            if not telefono:
                self._stats["descartados_telefono"] += 1
                continue

            website = raw.get("websiteUri", "")
            if tiene_web_real(website):
                self._stats["descartados_web"] += 1
                continue

            red_social, _ = detectar_red_social(website)
            if not red_social and not website:
                self._stats["descartados_web"] += 1
                continue

            negocio = _parsear_negocio(raw, rubro_es, ciudad, pais, self.client)
            self._leads.append(negocio)
            self._place_ids_vistos.add(place_id)
            self._stats["incluidos"] += 1
            nuevos.append(negocio)

        logger.info(f"  {len(nuevos)} leads nuevos incluidos")
        return nuevos

    def leads(self) -> list[dict]:
        return self._leads

    def stats(self) -> dict:
        return dict(self._stats)

    def limpiar(self):
        self._leads.clear()
        self._place_ids_vistos.clear()
        self._stats = {"descartados_resenas": 0, "descartados_telefono": 0, "descartados_web": 0, "incluidos": 0}
