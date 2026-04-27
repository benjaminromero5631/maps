import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server.fastmcp import FastMCP
from src.extractor import Extractor
from src.excel_writer import exportar
from config.rubros import RUBROS
from config.ciudades import CIUDADES
from src.utils import get_env_int

mcp = FastMCP("google-maps-leads")
extractor = Extractor()


@mcp.tool()
def buscar_negocios(rubro: str, ciudad: str, pais: str, max_resultados: int = 60) -> str:
    """Busca, filtra y acumula leads de un rubro en una ciudad."""
    try:
        nuevos = extractor.buscar(rubro, ciudad, pais, max_resultados)
        stats = extractor.stats()
        return (
            f"Busqueda completada: {len(nuevos)} leads nuevos en '{rubro}' / {ciudad}, {pais}.\n"
            f"Stats acumulados: incluidos={stats['incluidos']}, "
            f"descartados por resenas={stats['descartados_resenas']}, "
            f"por telefono={stats['descartados_telefono']}, "
            f"por web real={stats['descartados_web']}"
        )
    except Exception as e:
        return f"Error: {e}"


@mcp.tool()
def buscar_en_lote(rubros: list[str], ciudades: list[str], pais: str) -> str:
    """Multiples busquedas en secuencia."""
    resultados = []
    for ciudad in ciudades:
        for rubro in rubros:
            try:
                nuevos = extractor.buscar(rubro, ciudad, pais)
                resultados.append(f"  {rubro} / {ciudad}: {len(nuevos)} leads")
            except Exception as e:
                resultados.append(f"  {rubro} / {ciudad}: ERROR - {e}")
    return "Lote completado:\n" + "\n".join(resultados)


@mcp.tool()
def exportar_excel(nombre_archivo: str = "leads") -> str:
    """Exporta los leads acumulados a /outputs/."""
    leads = extractor.leads()
    if not leads:
        return "Sin leads acumulados para exportar."
    output_dir = os.getenv("OUTPUT_DIR", "./outputs")
    filepath = exportar(leads, output_dir)
    return f"Excel exportado: {filepath} ({len(leads)} leads totales)"


@mcp.tool()
def ver_rubros() -> str:
    """Lista todos los rubros configurados."""
    lineas = [f"- {es} → {en}" for es, en in RUBROS.items()]
    return f"{len(RUBROS)} rubros disponibles:\n" + "\n".join(lineas)


@mcp.tool()
def ver_ciudades(pais: str = "") -> str:
    """Lista ciudades, filtradas por pais si se indica."""
    if pais and pais in CIUDADES:
        ciudades = CIUDADES[pais]
        return f"{pais} ({len(ciudades)} ciudades): {', '.join(ciudades)}"
    lineas = [f"{p}: {', '.join(cs)}" for p, cs in CIUDADES.items()]
    return "\n".join(lineas)


@mcp.tool()
def ver_estadisticas() -> str:
    """Muestra cuantos leads hay acumulados y cuantos fueron descartados."""
    stats = extractor.stats()
    leads = extractor.leads()
    return (
        f"Leads acumulados: {len(leads)}\n"
        f"Incluidos: {stats['incluidos']}\n"
        f"Descartados por pocas resenas: {stats['descartados_resenas']}\n"
        f"Descartados sin telefono: {stats['descartados_telefono']}\n"
        f"Descartados por web real o sin red social: {stats['descartados_web']}"
    )


@mcp.tool()
def limpiar_cache() -> str:
    """Resetea los leads acumulados en memoria."""
    extractor.limpiar()
    return "Cache limpiado. Leads y estadisticas reiniciados."


if __name__ == "__main__":
    mcp.run()
