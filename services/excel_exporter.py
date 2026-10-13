"""
Servicio para la exportación de reportes de Cierre de Ventas a formato Excel (.xlsx).
Genera un archivo profesional con métricas ejecutivas, desglose de unidades vendidas por producto
y detalle de transacciones.
"""
from datetime import datetime
from typing import List, Optional
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from models.sale import Sale


def formatear_hora_12h(hora_str: str) -> str:
    """Convierte HH:MM:SS o HH:MM a formato 12 horas con AM/PM (ej: '08:09:10 PM')."""
    if not hora_str:
        return ""
    try:
        partes = str(hora_str).strip().split(":")
        if len(partes) >= 2:
            hh = int(partes[0])
            mm = int(partes[1])
            ss = int(partes[2]) if len(partes) >= 3 else 0
            periodo = "AM" if hh < 12 else "PM"
            hh_12 = 12 if (hh % 12 == 0) else (hh % 12)
            return f"{hh_12:02d}:{mm:02d}:{ss:02d} {periodo}"
    except Exception:
        pass
    return str(hora_str)


def _style_range(ws, min_col, min_row, max_col, max_row, font=None, fill=None, border=None, alignment=None):
    """Aplica estilos consistentes a un rango de celdas en openpyxl."""
    for r in range(min_row, max_row + 1):
        for c in range(min_col, max_col + 1):
            cell = ws.cell(row=r, column=c)
            if font is not None:
                cell.font = font
            if fill is not None:
                cell.fill = fill
            if border is not None:
                cell.border = border
            if alignment is not None:
                cell.alignment = alignment


def exportar_cierre_ventas_excel(
    file_path: str,
    sales: List[Sale],
    metrics: dict,
    bcv_rate: float,
    products_sold: Optional[List[dict]] = None,
    currency_symbol: str = "$",
    is_ves: bool = False
) -> str:
    """
    Genera un archivo Excel (.xlsx) con el Cierre de Ventas del Día.

    Incluye:
    1. Resumen Ejecutivo (Ventas Totales USD y Bs. VES, Producto Más Vendido, Unidades Totales, Transacciones).
    2. Tabla de Unidades Vendidas por Producto (Ranking, Producto, Unidades, Total USD, Total Bs. VES, % de Ventas).
    3. Detalle completo de tickets de venta (ID, Fecha, Hora, Ítems, Método, Referencia, Totales).
    4. Pestaña dedicada 'Unidades por Producto' para gestión de inventario y ventas.
    """
    if products_sold is None:
        try:
            from database.repository import SalesRepository
            products_sold = SalesRepository().get_products_sold_today()
        except Exception:
            products_sold = []

    wb = openpyxl.Workbook()

    # =========================================================
    # ESTILOS Y COLORES CORPORATIVOS
    # =========================================================
    font_title = Font(name="Calibri", size=15, bold=True, color="FFFFFF")
    font_subtitle = Font(name="Calibri", size=9, italic=True, color="FFFFFF")
    font_section = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    font_header = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    font_bold = Font(name="Calibri", size=10, bold=True, color="1F2937")
    font_regular = Font(name="Calibri", size=10, color="1F2937")
    font_total = Font(name="Calibri", size=11, bold=True, color="0F5132")
    font_top_product = Font(name="Calibri", size=10, bold=True, color="92400E")

    fill_navy = PatternFill(start_color="1B2A4A", end_color="1B2A4A", fill_type="solid")
    fill_slate = PatternFill(start_color="2C3E50", end_color="2C3E50", fill_type="solid")
    fill_amber = PatternFill(start_color="B45309", end_color="B45309", fill_type="solid")
    fill_amber_light = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
    fill_green = PatternFill(start_color="198754", end_color="198754", fill_type="solid")
    fill_dark = PatternFill(start_color="212529", end_color="212529", fill_type="solid")
    fill_zebra = PatternFill(start_color="F8F9FA", end_color="F8F9FA", fill_type="solid")
    fill_kpi = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
    fill_total_row = PatternFill(start_color="D1E7DD", end_color="D1E7DD", fill_type="solid")

    thin_border_side = Side(style="thin", color="CBD5E1")
    cell_border = Border(left=thin_border_side, right=thin_border_side, top=thin_border_side, bottom=thin_border_side)
    double_bottom_side = Side(style="double", color="198754")
    total_border = Border(top=thin_border_side, bottom=double_bottom_side, left=thin_border_side, right=thin_border_side)

    align_center = Alignment(horizontal="center", vertical="center")
    align_left = Alignment(horizontal="left", vertical="center")
    align_right = Alignment(horizontal="right", vertical="center")
    align_wrap_left = Alignment(horizontal="left", vertical="center", wrap_text=True)

    now = datetime.now()
    fecha_cierre = now.strftime("%d/%m/%Y")
    hora_cierre = now.strftime("%I:%M:%S %p")

    total_sales_usd = metrics.get("total_sales", 0.0)
    total_sales_ves = total_sales_usd * bcv_rate
    total_items = metrics.get("total_items", 0)
    total_trans = metrics.get("total_transactions", 0)
    avg_ticket_usd = metrics.get("avg_ticket", 0.0)
    avg_ticket_ves = avg_ticket_usd * bcv_rate

    top_prod = products_sold[0] if products_sold else None
    top_prod_name = top_prod["product_name"] if top_prod else "Sin ventas registradas"
    top_prod_sub = (
        f"{top_prod['total_qty']} unidades  (${top_prod['total_amount']:,.2f} USD  /  Bs. {top_prod['total_amount'] * bcv_rate:,.2f} VES)"
        if top_prod else "-"
    )
    num_prods_dist = len(products_sold) if products_sold else 0

    # =========================================================
    # HOJA 1: CIERRE GENERAL DE VENTAS
    # =========================================================
    ws = wb.active
    ws.title = "Cierre de Ventas"
    ws.views.sheetView[0].showGridLines = True

    # 1. ENCABEZADO INSTITUCIONAL (Filas 1-2)
    ws.merge_cells("A1:H1")
    cell_t1 = ws["A1"]
    cell_t1.value = "TASCA MASTER — REPORTE DE CIERRE DE VENTAS"
    cell_t1.font = font_title
    cell_t1.fill = fill_navy
    cell_t1.alignment = align_center
    ws.row_dimensions[1].height = 32

    ws.merge_cells("A2:H2")
    cell_t2 = ws["A2"]
    cell_t2.value = f"Fecha de Cierre: {fecha_cierre}   |   Hora de Cierre: {hora_cierre}   |   Tasa Oficial BCV: {bcv_rate:.2f} Bs/$"
    cell_t2.font = font_subtitle
    cell_t2.fill = fill_slate
    cell_t2.alignment = align_center
    ws.row_dimensions[2].height = 20

    ws.row_dimensions[3].height = 10

    # 2. RESUMEN EJECUTIVO / KPIS (Filas 4-9)
    ws.merge_cells("A4:H4")
    cell_kpi_header = ws["A4"]
    cell_kpi_header.value = "RESUMEN DE MÉTRICAS DEL DÍA"
    cell_kpi_header.font = font_section
    cell_kpi_header.fill = fill_slate
    cell_kpi_header.alignment = align_left
    ws.row_dimensions[4].height = 22

    kpi_rows = [
        ("Ventas Totales Hoy:", f"${total_sales_usd:,.2f} USD", f"Bs. {total_sales_ves:,.2f} VES", fill_kpi, font_bold),
        ("Producto Más Vendido (Top #1):", top_prod_name, top_prod_sub, fill_amber_light, font_top_product),
        ("Unidades Vendidas Hoy:", f"{total_items} unidades", f"en {num_prods_dist} {'producto' if num_prods_dist == 1 else 'productos'} distintos", fill_kpi, font_regular),
        ("Transacciones Realizadas:", f"{total_trans} ventas", f"Ticket Promedio: ${avg_ticket_usd:,.2f} USD  /  Bs. {avg_ticket_ves:,.2f} VES", fill_kpi, font_regular),
    ]

    for idx, (label, val1, val2, bg_fill, f_style) in enumerate(kpi_rows, start=5):
        ws.row_dimensions[idx].height = 22

        # Col A-B: Etiqueta
        ws.merge_cells(start_row=idx, start_column=1, end_row=idx, end_column=2)
        c_label = ws.cell(row=idx, column=1, value=label)
        _style_range(ws, 1, idx, 2, idx, font=font_bold, fill=bg_fill, border=cell_border, alignment=align_left)

        # Col C-D: Valor Principal
        ws.merge_cells(start_row=idx, start_column=3, end_row=idx, end_column=4)
        c_v1 = ws.cell(row=idx, column=3, value=val1)
        _style_range(ws, 3, idx, 4, idx, font=f_style, fill=bg_fill, border=cell_border, alignment=align_center)

        # Col E-H: Subtítulo / Ganancia en Bs / Detalle
        ws.merge_cells(start_row=idx, start_column=5, end_row=idx, end_column=8)
        c_v2 = ws.cell(row=idx, column=5, value=val2)
        _style_range(ws, 5, idx, 8, idx, font=f_style, fill=bg_fill, border=cell_border, alignment=align_center)

    ws.row_dimensions[9].height = 12

    # 3. TABLA: UNIDADES VENDIDAS POR PRODUCTO
    ws.merge_cells("A10:H10")
    cell_prod_title = ws["A10"]
    cell_prod_title.value = "UNIDADES VENDIDAS DE CADA PRODUCTO (RANKING)"
    cell_prod_title.font = font_section
    cell_prod_title.fill = fill_amber
    cell_prod_title.alignment = align_left
    ws.row_dimensions[10].height = 24

    prod_headers = [
        ("Rank", 1, 1),
        ("Producto Vendido", 2, 4),
        ("Unidades Vendidas", 5, 5),
        ("% de Ventas", 6, 6),
        ("Total ($ USD)", 7, 7),
        ("Total (Bs. VES)", 8, 8),
    ]

    ws.row_dimensions[11].height = 22
    for title, col_s, col_e in prod_headers:
        if col_s != col_e:
            ws.merge_cells(start_row=11, start_column=col_s, end_row=11, end_column=col_e)
        ws.cell(row=11, column=col_s, value=title)
        _style_range(ws, col_s, 11, col_e, 11, font=font_header, fill=fill_dark, border=cell_border, alignment=align_center)

    cur_row = 12
    if products_sold:
        for idx, p in enumerate(products_sold):
            ws.row_dimensions[cur_row].height = 21
            is_even = (idx % 2 == 0)
            row_fill = PatternFill(fill_type=None) if is_even else fill_zebra
            rank_label = f"1° 🥇" if idx == 0 else (f"2° 🥈" if idx == 1 else (f"3° 🥉" if idx == 2 else f"{idx + 1}°"))

            p_qty = p["total_qty"]
            p_usd = p["total_amount"]
            p_ves = p_usd * bcv_rate
            pct = (p_qty / total_items * 100) if total_items > 0 else 0.0

            # Rank
            c_rank = ws.cell(row=cur_row, column=1, value=rank_label)
            c_rank.font = font_bold
            c_rank.alignment = align_center
            c_rank.border = cell_border
            if row_fill.fill_type: c_rank.fill = row_fill

            # Producto (Col 2 a 4 combinadas)
            ws.merge_cells(start_row=cur_row, start_column=2, end_row=cur_row, end_column=4)
            c_pname = ws.cell(row=cur_row, column=2, value=p["product_name"])
            _style_range(ws, 2, cur_row, 4, cur_row, font=font_bold, fill=row_fill if row_fill.fill_type else None, border=cell_border, alignment=align_left)

            # Unidades Vendidas
            c_qty = ws.cell(row=cur_row, column=5, value=f"{p_qty} unid.")
            c_qty.font = font_bold
            c_qty.alignment = align_center
            c_qty.border = cell_border
            if row_fill.fill_type: c_qty.fill = row_fill

            # % de Ventas
            c_pct = ws.cell(row=cur_row, column=6, value=f"{pct:.1f}%")
            c_pct.font = font_regular
            c_pct.alignment = align_center
            c_pct.border = cell_border
            if row_fill.fill_type: c_pct.fill = row_fill

            # Total USD
            c_pusd = ws.cell(row=cur_row, column=7, value=round(p_usd, 2))
            c_pusd.font = font_bold
            c_pusd.alignment = align_right
            c_pusd.border = cell_border
            c_pusd.number_format = "$#,##0.00"
            if row_fill.fill_type: c_pusd.fill = row_fill

            # Total VES
            c_pves = ws.cell(row=cur_row, column=8, value=round(p_ves, 2))
            c_pves.font = font_bold
            c_pves.alignment = align_right
            c_pves.border = cell_border
            c_pves.number_format = '"Bs. "#,##0.00'
            if row_fill.fill_type: c_pves.fill = row_fill

            cur_row += 1
    else:
        # Fila sin productos vendidos
        ws.row_dimensions[cur_row].height = 22
        ws.merge_cells(start_row=cur_row, start_column=1, end_row=cur_row, end_column=8)
        c_empty = ws.cell(row=cur_row, column=1, value="No se registraron productos vendidos en el día.")
        _style_range(ws, 1, cur_row, 8, cur_row, font=font_regular, fill=fill_zebra, border=cell_border, alignment=align_center)
        cur_row += 1

    # Fila de Totales de la Tabla de Productos
    ws.row_dimensions[cur_row].height = 22
    ws.merge_cells(start_row=cur_row, start_column=1, end_row=cur_row, end_column=4)
    ws.cell(row=cur_row, column=1, value="TOTAL UNIDADES Y RECAUDADO:")
    _style_range(ws, 1, cur_row, 4, cur_row, font=font_total, fill=fill_total_row, border=total_border, alignment=align_right)

    c_tot_qty = ws.cell(row=cur_row, column=5, value=f"{total_items} unid.")
    c_tot_qty.font = font_total
    c_tot_qty.alignment = align_center
    c_tot_qty.fill = fill_total_row
    c_tot_qty.border = total_border

    c_tot_pct = ws.cell(row=cur_row, column=6, value="100.0%")
    c_tot_pct.font = font_total
    c_tot_pct.alignment = align_center
    c_tot_pct.fill = fill_total_row
    c_tot_pct.border = total_border

    c_tot_usd_p = ws.cell(row=cur_row, column=7, value=round(total_sales_usd, 2))
    c_tot_usd_p.font = font_total
    c_tot_usd_p.alignment = align_right
    c_tot_usd_p.fill = fill_total_row
    c_tot_usd_p.border = total_border
    c_tot_usd_p.number_format = "$#,##0.00"

    c_tot_ves_p = ws.cell(row=cur_row, column=8, value=round(total_sales_ves, 2))
    c_tot_ves_p.font = font_total
    c_tot_ves_p.alignment = align_right
    c_tot_ves_p.fill = fill_total_row
    c_tot_ves_p.border = total_border
    c_tot_ves_p.number_format = '"Bs. "#,##0.00'

    cur_row += 1

    # Separador
    ws.row_dimensions[cur_row].height = 14
    cur_row += 1

    # 4. TABLA: DETALLE COMPLETO DE TICKETS / TRANSACCIONES
    ws.merge_cells(start_row=cur_row, start_column=1, end_row=cur_row, end_column=8)
    cell_tx_title = ws.cell(row=cur_row, column=1, value="DETALLE DE TICKETS Y TRANSACCIONES DEL DÍA")
    cell_tx_title.font = font_section
    cell_tx_title.fill = fill_green
    cell_tx_title.alignment = align_left
    ws.row_dimensions[cur_row].height = 24
    cur_row += 1

    tx_headers = [
        "ID Ticket",
        "Fecha",
        "Hora",
        "Ítems Comprados",
        "Método de Pago",
        "N° Referencia",
        "Total ($ USD)",
        "Total (Bs. VES)"
    ]

    ws.row_dimensions[cur_row].height = 22
    for col_idx, h_text in enumerate(tx_headers, start=1):
        c = ws.cell(row=cur_row, column=col_idx, value=h_text)
        c.font = font_header
        c.fill = fill_dark
        c.alignment = align_center
        c.border = cell_border
    cur_row += 1

    start_tx_row = cur_row
    for idx, s in enumerate(sales):
        ws.row_dimensions[cur_row].height = 22
        is_even = (idx % 2 == 0)
        row_fill = PatternFill(fill_type=None) if is_even else fill_zebra

        fecha_display = s.date_str
        try:
            partes = s.date_str.split("-")
            if len(partes) == 3:
                fecha_display = f"{partes[2]}/{partes[1]}/{partes[0]}"
        except Exception:
            pass

        t_ves = s.total * bcv_rate
        ref_display = s.reference if s.reference else "-"
        hora_display = formatear_hora_12h(s.time_str)

        row_data = [
            (s.ticket_code, align_center, font_bold, "@"),
            (fecha_display, align_center, font_regular, "@"),
            (hora_display, align_center, font_regular, "@"),
            (s.items_summary, align_wrap_left, font_regular, "@"),
            (s.payment_method, align_center, font_regular, "@"),
            (ref_display, align_center, font_regular, "@"),
            (round(s.total, 2), align_right, font_bold, "$#,##0.00"),
            (round(t_ves, 2), align_right, font_bold, '"Bs. "#,##0.00'),
        ]

        for col_idx, (val, alignment, font, num_format) in enumerate(row_data, start=1):
            cell = ws.cell(row=cur_row, column=col_idx, value=val)
            cell.alignment = alignment
            cell.font = font
            cell.border = cell_border
            if row_fill.fill_type:
                cell.fill = row_fill
            if num_format != "@":
                cell.number_format = num_format

        cur_row += 1

    # Fila de Totales de Tickets
    ws.row_dimensions[cur_row].height = 24
    ws.merge_cells(start_row=cur_row, start_column=1, end_row=cur_row, end_column=6)
    ws.cell(row=cur_row, column=1, value="TOTAL GENERAL VENTAS:")
    _style_range(ws, 1, cur_row, 6, cur_row, font=font_total, fill=fill_total_row, border=total_border, alignment=align_right)

    c_tot_usd_tx = ws.cell(row=cur_row, column=7, value=round(total_sales_usd, 2))
    c_tot_usd_tx.font = font_total
    c_tot_usd_tx.alignment = align_right
    c_tot_usd_tx.fill = fill_total_row
    c_tot_usd_tx.border = total_border
    c_tot_usd_tx.number_format = "$#,##0.00"

    c_tot_ves_tx = ws.cell(row=cur_row, column=8, value=round(total_sales_ves, 2))
    c_tot_ves_tx.font = font_total
    c_tot_ves_tx.alignment = align_right
    c_tot_ves_tx.fill = fill_total_row
    c_tot_ves_tx.border = total_border
    c_tot_ves_tx.number_format = '"Bs. "#,##0.00'

    # Ajuste de anchos para la Hoja 1
    min_widths_sheet1 = {
        1: 18,  # ID Ticket / Rank
        2: 14,  # Fecha
        3: 16,  # Hora 12h
        4: 38,  # Ítems Comprados
        5: 18,  # Método / Unidades
        6: 18,  # Referencia / % Ventas
        7: 18,  # Total USD
        8: 22,  # Total VES
    }

    for col_idx in range(1, 9):
        col_letter = get_column_letter(col_idx)
        max_len = min_widths_sheet1.get(col_idx, 16)
        # Buscar longitud en filas de datos de tickets
        for r in range(start_tx_row, cur_row):
            val = ws.cell(row=r, column=col_idx).value
            if val is not None and col_idx != 4:
                val_len = len(str(val))
                if val_len + 3 > max_len:
                    max_len = min(val_len + 3, 35)
        ws.column_dimensions[col_letter].width = max_len

    # =========================================================
    # HOJA 2: PESTAÑA DEDICADA 'UNIDADES POR PRODUCTO'
    # =========================================================
    ws2 = wb.create_sheet(title="Unidades por Producto")
    ws2.views.sheetView[0].showGridLines = True

    # Encabezado Hoja 2
    ws2.merge_cells("A1:F1")
    t1_s2 = ws2["A1"]
    t1_s2.value = "TASCA MASTER — REPORTE DE UNIDADES VENDIDAS POR PRODUCTO"
    t1_s2.font = font_title
    t1_s2.fill = fill_amber
    t1_s2.alignment = align_center
    ws2.row_dimensions[1].height = 30

    ws2.merge_cells("A2:F2")
    t2_s2 = ws2["A2"]
    t2_s2.value = f"Fecha: {fecha_cierre}   |   Tasa Oficial BCV: {bcv_rate:.2f} Bs/$   |   Total Unidades Vendidas: {total_items}"
    t2_s2.font = font_subtitle
    t2_s2.fill = fill_slate
    t2_s2.alignment = align_center
    ws2.row_dimensions[2].height = 20

    ws2.row_dimensions[3].height = 10

    # Encabezados de Columnas Hoja 2
    s2_headers = [
        "Posición #",
        "Producto Vendido",
        "Unidades Vendidas",
        "% de Participación",
        "Total Generado ($ USD)",
        "Total Generado (Bs. VES)"
    ]

    ws2.row_dimensions[4].height = 24
    for c_i, h_txt in enumerate(s2_headers, start=1):
        c_cell = ws2.cell(row=4, column=c_i, value=h_txt)
        c_cell.font = font_header
        c_cell.fill = fill_dark
        c_cell.alignment = align_center
        c_cell.border = cell_border

    r2 = 5
    if products_sold:
        for idx, p in enumerate(products_sold):
            ws2.row_dimensions[r2].height = 22
            is_even = (idx % 2 == 0)
            r_fill = PatternFill(fill_type=None) if is_even else fill_zebra
            rank_lbl = f"1° 🥇 (Líder)" if idx == 0 else (f"2° 🥈" if idx == 1 else (f"3° 🥉" if idx == 2 else f"{idx + 1}°"))

            p_qty = p["total_qty"]
            p_usd = p["total_amount"]
            p_ves = p_usd * bcv_rate
            pct = (p_qty / total_items * 100) if total_items > 0 else 0.0

            r2_data = [
                (rank_lbl, align_center, font_bold if idx == 0 else font_regular, "@"),
                (p["product_name"], align_left, font_bold, "@"),
                (f"{p_qty} unidades", align_center, font_bold, "@"),
                (f"{pct:.1f}%", align_center, font_regular, "@"),
                (round(p_usd, 2), align_right, font_bold, "$#,##0.00"),
                (round(p_ves, 2), align_right, font_bold, '"Bs. "#,##0.00'),
            ]

            for c_i, (val, alignment, font, num_format) in enumerate(r2_data, start=1):
                cell = ws2.cell(row=r2, column=c_i, value=val)
                cell.alignment = alignment
                cell.font = font
                cell.border = cell_border
                if r_fill.fill_type: cell.fill = r_fill
                if num_format != "@": cell.number_format = num_format

            r2 += 1
    else:
        ws2.row_dimensions[r2].height = 22
        ws2.merge_cells(start_row=r2, start_column=1, end_row=r2, end_column=6)
        ws2.cell(row=r2, column=1, value="No hay ventas de productos registradas en el día.")
        _style_range(ws2, 1, r2, 6, r2, font=font_regular, fill=fill_zebra, border=cell_border, alignment=align_center)
        r2 += 1

    # Totales Hoja 2
    ws2.row_dimensions[r2].height = 24
    ws2.merge_cells(start_row=r2, start_column=1, end_row=r2, end_column=2)
    ws2.cell(row=r2, column=1, value="TOTAL GENERAL:")
    _style_range(ws2, 1, r2, 2, r2, font=font_total, fill=fill_total_row, border=total_border, alignment=align_right)

    c_tot_u2 = ws2.cell(row=r2, column=3, value=f"{total_items} unidades")
    c_tot_u2.font = font_total
    c_tot_u2.alignment = align_center
    c_tot_u2.fill = fill_total_row
    c_tot_u2.border = total_border

    c_tot_p2 = ws2.cell(row=r2, column=4, value="100.0%")
    c_tot_p2.font = font_total
    c_tot_p2.alignment = align_center
    c_tot_p2.fill = fill_total_row
    c_tot_p2.border = total_border

    c_tot_usd2 = ws2.cell(row=r2, column=5, value=round(total_sales_usd, 2))
    c_tot_usd2.font = font_total
    c_tot_usd2.alignment = align_right
    c_tot_usd2.fill = fill_total_row
    c_tot_usd2.border = total_border
    c_tot_usd2.number_format = "$#,##0.00"

    c_tot_ves2 = ws2.cell(row=r2, column=6, value=round(total_sales_ves, 2))
    c_tot_ves2.font = font_total
    c_tot_ves2.alignment = align_right
    c_tot_ves2.fill = fill_total_row
    c_tot_ves2.border = total_border
    c_tot_ves2.number_format = '"Bs. "#,##0.00'

    widths_s2 = {1: 18, 2: 32, 3: 20, 4: 20, 5: 24, 6: 26}
    for c_i, w_val in widths_s2.items():
        ws2.column_dimensions[get_column_letter(c_i)].width = w_val

    wb.save(file_path)
    return file_path
