import os
import fcntl
from datetime import date
from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from src.utils import get_logger

logger = get_logger(__name__)

HEADERS = [
    "nombre", "rubro", "ciudad", "pais", "direccion", "telefono",
    "website_raw", "tipo_web", "rating", "cantidad_resenas", "horarios",
    "estado_actual", "red_social_detectada", "red_social_url", "fotos_urls",
    "google_maps_url", "place_id", "fecha_extraccion",
]

FILL_VERDE = PatternFill("solid", fgColor="C6EFCE")
FILL_AMARILLO = PatternFill("solid", fgColor="FFEB9C")
FILL_AZUL = PatternFill("solid", fgColor="DDEEFF")
FILL_HEADER = PatternFill("solid", fgColor="2F5496")
FILL_RATING = PatternFill("solid", fgColor="A9D18E")
FILL_RESENAS = PatternFill("solid", fgColor="FFD966")

COL_TIPO_WEB = HEADERS.index("tipo_web") + 1
COL_RATING = HEADERS.index("rating") + 1
COL_RESENAS = HEADERS.index("cantidad_resenas") + 1


def _output_path(output_dir: str) -> Path:
    path = Path(output_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path / f"leads_{date.today().isoformat()}.xlsx"


def _apply_row_fill(ws, row: int, fill: PatternFill):
    for col in range(1, len(HEADERS) + 1):
        ws.cell(row=row, column=col).fill = fill


def exportar(leads: list[dict], output_dir: str = "./outputs") -> str:
    filepath = _output_path(output_dir)
    lockfile = filepath.with_suffix(".lock")

    with open(lockfile, "w") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        try:
            return _exportar_locked(leads, filepath)
        finally:
            fcntl.flock(lf, fcntl.LOCK_UN)


def _exportar_locked(leads: list[dict], filepath: Path) -> str:
    if filepath.exists():
        wb = openpyxl.load_workbook(filepath)
        ws_leads = wb["Leads"]
        place_ids_existentes = {ws_leads.cell(row=r, column=HEADERS.index("place_id") + 1).value
                                 for r in range(2, ws_leads.max_row + 1)}
    else:
        wb = openpyxl.Workbook()
        ws_leads = wb.active
        ws_leads.title = "Leads"
        place_ids_existentes = set()
        _escribir_headers(ws_leads)

    nuevos = [lead for lead in leads if lead["place_id"] not in place_ids_existentes]

    if not nuevos:
        logger.info("Sin leads nuevos para agregar al Excel.")
        return str(filepath)

    primera_fila_nueva = ws_leads.max_row + 1
    for lead in nuevos:
        ws_leads.append([lead.get(h, "") for h in HEADERS])

    ultima_fila = ws_leads.max_row
    for row in range(primera_fila_nueva, ultima_fila + 1):
        tipo_web = ws_leads.cell(row=row, column=COL_TIPO_WEB).value
        if tipo_web == "Sin web":
            _apply_row_fill(ws_leads, row, FILL_VERDE)
        elif tipo_web == "Linktree":
            _apply_row_fill(ws_leads, row, FILL_AMARILLO)
        elif tipo_web == "Red social":
            _apply_row_fill(ws_leads, row, FILL_AZUL)

        rating = ws_leads.cell(row=row, column=COL_RATING).value
        if rating and float(rating) >= 4.5:
            ws_leads.cell(row=row, column=COL_RATING).fill = FILL_RATING

        resenas = ws_leads.cell(row=row, column=COL_RESENAS).value
        if resenas and int(resenas) >= 100:
            ws_leads.cell(row=row, column=COL_RESENAS).fill = FILL_RESENAS

    _ajustar_columnas(ws_leads)

    if "Resumen" in wb.sheetnames:
        del wb["Resumen"]
    _crear_hoja_resumen(wb, ws_leads)

    wb.save(filepath)
    logger.info(f"Excel guardado: {filepath} ({len(nuevos)} leads nuevos)")
    return str(filepath)


def _escribir_headers(ws):
    ws.freeze_panes = "A2"
    for col, header in enumerate(HEADERS, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = FILL_HEADER
        cell.alignment = Alignment(horizontal="center")
    ws.auto_filter.ref = f"A1:{get_column_letter(len(HEADERS))}1"


def _ajustar_columnas(ws):
    anchos = {"nombre": 30, "rubro": 28, "ciudad": 18, "pais": 14, "direccion": 40,
              "telefono": 18, "website_raw": 35, "tipo_web": 14, "rating": 8,
              "cantidad_resenas": 14, "horarios": 45, "estado_actual": 14,
              "red_social_detectada": 18, "red_social_url": 35, "fotos_urls": 60,
              "google_maps_url": 40, "place_id": 28, "fecha_extraccion": 18}
    for col, header in enumerate(HEADERS, 1):
        ws.column_dimensions[get_column_letter(col)].width = anchos.get(header, 20)


def _crear_hoja_resumen(wb, ws_leads):
    ws = wb.create_sheet("Resumen")
    ws.freeze_panes = "A2"

    datos = [ws_leads.cell(row=r, column=col + 1).value
             for r in range(2, ws_leads.max_row + 1)
             for col in range(len(HEADERS))]

    rows = []
    for r in range(2, ws_leads.max_row + 1):
        rows.append({h: ws_leads.cell(row=r, column=c + 1).value for c, h in enumerate(HEADERS)})

    if not rows:
        return

    from collections import Counter
    por_rubro = Counter(r["rubro"] for r in rows)
    por_ciudad = Counter(r["ciudad"] for r in rows)
    por_tipo = Counter(r["tipo_web"] for r in rows)

    ws.append(["Seccion", "Valor", "Total"])
    ws["A1"].font = Font(bold=True)
    ws["B1"].font = Font(bold=True)
    ws["C1"].font = Font(bold=True)

    ws.append(["Total leads", "", len(rows)])
    ws.append([])

    ws.append(["Por rubro", "", ""])
    for rubro, total in por_rubro.most_common():
        ws.append(["", rubro, total])

    ws.append([])
    ws.append(["Por ciudad", "", ""])
    for ciudad, total in por_ciudad.most_common():
        ws.append(["", ciudad, total])

    ws.append([])
    ws.append(["Por tipo_web", "", ""])
    for tipo, total in por_tipo.most_common():
        ws.append(["", tipo, total])

    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["B"].width = 36
    ws.column_dimensions["C"].width = 10
