import argparse
import os
import sys
from dotenv import load_dotenv

load_dotenv()

from src.extractor import Extractor
from src.excel_writer import exportar
from config.rubros import RUBROS
from config.ciudades import CIUDADES
from src.utils import get_logger

logger = get_logger("main")


def cmd_test():
    api_key = os.getenv("GOOGLE_MAPS_API_KEY", "")
    if not api_key or api_key == "tu_api_key_aqui":
        print("ERROR: GOOGLE_MAPS_API_KEY no configurada en .env")
        sys.exit(1)
    print(f"API key encontrada: {api_key[:8]}...")
    print(f"Rubros configurados: {len(RUBROS)}")
    print(f"Paises configurados: {len(CIUDADES)}")
    print("Configuracion OK.")


def cmd_buscar(args):
    extractor = Extractor()
    output_dir = os.getenv("OUTPUT_DIR", "./outputs")

    rubros = []
    if args.todos_los_rubros:
        rubros = list(RUBROS.keys())
    elif args.rubros:
        rubros = [r.strip() for r in args.rubros.split(",")]
    elif args.rubro:
        rubros = [args.rubro]

    if not rubros:
        print("ERROR: especifica --rubro, --rubros o --todos-los-rubros")
        sys.exit(1)

    ciudad = args.ciudad
    pais = args.pais

    for rubro in rubros:
        try:
            nuevos = extractor.buscar(rubro, ciudad, pais)
            print(f"{rubro} / {ciudad}: {len(nuevos)} leads")
        except Exception as e:
            logger.error(f"Fallo en {rubro} / {ciudad}: {e}")

    leads = extractor.leads()
    if leads:
        filepath = exportar(leads, output_dir)
        print(f"\nExcel guardado: {filepath}")

    stats = extractor.stats()
    print(f"\nResumen: incluidos={stats['incluidos']}, "
          f"descartados resenas={stats['descartados_resenas']}, "
          f"telefono={stats['descartados_telefono']}, "
          f"web real={stats['descartados_web']}")


def cmd_exportar(args):
    print("--solo-exportar requiere leads en memoria. Usa el servidor MCP o ejecuta una busqueda primero.")
    sys.exit(1)


def cmd_stats(args):
    print("Las estadisticas estan disponibles al final de cada busqueda.")


def main():
    parser = argparse.ArgumentParser(description="Google Maps Lead Extractor")
    parser.add_argument("--test", action="store_true", help="Verificar configuracion")
    parser.add_argument("--rubro", help="Rubro a buscar (en espanol)")
    parser.add_argument("--rubros", help="Rubros separados por coma")
    parser.add_argument("--todos-los-rubros", action="store_true", help="Usar todos los rubros")
    parser.add_argument("--ciudad", help="Ciudad de busqueda")
    parser.add_argument("--pais", help="Pais de busqueda")
    parser.add_argument("--solo-exportar", action="store_true")
    parser.add_argument("--stats", action="store_true")

    args = parser.parse_args()

    if args.test:
        cmd_test()
    elif args.solo_exportar:
        cmd_exportar(args)
    elif args.stats:
        cmd_stats(args)
    elif args.ciudad and args.pais:
        cmd_buscar(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
