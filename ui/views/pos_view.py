"""
Vista de Punto de Venta (POS).
"""
import ttkbootstrap as tb
from ttkbootstrap.constants import LEFT, RIGHT, BOTH, X, Y, W, S, BOTTOM, END
from tkinter import messagebox, StringVar, Frame as TkFrame
from typing import Callable, Optional

from config import CATEGORIES, TAX_RATE, COLORS
from database.repository import ProductRepository, SalesRepository
from models.sale import Sale, SaleItem
from ui.utils import calcular_centro_pantalla, hacer_modal
from services.currency_service import CurrencyService
from services.settings_service import SettingsService

class PosView(tb.Frame):
    def __init__(self, parent, on_sale_completed: Optional[Callable] = None, **kwargs):
        super().__init__(parent, style="AppBackground.TFrame", **kwargs)
        self.on_sale_completed = on_sale_completed

        self.product_repo = ProductRepository()
        self.sales_repo = SalesRepository()
        self.currency_service = CurrencyService.get_instance()
        self.currency_service.subscribe(self._on_currency_changed)
        self.settings_service = SettingsService.get_instance()
        self.settings_service.subscribe(self._on_settings_changed)

        # Iconos de Google Material
        from ui.icons import get_icon_image
        self.ico_search = get_icon_image("search", size=16, color="#adb5bd")
        self.ico_receipt = get_icon_image("receipt", size=18, color=COLORS["warning"])
        self.ico_clear = get_icon_image("clear", size=14, color="#dc3545")
        self.ico_add = get_icon_image("add", size=18, color="#ffffff")
        self.ico_remove = get_icon_image("close", size=12, color="#dc3545")
        self.ico_cash = get_icon_image("cash", size=16, color="#ffffff")
        self.ico_card = get_icon_image("card", size=16, color="#ffffff")
        self.ico_mobile = get_icon_image("mobile_pay", size=16, color="#ffffff")
        self.ico_empty_cart = get_icon_image("pos", size=38, color="#6c757d")

        self.cart = []  # Lista de items en carrito: [{"id": int, "name": str, "price": float, "qty": int}]
        self.current_category = "Todos"

        self._crear_layout()
        self.actualizar_carrito_ui()

    def _crear_layout(self):
        # Panel izquierdo: Búsqueda, Filtros y Catálogo de Productos
        left_pos = tb.Frame(self, style="AppBackground.TFrame")
        left_pos.pack(side=LEFT, expand=True, fill=BOTH, padx=(0, 15))

        bar_frame = tb.Frame(left_pos, bootstyle="dark", padding=10)
        bar_frame.pack(fill=X, pady=(0, 15))

        self.search_var = StringVar()
        # Uso moderno de trace_add para evitar DeprecationWarning con Tcl 9 / Python 3.14
        self.search_var.trace_add("write", lambda *args: self.renderizar_grid_productos())
        
        tb.Label(bar_frame, image=self.ico_search, bootstyle="inverse-dark").pack(side=LEFT, padx=(5, 3))
        tb.Label(bar_frame, text="Buscar:", font=("Inter", 9, "bold"), bootstyle="inverse-dark").pack(side=LEFT, padx=(0, 5))
        tb.Entry(bar_frame, textvariable=self.search_var, width=22, font=("Inter", 10)).pack(side=LEFT, padx=5)

        self.cat_buttons_frame = tb.Frame(bar_frame, bootstyle="dark")
        self.cat_buttons_frame.pack(side=RIGHT)
        self.cat_buttons = {}
        self._renderizar_botones_categorias()

        self.grid_container = tb.Frame(left_pos, style="AppBackground.TFrame")
        self.grid_container.pack(expand=True, fill=BOTH)

        # Panel Derecho: Ticket Actual y Cobro
        right_pos = tb.Frame(self, bootstyle="dark", width=380, padding=15)
        right_pos.pack(side=RIGHT, fill=Y)
        right_pos.pack_propagate(False)

        ticket_header = tb.Frame(right_pos, bootstyle="dark")
        ticket_header.pack(fill=X, pady=(0, 10))
        
        header_title_box = tb.Frame(ticket_header, bootstyle="dark")
        header_title_box.pack(side=LEFT)
        tb.Label(header_title_box, image=self.ico_receipt, bootstyle="inverse-dark").pack(side=LEFT, padx=(0, 6))
        tb.Label(header_title_box, text="Ticket Actual", font=("Inter", 11, "bold"), bootstyle="inverse-dark").pack(side=LEFT)
        
        tb.Button(ticket_header, text=" Limpiar", image=self.ico_clear, compound=LEFT, bootstyle="danger-outline", command=self.limpiar_carrito).pack(side=RIGHT)

        self.cart_items_frame = tb.Frame(right_pos, bootstyle="dark")
        self.cart_items_frame.pack(expand=True, fill=BOTH, pady=10)

        totals_frame = tb.Frame(right_pos, bootstyle="dark")
        totals_frame.pack(fill=X, pady=10)

        tb.Separator(totals_frame, bootstyle="secondary").pack(fill=X, pady=(0, 8))

        # Fila Subtotal
        row_sub = tb.Frame(totals_frame, bootstyle="dark")
        row_sub.pack(fill=X, pady=2)
        tb.Label(row_sub, text="Subtotal:", font=("Inter", 10), bootstyle="inverse-dark").pack(side=LEFT)
        self.lbl_subtotal = tb.Label(row_sub, text="$0.00", font=("Inter", 10, "bold"), bootstyle="inverse-dark")
        self.lbl_subtotal.pack(side=RIGHT)

        # Fila Impuesto / Servicio
        row_tax = tb.Frame(totals_frame, bootstyle="dark")
        row_tax.pack(fill=X, pady=2)
        self.lbl_tax_title = tb.Label(
            row_tax,
            text=f"Impuesto / Servicio ({self.settings_service.tax_percent:g}%):",
            font=("Inter", 10),
            bootstyle="inverse-dark"
        )
        self.lbl_tax_title.pack(side=LEFT)
        self.lbl_tax = tb.Label(row_tax, text="$0.00", font=("Inter", 10, "bold"), bootstyle="inverse-dark")
        self.lbl_tax.pack(side=RIGHT)

        tb.Separator(totals_frame, bootstyle="secondary").pack(fill=X, pady=6)

        # Fila Total a Pagar
        row_total = tb.Frame(totals_frame, bootstyle="dark")
        row_total.pack(fill=X, pady=2)
        tb.Label(row_total, text="Total a Pagar:", font=("Inter", 13, "bold"), bootstyle="success").pack(side=LEFT)
        self.lbl_total = tb.Label(row_total, text="$0.00", font=("Inter", 15, "bold"), bootstyle="success")
        self.lbl_total.pack(side=RIGHT)

        # Fila Referencia alternativa
        self.lbl_total_ref = tb.Label(totals_frame, text="", font=("Inter", 9, "italic"), foreground="#adb5bd", bootstyle="inverse-dark")
        self.lbl_total_ref.pack(anchor="e", pady=(0, 2))

        tb.Label(right_pos, text="Método de Pago:", font=("Inter", 9, "bold"), foreground="#adb5bd", bootstyle="inverse-dark").pack(anchor=W, pady=(10, 5))

        pay_row1 = tb.Frame(right_pos, bootstyle="dark")
        pay_row1.pack(fill=X, pady=2)
        tb.Button(pay_row1, text=" Efectivo Bs", image=self.ico_cash, compound=LEFT, bootstyle="success", command=lambda: self.iniciar_pago("Efectivo Bs")).pack(side=LEFT, expand=True, fill=X, padx=2)
        tb.Button(pay_row1, text=" Efectivo Divisa", image=self.ico_cash, compound=LEFT, bootstyle="success", command=lambda: self.iniciar_pago("Efectivo Divisa")).pack(side=LEFT, expand=True, fill=X, padx=2)

        pay_row2 = tb.Frame(right_pos, bootstyle="dark")
        pay_row2.pack(fill=X, pady=2)
        tb.Button(pay_row2, text=" Tarjeta Débito", image=self.ico_card, compound=LEFT, bootstyle="info", command=lambda: self.iniciar_pago("Tarjeta Débito")).pack(side=LEFT, expand=True, fill=X, padx=2)
        tb.Button(pay_row2, text=" Tarjeta Crédito", image=self.ico_card, compound=LEFT, bootstyle="warning", command=lambda: self.iniciar_pago("Tarjeta Crédito")).pack(side=LEFT, expand=True, fill=X, padx=2)

        pay_row3 = tb.Frame(right_pos, bootstyle="dark")
        pay_row3.pack(fill=X, pady=2)
        tb.Button(pay_row3, text=" Pago Móvil", image=self.ico_mobile, compound=LEFT, bootstyle="primary", command=lambda: self.iniciar_pago("Pago Móvil")).pack(side=LEFT, expand=True, fill=X, padx=2)

    def _on_currency_changed(self):
        """Callback al cambiar la moneda activa o la tasa de cambio."""
        if hasattr(self, "grid_container"):
            self.renderizar_grid_productos()
            self.actualizar_carrito_ui()

    def seleccionar_categoria(self, cat: str):
        self.current_category = cat
        for c, btn in self.cat_buttons.items():
            btn.configure(bootstyle="primary" if c == cat else "outline-secondary")
        self.renderizar_grid_productos()

    def renderizar_grid_productos(self):
        for widget in self.grid_container.winfo_children():
            widget.destroy()

        productos = self.product_repo.get_all()
        query = self.search_var.get().lower().strip()

        filtrados = [
            p for p in productos
            if (self.current_category == "Todos" or p.category == self.current_category)
            and query in p.name.lower()
        ]

        if not filtrados:
            tb.Label(
                self.grid_container,
                text="No hay productos disponibles para los criterios seleccionados.\nAgrega productos desde el módulo de Inventario.",
                font=("Inter", 11),
                foreground="#adb5bd",
                justify="center"
            ).pack(pady=50)
            return

        row, col = 0, 0
        for p in filtrados:
            card = tb.Frame(self.grid_container, bootstyle="dark", padding=12, width=210, height=172)
            card.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
            card.pack_propagate(False)

            tb.Label(card, text=p.name, font=("Inter", 10, "bold"), wraplength=180, bootstyle="inverse-dark").pack(anchor=W)

            stock_color = COLORS["success"] if p.stock > 10 else (COLORS["warning"] if p.stock > 0 else COLORS["danger"])
            tb.Label(card, text=f"Stock: {p.stock}", font=("Inter", 8), foreground=stock_color, bootstyle="inverse-dark").pack(anchor=W, pady=1)

            price_row = tb.Frame(card, bootstyle="dark")
            price_row.pack(anchor=W, pady=(2, 0), fill=X)

            main_price_str = self.currency_service.format_amount(p.price)
            ref_price_str = self.currency_service.format_reference(p.price).replace("Ref: ", "")

            tb.Label(price_row, text=main_price_str, font=("Inter", 11, "bold"), foreground="#2ecc71", bootstyle="inverse-dark").pack(side=LEFT)
            tb.Label(price_row, text=f"({ref_price_str})", font=("Inter", 8), foreground="#adb5bd", bootstyle="inverse-dark").pack(side=LEFT, padx=(4, 0))

            btn_add = tb.Button(
                card,
                image=self.ico_add,
                compound=LEFT,
                bootstyle="primary",
                command=lambda prod=p: self.agregar_al_carrito(prod)
            )
            btn_add.pack(side=BOTTOM, fill=X, ipady=5)

            # Línea divisoria sólida y visible entre el precio y el botón
            sep_line = TkFrame(card, height=1, bg="#495057", bd=0, highlightthickness=0)
            sep_line.pack(side=BOTTOM, fill=X, pady=(6, 8))

            col += 1
            if col > 2:
                col = 0
                row += 1

    def agregar_al_carrito(self, producto):
        if producto.stock <= 0:
            messagebox.showwarning("Stock Agotado", f"El producto {producto.name} no cuenta con stock disponible.")
            return

        item_en_carrito = next((i for i in self.cart if i["id"] == producto.id), None)
        if item_en_carrito:
            if item_en_carrito["qty"] < producto.stock:
                item_en_carrito["qty"] += 1
            else:
                messagebox.showwarning("Límite de Stock", f"Has alcanzado el límite de stock para {producto.name}.")
                return
        else:
            self.cart.append({
                "id": producto.id,
                "name": producto.name,
                "price": producto.price,
                "qty": 1,
                "stock": producto.stock
            })

        self.item_enfocar_id = producto.id
        self.actualizar_carrito_ui()

    def actualizar_cantidad_item(self, item: dict, nueva_qty_str: str, entry_widget):
        try:
            nueva_qty = int(nueva_qty_str.strip())
            if nueva_qty <= 0:
                messagebox.showwarning("Cantidad Inválida", "La cantidad debe ser mayor a 0.")
                entry_widget.delete(0, END)
                entry_widget.insert(0, str(item["qty"]))
                return

            stock_disponible = item.get("stock", 999999)
            if nueva_qty > stock_disponible:
                messagebox.showwarning(
                    "Límite de Stock",
                    f"Solo hay {stock_disponible} unidades disponibles de {item['name']}."
                )
                nueva_qty = stock_disponible

            item["qty"] = nueva_qty
            self.actualizar_carrito_ui()
        except ValueError:
            messagebox.showwarning("Valor Inválido", "Por favor ingrese un número entero válido.")
            entry_widget.delete(0, END)
            entry_widget.insert(0, str(item["qty"]))

    def ajustar_cantidad_delta(self, item: dict, delta: int):
        nueva = item["qty"] + delta
        if nueva <= 0:
            self.remover_del_carrito(item["id"])
            return

        stock = item.get("stock", 999999)
        if nueva > stock:
            messagebox.showwarning("Límite de Stock", f"Stock máximo alcanzado ({stock} unid.)")
            return

        item["qty"] = nueva
        self.actualizar_carrito_ui()

    def actualizar_carrito_ui(self):
        for widget in self.cart_items_frame.winfo_children():
            widget.destroy()

        if not self.cart:
            empty_box = tb.Frame(self.cart_items_frame, bootstyle="dark")
            empty_box.pack(expand=True, fill=BOTH, pady=40)

            tb.Label(
                empty_box,
                image=self.ico_empty_cart,
                bootstyle="inverse-dark"
            ).pack(pady=(0, 12))

            tb.Label(
                empty_box,
                text="El ticket está vacío.\nSeleccione productos para iniciar la venta.",
                font=("Inter", 9),
                foreground="#adb5bd",
                justify="center",
                bootstyle="inverse-dark"
            ).pack()

            if hasattr(self, "lbl_tax_title"):
                self.lbl_tax_title.configure(text=f"Impuesto / Servicio ({self.settings_service.tax_percent:g}%):")
            self.lbl_subtotal.configure(text=self.currency_service.format_amount(0.0))
            self.lbl_tax.configure(text=self.currency_service.format_amount(0.0))
            self.lbl_total.configure(text=self.currency_service.format_amount(0.0))
            if hasattr(self, "lbl_total_ref"):
                self.lbl_total_ref.configure(text="")
            return

        subtotal = 0.0
        widget_a_enfocar = None

        for item in self.cart:
            item_total = item["price"] * item["qty"]
            subtotal += item_total

            row = tb.Frame(self.cart_items_frame, bootstyle="dark")
            row.pack(fill=X, pady=4)

            # Nombre del producto
            tb.Label(
                row,
                text=item["name"],
                font=("Inter", 9),
                wraplength=120,
                bootstyle="inverse-dark"
            ).pack(side=LEFT, padx=(0, 4))

            # Botón eliminar
            tb.Button(
                row,
                image=self.ico_remove,
                bootstyle="danger-outline",
                command=lambda pid=item['id']: self.remover_del_carrito(pid)
            ).pack(side=RIGHT)

            # Monto total del ítem
            tb.Label(
                row,
                text=self.currency_service.format_amount(item_total),
                font=("Inter", 9, "bold"),
                bootstyle="inverse-dark"
            ).pack(side=RIGHT, padx=(4, 6))

            # Controles de Cantidad [-] [ Entry ] [+]
            qty_box = tb.Frame(row, bootstyle="dark")
            qty_box.pack(side=RIGHT, padx=4)

            tb.Button(
                qty_box,
                text="-",
                width=2,
                bootstyle="secondary-outline",
                command=lambda it=item: self.ajustar_cantidad_delta(it, -1)
            ).pack(side=LEFT, padx=1)

            e_qty = tb.Entry(qty_box, width=3, justify="center", font=("Inter", 9, "bold"))
            e_qty.insert(0, str(item["qty"]))
            e_qty.pack(side=LEFT, padx=1)

            e_qty.bind("<Return>", lambda event, it=item, ent=e_qty: self.actualizar_cantidad_item(it, ent.get(), ent))
            e_qty.bind("<FocusOut>", lambda event, it=item, ent=e_qty: self.actualizar_cantidad_item(it, ent.get(), ent))

            tb.Button(
                qty_box,
                text="+",
                width=2,
                bootstyle="secondary-outline",
                command=lambda it=item: self.ajustar_cantidad_delta(it, 1)
            ).pack(side=LEFT, padx=1)

            if hasattr(self, "item_enfocar_id") and self.item_enfocar_id == item["id"]:
                widget_a_enfocar = e_qty

        if widget_a_enfocar:
            widget_a_enfocar.focus_set()
            widget_a_enfocar.select_range(0, END)
            self.item_enfocar_id = None

        tax = subtotal * self.settings_service.tax_rate
        total = subtotal + tax

        if hasattr(self, "lbl_tax_title"):
            self.lbl_tax_title.configure(text=f"Impuesto / Servicio ({self.settings_service.tax_percent:g}%):")

        self.lbl_subtotal.configure(text=self.currency_service.format_amount(subtotal))
        self.lbl_tax.configure(text=self.currency_service.format_amount(tax))
        self.lbl_total.configure(text=self.currency_service.format_amount(total))
        if hasattr(self, "lbl_total_ref"):
            if total > 0:
                self.lbl_total_ref.configure(text=self.currency_service.format_reference(total))
            else:
                self.lbl_total_ref.configure(text="")

    def remover_del_carrito(self, product_id: int):
        self.cart = [i for i in self.cart if i["id"] != product_id]
        self.actualizar_carrito_ui()

    def limpiar_carrito(self):
        self.cart = []
        self.actualizar_carrito_ui()

    def iniciar_pago(self, metodo: str):
        if not self.cart:
            messagebox.showwarning("Ticket Vacío", "Debe agregar productos al ticket antes de procesar el pago.")
            return

        # Solo Pago Móvil solicita número de referencia (las tarjetas pagan directo sin modal)
        if metodo == "Pago Móvil":
            self._abrir_modal_referencia(metodo)
        else:
            self.ejecutar_venta(metodo, referencia="")

    def _abrir_modal_referencia(self, metodo: str):
        w, h = 390, 270
        pos = calcular_centro_pantalla(self, w, h)
        modal = tb.Toplevel(title=f"Referencia de Pago - {metodo}", size=(w, h), position=pos)
        modal.geometry(f"{w}x{h}+{pos[0]}+{pos[1]}")
        modal.resizable(False, False)
        hacer_modal(modal, self)

        tb.Label(
            modal,
            text=f"Cobro con {metodo}",
            font=("Inter", 11, "bold"),
            bootstyle="inverse-dark"
        ).pack(anchor=W, padx=25, pady=(15, 3))

        subtotal = sum(i["price"] * i["qty"] for i in self.cart)
        total = subtotal + subtotal * self.settings_service.tax_rate
        monto_primario = self.currency_service.format_amount(total)
        monto_secundario = self.currency_service.format_reference(total)

        tb.Label(
            modal,
            text=f"Monto a Cobrar: {monto_primario} ({monto_secundario})",
            font=("Inter", 9, "bold"),
            foreground="#2ecc71",
            bootstyle="inverse-dark"
        ).pack(anchor=W, padx=25, pady=(0, 6))

        tb.Label(
            modal,
            text="Ingrese el número de referencia / comprobante:",
            font=("Inter", 9),
            foreground="#adb5bd",
            bootstyle="inverse-dark"
        ).pack(anchor=W, padx=25, pady=(0, 8))

        ref_var = StringVar()
        e_ref = tb.Entry(modal, textvariable=ref_var, width=32, font=("Inter", 10))
        e_ref.pack(padx=25, pady=5)
        e_ref.focus_set()

        btn_box = tb.Frame(modal)
        btn_box.pack(fill=X, padx=25, pady=(20, 10))

        def confirmar():
            referencia = ref_var.get().strip()
            if not referencia:
                messagebox.showwarning(
                    "Referencia Obligatoria",
                    f"Debe ingresar el número de referencia para cobros con {metodo}."
                )
                e_ref.focus_set()
                return

            modal.destroy()
            self.ejecutar_venta(metodo, referencia=referencia)

        e_ref.bind("<Return>", lambda event: confirmar())

        tb.Button(btn_box, text="Cancelar", bootstyle="secondary", command=modal.destroy).pack(side=RIGHT, padx=(5, 0))
        tb.Button(btn_box, text="Confirmar y Cobrar", bootstyle="success", command=confirmar).pack(side=RIGHT)

    def ejecutar_venta(self, metodo: str, referencia: str = ""):
        ticket_code = self.sales_repo.get_next_ticket_code()
        sale_items = [
            SaleItem(
                product_id=item["id"],
                name=item["name"],
                price=item["price"],
                quantity=item["qty"]
            )
            for item in self.cart
        ]

        sale = Sale.create(
            ticket_code=ticket_code,
            payment_method=metodo,
            items=sale_items,
            tax_rate=self.settings_service.tax_rate,
            reference=referencia
        )

        # 1. Registrar venta en base de datos SQLite con la referencia
        self.sales_repo.record_sale(sale)

        # 2. Descontar stock de productos
        for item in sale_items:
            self.product_repo.update_stock(item.product_id, item.quantity)

        msg_ref = f"\nReferencia: {referencia}" if referencia else ""
        messagebox.showinfo(
            "¡Venta Exitosa!",
            f"Ticket {ticket_code}\nPago procesado por ${sale.total:.2f} vía {metodo}.{msg_ref}"
        )

        self.limpiar_carrito()
        self.renderizar_grid_productos()

        if self.on_sale_completed:
            self.on_sale_completed()

    def _renderizar_botones_categorias(self):
        """Reconstruye dinámicamente los botones de filtro de categorías."""
        if not hasattr(self, "cat_buttons_frame"):
            return
        for w in self.cat_buttons_frame.winfo_children():
            w.destroy()
        self.cat_buttons = {}
        categorias = self.settings_service.get_categories(include_todos=True)
        if self.current_category not in categorias:
            self.current_category = "Todos"

        for cat in categorias:
            btn = tb.Button(
                self.cat_buttons_frame,
                text=cat,
                bootstyle="primary" if cat == self.current_category else "outline-secondary",
                command=lambda c=cat: self.seleccionar_categoria(c)
            )
            btn.pack(side=LEFT, padx=2)
            self.cat_buttons[cat] = btn

    def _on_settings_changed(self):
        """Callback ejecutado cuando cambian categorías o porcentaje de impuesto."""
        self._renderizar_botones_categorias()
        self.actualizar_carrito_ui()
        self.renderizar_grid_productos()
