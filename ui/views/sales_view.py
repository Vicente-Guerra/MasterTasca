from datetime import datetime
import os
import subprocess
import sys
from tkinter import StringVar, messagebox, filedialog
import ttkbootstrap as tb
from ttkbootstrap.constants import LEFT, RIGHT, BOTH, X, END, W

from config import COLORS
from database.repository import SalesRepository
from services.currency_service import CurrencyService
from services.excel_exporter import exportar_cierre_ventas_excel

class SalesView(tb.Frame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, style="AppBackground.TFrame", **kwargs)
        self.sales_repo = SalesRepository()
        self.currency_service = CurrencyService.get_instance()
        self.currency_service.subscribe(self._on_currency_changed)

        # Iconos de Google Material
        from ui.icons import get_icon_image
        self.ico_search = get_icon_image("search", size=16, color="#adb5bd")
        self.ico_cash = get_icon_image("cash", size=20, color=COLORS["success"])
        self.ico_bag = get_icon_image("bag", size=20, color=COLORS["primary"])
        self.ico_receipt = get_icon_image("receipt", size=20, color=COLORS["warning"])
        self.ico_chart = get_icon_image("chart", size=20, color=COLORS["info"])
        self.ico_star = get_icon_image("star", size=20, color="#f39c12")
        self.ico_excel = get_icon_image("excel", size=18, color="#ffffff")
        self.vista_actual = "tickets"

        self._crear_layout()

    def _crear_layout(self):
        # 1. Tarjetas de Métricas del Día con iconos
        metrics_frame = tb.Frame(self, style="AppBackground.TFrame")
        metrics_frame.pack(fill=X, pady=(0, 15))

        self.card_total, self.card_total_sub = self._crear_tarjeta_metrica(
            metrics_frame, "Ventas Totales Hoy", "$0.00", COLORS["success"], self.ico_cash, "≈ Bs. 0.00"
        )
        self.card_top_prod, self.card_top_prod_sub = self._crear_tarjeta_metrica(
            metrics_frame, "Producto Más Vendido", "Sin ventas", "#f39c12", self.ico_star, "0 unidades vendidas"
        )
        self.card_items, self.card_items_sub = self._crear_tarjeta_metrica(
            metrics_frame, "Unidades Vendidas", "0 unid.", COLORS["primary"], self.ico_bag, "de 0 productos"
        )
        self.card_trans, self.card_trans_sub = self._crear_tarjeta_metrica(
            metrics_frame, "Transacciones Hoy", "0 ventas", COLORS["warning"], self.ico_receipt, "Ticket Prom.: $0.00"
        )

        # 2. Barra de Control y Búsqueda Superior
        filter_bar = tb.Frame(self, bootstyle="dark", padding=12)
        filter_bar.pack(fill=X, pady=(0, 15))

        # Selector de Vista: Tickets vs Unidades por Producto
        view_toggle_frame = tb.Frame(filter_bar, bootstyle="dark")
        view_toggle_frame.pack(side=LEFT, padx=(0, 15))

        self.btn_view_tickets = tb.Button(
            view_toggle_frame,
            text=" 🧾 Historial de Tickets",
            bootstyle="primary",
            command=lambda: self.cambiar_modo_vista("tickets"),
            cursor="hand2"
        )
        self.btn_view_tickets.pack(side=LEFT, padx=(0, 4))

        self.btn_view_prods = tb.Button(
            view_toggle_frame,
            text=" 📊 Unidades por Producto",
            bootstyle="outline-secondary",
            command=lambda: self.cambiar_modo_vista("productos"),
            cursor="hand2"
        )
        self.btn_view_prods.pack(side=LEFT)

        self.search_sales_var = StringVar()
        self.search_sales_var.trace_add("write", lambda *args: self.actualizar_tabla_ventas())

        tb.Label(filter_bar, image=self.ico_search, bootstyle="inverse-dark").pack(side=LEFT, padx=(0, 4))
        tb.Label(
            filter_bar,
            text="Buscar:",
            font=("Inter", 9, "bold"),
            bootstyle="inverse-dark"
        ).pack(side=LEFT, padx=(0, 5))

        tb.Entry(
            filter_bar,
            textvariable=self.search_sales_var,
            width=26,
            font=("Inter", 10)
        ).pack(side=LEFT)

        # Botón de Cierre de Ventas del Día (Exportar a Excel)
        self.btn_cierre = tb.Button(
            filter_bar,
            text=" Cierre de Ventas (Excel)",
            image=self.ico_excel,
            compound=LEFT,
            bootstyle="success",
            command=self.cerrar_ventas_del_dia,
            cursor="hand2"
        )
        self.btn_cierre.pack(side=RIGHT, padx=(10, 5))

        self.lbl_counter = tb.Label(
            filter_bar,
            text="0 registros",
            font=("Inter", 9),
            foreground="#adb5bd",
            bootstyle="inverse-dark"
        )
        self.lbl_counter.pack(side=RIGHT, padx=5)

        # 3. Contenedores de Tablas con Scrollbar
        self.main_table_container = tb.Frame(self, style="AppBackground.TFrame")
        self.main_table_container.pack(expand=True, fill=BOTH)

        # 3A. Tabla de Tickets de Venta
        self.table_container_tickets = tb.Frame(self.main_table_container, style="AppBackground.TFrame")
        columns_tickets = ("id", "fecha", "hora", "items", "metodo", "referencia", "total_usd", "total_ves")
        self.tree_sales = tb.Treeview(self.table_container_tickets, columns=columns_tickets, show="headings", bootstyle="dark")

        scroll_y_tickets = tb.Scrollbar(self.table_container_tickets, orient="vertical", bootstyle="round", command=self.tree_sales.yview)
        self.tree_sales.configure(yscrollcommand=scroll_y_tickets.set)

        self.tree_sales.heading("id", text="ID Ticket", anchor="center")
        self.tree_sales.heading("fecha", text="Fecha", anchor="center")
        self.tree_sales.heading("hora", text="Hora", anchor="center")
        self.tree_sales.heading("items", text="Ítems Comprados", anchor="center")
        self.tree_sales.heading("metodo", text="Método Pago", anchor="center")
        self.tree_sales.heading("referencia", text="N° Referencia", anchor="center")
        self.tree_sales.heading("total_usd", text="Total ($ USD)", anchor="center")
        self.tree_sales.heading("total_ves", text="Total (Bs. VES)", anchor="center")

        self.tree_sales.column("id", width=100, minwidth=80, stretch=True, anchor="center")
        self.tree_sales.column("fecha", width=105, minwidth=85, stretch=True, anchor="center")
        self.tree_sales.column("hora", width=105, minwidth=85, stretch=True, anchor="center")
        self.tree_sales.column("items", width=220, minwidth=150, stretch=True, anchor="center")
        self.tree_sales.column("metodo", width=130, minwidth=100, stretch=True, anchor="center")
        self.tree_sales.column("referencia", width=105, minwidth=80, stretch=True, anchor="center")
        self.tree_sales.column("total_usd", width=115, minwidth=85, stretch=True, anchor="center")
        self.tree_sales.column("total_ves", width=125, minwidth=90, stretch=True, anchor="center")

        self.tree_sales.tag_configure("fila_par", background="#22262a")
        self.tree_sales.tag_configure("fila_impar", background="#2a2e33")

        self.tree_sales.pack(side=LEFT, expand=True, fill=BOTH)
        scroll_y_tickets.pack(side=RIGHT, fill="y")

        # 3B. Tabla de Unidades Vendidas por Producto
        self.table_container_prods = tb.Frame(self.main_table_container, style="AppBackground.TFrame")
        columns_prods = ("rank", "producto", "unidades", "total_usd", "total_ves", "porcentaje")
        self.tree_prods = tb.Treeview(self.table_container_prods, columns=columns_prods, show="headings", bootstyle="dark")

        scroll_y_prods = tb.Scrollbar(self.table_container_prods, orient="vertical", bootstyle="round", command=self.tree_prods.yview)
        self.tree_prods.configure(yscrollcommand=scroll_y_prods.set)

        self.tree_prods.heading("rank", text="# Rank", anchor="center")
        self.tree_prods.heading("producto", text="Producto Vendido", anchor="center")
        self.tree_prods.heading("unidades", text="Unidades Vendidas", anchor="center")
        self.tree_prods.heading("total_usd", text="Total Generado ($ USD)", anchor="center")
        self.tree_prods.heading("total_ves", text="Total Generado (Bs. VES)", anchor="center")
        self.tree_prods.heading("porcentaje", text="% de Ventas Hoy", anchor="center")

        self.tree_prods.column("rank", width=80, minwidth=60, stretch=True, anchor="center")
        self.tree_prods.column("producto", width=280, minwidth=180, stretch=True, anchor="center")
        self.tree_prods.column("unidades", width=170, minwidth=110, stretch=True, anchor="center")
        self.tree_prods.column("total_usd", width=170, minwidth=110, stretch=True, anchor="center")
        self.tree_prods.column("total_ves", width=180, minwidth=120, stretch=True, anchor="center")
        self.tree_prods.column("porcentaje", width=140, minwidth=90, stretch=True, anchor="center")

        self.tree_prods.tag_configure("fila_par", background="#22262a")
        self.tree_prods.tag_configure("fila_impar", background="#2a2e33")

        self.tree_prods.pack(side=LEFT, expand=True, fill=BOTH)
        scroll_y_prods.pack(side=RIGHT, fill="y")

        # Iniciar mostrando vista de tickets
        self.table_container_tickets.pack(expand=True, fill=BOTH)

    def cambiar_modo_vista(self, modo: str):
        self.vista_actual = modo
        if modo == "tickets":
            self.table_container_prods.pack_forget()
            self.table_container_tickets.pack(expand=True, fill=BOTH)
            self.btn_view_tickets.configure(bootstyle="primary")
            self.btn_view_prods.configure(bootstyle="outline-secondary")
        else:
            self.table_container_tickets.pack_forget()
            self.table_container_prods.pack(expand=True, fill=BOTH)
            self.btn_view_prods.configure(bootstyle="primary")
            self.btn_view_tickets.configure(bootstyle="outline-secondary")
        self.actualizar_tabla_ventas()

    def _on_currency_changed(self):
        """Callback al cambiar de moneda o actualizar la tasa BCV."""
        self.actualizar_tabla_ventas()

    def _crear_tarjeta_metrica(self, parent, titulo: str, valor_inicial: str, color_hex: str, icon_img=None, subtitulo_inicial: str = ""):
        card = tb.Frame(parent, bootstyle="dark", padding=(15, 12))
        card.pack(side=LEFT, expand=True, fill=X, padx=5)

        top_box = tb.Frame(card, bootstyle="dark")
        top_box.pack(fill=X)

        tb.Label(
            top_box,
            text=titulo.upper(),
            font=("Inter", 8, "bold"),
            foreground="#adb5bd",
            bootstyle="inverse-dark"
        ).pack(side=LEFT, anchor=W)

        if icon_img:
            tb.Label(top_box, image=icon_img, bootstyle="inverse-dark").pack(side=RIGHT)

        lbl_val = tb.Label(
            card,
            text=valor_inicial,
            font=("Inter", 16, "bold"),
            foreground=color_hex,
            bootstyle="inverse-dark"
        )
        lbl_val.pack(anchor=W, pady=(4, 0))

        lbl_sub = tb.Label(
            card,
            text=subtitulo_inicial,
            font=("Inter", 9, "bold"),
            foreground="#0dcaf0",
            bootstyle="inverse-dark"
        )
        if subtitulo_inicial is not None:
            lbl_sub.pack(anchor=W, pady=(2, 0))

        return lbl_val, lbl_sub

    def _formatear_fecha(self, fecha_str: str) -> str:
        """Convierte YYYY-MM-DD al formato legible DD/MM/YYYY."""
        try:
            partes = fecha_str.split("-")
            if len(partes) == 3:
                return f"{partes[2]}/{partes[1]}/{partes[0]}"
        except Exception:
            pass
        return fecha_str

    def _formatear_hora(self, hora_str: str) -> str:
        """Convierte HH:MM:SS de formato 24h a 12h con AM/PM (ej: '08:09:10 PM')."""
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

    def actualizar_tabla_ventas(self):
        # 1. Limpiar ambas tablas
        for row in self.tree_sales.get_children():
            self.tree_sales.delete(row)

        for row in self.tree_prods.get_children():
            self.tree_prods.delete(row)

        # 2. Consultar datos y métricas
        metrics = self.sales_repo.get_today_metrics()
        prods_sold = self.sales_repo.get_products_sold_today()
        top_product = prods_sold[0] if prods_sold else None

        bcv_rate = self.currency_service.bcv_rate
        tot_usd = metrics["total_sales"]
        tot_ves = tot_usd * bcv_rate

        # 3. Actualizar Tarjetas KPI Superiores
        # A) Ventas Totales Hoy (muestra tanto USD como lo ganado en Bs.)
        self.card_total.configure(text=f"${tot_usd:,.2f} USD")
        self.card_total_sub.configure(text=f"≈ Bs. {tot_ves:,.2f} VES", foreground="#0dcaf0")

        # B) Producto Más Vendido
        if top_product:
            p_name = top_product["product_name"]
            display_name = p_name if len(p_name) <= 18 else (p_name[:16] + "...")
            self.card_top_prod.configure(text=display_name)
            self.card_top_prod_sub.configure(
                text=f"{top_product['total_qty']} unidades  (${top_product['total_amount']:,.2f})",
                foreground="#f39c12"
            )
        else:
            self.card_top_prod.configure(text="Sin ventas aún")
            self.card_top_prod_sub.configure(text="0 unidades registradas", foreground="#adb5bd")

        # C) Unidades Vendidas
        self.card_items.configure(text=f"{metrics['total_items']} unidades")
        cant_dist = len(prods_sold)
        self.card_items_sub.configure(
            text=f"en {cant_dist} {'producto' if cant_dist == 1 else 'productos'} distintos",
            foreground="#adb5bd"
        )

        # D) Transacciones
        self.card_trans.configure(text=f"{metrics['total_transactions']} ventas")
        avg_usd = metrics["avg_ticket"]
        self.card_trans_sub.configure(text=f"Ticket Prom.: ${avg_usd:.2f}", foreground="#ffc107")

        query = self.search_sales_var.get().lower().strip() if hasattr(self, "search_sales_var") else ""

        # 4. Poblar Tabla de Tickets
        ventas = self.sales_repo.get_sales_for_today()
        filtradas_tickets = []
        for s in ventas:
            hora_12h = self._formatear_hora(s.time_str)
            texto_busqueda = f"{s.ticket_code} {s.date_str} {s.time_str} {hora_12h} {s.payment_method} {s.reference} {s.items_summary}".lower()
            if not query or query in texto_busqueda:
                filtradas_tickets.append(s)

        for idx, s in enumerate(filtradas_tickets):
            tag = "fila_par" if idx % 2 == 0 else "fila_impar"
            hora_12h = self._formatear_hora(s.time_str)
            total_ves = s.total * bcv_rate
            self.tree_sales.insert(
                "",
                END,
                values=(
                    s.ticket_code,
                    self._formatear_fecha(s.date_str),
                    hora_12h,
                    s.items_summary,
                    s.payment_method,
                    s.reference if s.reference else "-",
                    f"${s.total:,.2f}",
                    f"Bs. {total_ves:,.2f}"
                ),
                tags=(tag,)
            )

        # 5. Poblar Tabla de Unidades por Producto
        filtrados_prods = [
            p for p in prods_sold
            if not query or query in p["product_name"].lower()
        ]

        total_items_global = metrics["total_items"]
        for idx, p in enumerate(filtrados_prods):
            tag = "fila_par" if idx % 2 == 0 else "fila_impar"
            medalla = "1 🥇" if idx == 0 else ("2 🥈" if idx == 1 else ("3 🥉" if idx == 2 else f"{idx + 1}"))
            p_usd = p["total_amount"]
            p_ves = p_usd * bcv_rate
            pct = (p["total_qty"] / total_items_global * 100) if total_items_global > 0 else 0.0

            self.tree_prods.insert(
                "",
                END,
                values=(
                    medalla,
                    p["product_name"],
                    f"{p['total_qty']} unidades",
                    f"${p_usd:,.2f}",
                    f"Bs. {p_ves:,.2f}",
                    f"{pct:.1f}%"
                ),
                tags=(tag,)
            )

        # 6. Contador dinámico en barra superior
        if hasattr(self, "lbl_counter"):
            if self.vista_actual == "tickets":
                cant = len(filtradas_tickets)
                self.lbl_counter.configure(text=f"{cant} {'venta' if cant == 1 else 'ventas'}")
            else:
                cant_p = len(filtrados_prods)
                sum_u = sum(p["total_qty"] for p in filtrados_prods)
                self.lbl_counter.configure(text=f"{cant_p} {'producto' if cant_p == 1 else 'productos'}  ({sum_u} unid.)")

    def cerrar_ventas_del_dia(self):
        """Ejecuta el cierre de ventas del día y exporta el reporte a Excel (.xlsx)."""
        metrics = self.sales_repo.get_today_metrics()
        total_trans = metrics.get("total_transactions", 0)

        if total_trans == 0:
            messagebox.showwarning(
                "Sin Ventas para Cierre",
                "No hay ventas registradas en el día de hoy para realizar el cierre de caja.",
                parent=self
            )
            return

        today_dt = datetime.now()
        today_display = today_dt.strftime("%d/%m/%Y")
        today_iso = today_dt.strftime("%Y-%m-%d")
        bcv_rate = self.currency_service.bcv_rate

        tot_usd = metrics["total_sales"]
        tot_ves = tot_usd * bcv_rate
        avg_usd = metrics["avg_ticket"]
        avg_ves = avg_usd * bcv_rate

        prods_sold = self.sales_repo.get_products_sold_today()
        top_product = prods_sold[0] if prods_sold else None
        top_txt = f"{top_product['product_name']} ({top_product['total_qty']} unid.)" if top_product else "Sin ventas"

        resumen_texto = (
            f"¿Desea realizar el Cierre de Ventas del día {today_display}?\n\n"
            f"• Ventas Totales: ${tot_usd:,.2f} USD  /  Bs. {tot_ves:,.2f} VES\n"
            f"• Producto Más Vendido: {top_txt}\n"
            f"• Total Unidades Vendidas: {metrics['total_items']} unidades\n"
            f"• Total Transacciones: {total_trans} ventas\n"
            f"• Ticket Promedio: ${avg_usd:,.2f} USD  /  Bs. {avg_ves:,.2f} VES\n"
            f"• Tasa Oficial BCV: {bcv_rate:.2f} Bs/$\n\n"
            "Se generará un archivo Excel (.xlsx) con:\n"
            "  1. Resumen ejecutivo y producto más vendido.\n"
            "  2. Ranking y unidades vendidas de cada producto.\n"
            "  3. Detalle completo de transacciones del día."
        )

        confirmar = messagebox.askyesno(
            "Confirmar Cierre de Ventas",
            resumen_texto,
            icon="question",
            parent=self
        )
        if not confirmar:
            return

        archivo_sugerido = f"Cierre_Ventas_{today_iso}.xlsx"
        file_path = filedialog.asksaveasfilename(
            parent=self,
            title="Guardar Cierre de Ventas en Excel",
            initialfile=archivo_sugerido,
            defaultextension=".xlsx",
            filetypes=[("Libro de Excel (*.xlsx)", "*.xlsx"), ("Todos los archivos", "*.*")]
        )

        if not file_path:
            return

        try:
            ventas = self.sales_repo.get_sales_for_today()
            exportar_cierre_ventas_excel(
                file_path=file_path,
                sales=ventas,
                metrics=metrics,
                bcv_rate=bcv_rate,
                products_sold=prods_sold,
                currency_symbol=self.currency_service.symbol,
                is_ves=self.currency_service.is_ves
            )

            # Cerrar las ventas y resetear el control de ventas para un nuevo día
            self.sales_repo.close_current_sales()
            self.actualizar_tabla_ventas()

            messagebox.showinfo(
                "Cierre Realizado con Éxito",
                f"¡El Cierre de Ventas del día se exportó con éxito!\n\n"
                f"✨ El control de ventas ha sido reseteado para el nuevo día.\n\n"
                f"📁 Archivo guardado en:\n{file_path}",
                parent=self
            )

        except Exception as e:
            messagebox.showerror(
                "Error al Exportar",
                f"Ocurrió un error al generar el archivo Excel:\n{e}",
                parent=self
            )

    def _abrir_archivo(self, file_path: str):
        """Abre el archivo generado en el visor predeterminado del sistema operativo."""
        try:
            if sys.platform.startswith("win"):
                os.startfile(file_path)
            elif sys.platform.startswith("darwin"):
                subprocess.Popen(["open", file_path])
            else:
                subprocess.Popen(["xdg-open", file_path])
        except Exception:
            pass

