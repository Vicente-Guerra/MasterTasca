"""
Vista de Control de Inventario y gestión de productos.
"""
from tkinter import messagebox, StringVar, Menu
from typing import Callable, Optional
import ttkbootstrap as tb
from ttkbootstrap.constants import LEFT, RIGHT, BOTH, X, END, W

from config import get_input_categories
from database.repository import ProductRepository
from ui.utils import calcular_centro_pantalla, hacer_modal
from services.currency_service import CurrencyService

class InventoryView(tb.Frame):
    def __init__(self, parent, on_inventory_changed: Optional[Callable] = None, **kwargs):
        super().__init__(parent, style="AppBackground.TFrame", **kwargs)
        self.on_inventory_changed = on_inventory_changed
        self.product_repo = ProductRepository()
        self.currency_service = CurrencyService.get_instance()
        self.currency_service.subscribe(self._on_currency_changed)
        self.price_labels_usd = {}
        self.price_labels_ves = {}

        # Iconos de Google Material
        from ui.icons import get_icon_image
        self.ico_search = get_icon_image("search", size=16, color="#adb5bd")
        self.ico_delete = get_icon_image("delete", size=16, color="#ffffff")
        self.ico_add = get_icon_image("add", size=16, color="#ffffff")
        self.ico_replenish = get_icon_image("edit", size=16, color="#ffffff")

        self._crear_layout()

    def _crear_layout(self):
        # 1. Barra de Herramientas Superior
        inv_top = tb.Frame(self, bootstyle="dark", padding=15)
        inv_top.pack(fill=X, pady=(0, 15))

        self.inv_search_var = StringVar()
        # trace_add moderno para compatibilidad total con Tcl 9 / Python 3.14
        self.inv_search_var.trace_add("write", lambda *args: self.actualizar_tabla_inventario())

        tb.Label(inv_top, image=self.ico_search, bootstyle="inverse-dark").pack(side=LEFT, padx=(0, 4))
        tb.Label(
            inv_top,
            text="Buscar en inventario:",
            font=("Inter", 9, "bold"),
            bootstyle="inverse-dark"
        ).pack(side=LEFT, padx=(0, 8))

        tb.Entry(inv_top, textvariable=self.inv_search_var, width=30, font=("Inter", 10)).pack(side=LEFT)

        # Botones de Acción
        actions_box = tb.Frame(inv_top, bootstyle="dark")
        actions_box.pack(side=RIGHT)

        tb.Button(
            actions_box,
            text=" Eliminar Producto",
            image=self.ico_delete,
            compound=LEFT,
            bootstyle="danger",
            command=self.eliminar_producto_seleccionado
        ).pack(side=RIGHT, padx=(6, 0))

        tb.Button(
            actions_box,
            text=" Reponer Stock",
            image=self.ico_replenish,
            compound=LEFT,
            bootstyle="info",
            command=self.abrir_modal_reponer_stock
        ).pack(side=RIGHT, padx=(6, 0))

        tb.Button(
            actions_box,
            text=" Nuevo Producto",
            image=self.ico_add,
            compound=LEFT,
            bootstyle="success",
            command=self.abrir_modal_nuevo_producto
        ).pack(side=RIGHT)

        # 2. Contenedor de Tabla con Scrollbar
        table_container = tb.Frame(self, style="AppBackground.TFrame")
        table_container.pack(expand=True, fill=BOTH)

        columns = ("codigo", "nombre", "categoria", "stock", "precio_usd", "precio_ves", "estado")
        self.tree_inv = tb.Treeview(table_container, columns=columns, show="headings", bootstyle="dark")

        self.scroll_y = tb.Scrollbar(table_container, orient="vertical", bootstyle="round", command=self._on_scroll_y)
        self.tree_inv.configure(yscrollcommand=self._on_tree_yscroll)

        self.tree_inv.heading("codigo", text="Código", anchor="center")
        self.tree_inv.heading("nombre", text="Producto", anchor="center")
        self.tree_inv.heading("categoria", text="Categoría", anchor="center")
        self.tree_inv.heading("stock", text="Stock Restante", anchor="center")
        self.tree_inv.heading("precio_usd", text="Precio Unit. ($ USD)", anchor="center")
        self.tree_inv.heading("precio_ves", text="Precio Unit. (Bs. VES)", anchor="center")
        self.tree_inv.heading("estado", text="Estado", anchor="center")

        # Anchos proporcionales con stretch=True para distribución armónica
        self.tree_inv.column("codigo", width=100, minwidth=80, stretch=True, anchor="center")
        self.tree_inv.column("nombre", width=225, minwidth=150, stretch=True, anchor="center")
        self.tree_inv.column("categoria", width=125, minwidth=90, stretch=True, anchor="center")
        self.tree_inv.column("stock", width=110, minwidth=80, stretch=True, anchor="center")
        self.tree_inv.column("precio_usd", width=125, minwidth=90, stretch=True, anchor="center")
        self.tree_inv.column("precio_ves", width=135, minwidth=95, stretch=True, anchor="center")
        self.tree_inv.column("estado", width=110, minwidth=80, stretch=True, anchor="center")

        # Estilo de filas alternadas
        self.tree_inv.tag_configure("fila_par", background="#22262a")
        self.tree_inv.tag_configure("fila_impar", background="#2a2e33")

        self.tree_inv.pack(side=LEFT, expand=True, fill=BOTH)
        self.scroll_y.pack(side=RIGHT, fill="y")

        # Eventos para reposicionar las etiquetas de los precios
        self.tree_inv.bind("<Configure>", lambda event: self._reposition_price_labels())
        self.tree_inv.bind("<<TreeviewSelect>>", lambda event: self._reposition_price_labels())
        self.tree_inv.bind("<MouseWheel>", lambda event: self.after_idle(self._reposition_price_labels))
        self.tree_inv.bind("<Button-4>", lambda event: self.after_idle(self._reposition_price_labels))
        self.tree_inv.bind("<Button-5>", lambda event: self.after_idle(self._reposition_price_labels))

        # Atajos y menú contextual
        self.tree_inv.bind("<Delete>", lambda event: self.eliminar_producto_seleccionado())
        self.tree_inv.bind("<Double-1>", self._on_tree_double_click)
        self._crear_menu_contextual()

        self.actualizar_tabla_inventario()

    def _on_scroll_y(self, *args):
        self.tree_inv.yview(*args)
        self._reposition_price_labels()

    def _on_tree_double_click(self, event):
        item = self.tree_inv.identify_row(event.y)
        if item:
            self.tree_inv.selection_set(item)
            self.after(20, self.abrir_modal_reponer_stock)

    def _on_tree_yscroll(self, *args):
        self.scroll_y.set(*args)
        self._reposition_price_labels()

    def _ocultar_menu_contextual(self, event=None):
        """Oculta el menú contextual si está desplegado."""
        if not hasattr(self, "context_menu"):
            return
        if event is not None:
            try:
                if str(event.widget) == str(self.context_menu):
                    return
            except Exception:
                pass
        try:
            self.context_menu.unpost()
        except Exception:
            pass

    def _mostrar_menu_contextual(self, event, item_id: str = None):
        """Despliega el menú contextual centrado en el elemento seleccionado."""
        if not hasattr(self, "context_menu"):
            return
        if item_id:
            self.tree_inv.selection_set(item_id)
            self.tree_inv.focus(item_id)
        else:
            item = self.tree_inv.identify_row(event.y)
            if item:
                self.tree_inv.selection_set(item)
                self.tree_inv.focus(item)
            else:
                return

        self._reposition_price_labels()
        try:
            self.context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            try:
                self.context_menu.grab_release()
            except Exception:
                pass

    def _on_price_label_click(self, item_id: str):
        self._ocultar_menu_contextual()
        self.tree_inv.selection_set(item_id)
        self.tree_inv.focus(item_id)
        self._reposition_price_labels()

    def _on_price_label_right_click(self, event, item_id: str):
        self._mostrar_menu_contextual(event, item_id)

    def _reposition_price_labels(self):
        if not hasattr(self, "tree_inv") or not self.tree_inv.winfo_ismapped():
            return
        selected = set(self.tree_inv.selection())
        for iid in self.tree_inv.get_children():
            tags = self.tree_inv.item(iid, "tags")
            is_par = "fila_par" in tags
            default_bg = "#22262a" if is_par else "#2a2e33"
            is_sel = iid in selected

            # Reposicionar overlay USD
            lbl_usd = self.price_labels_usd.get(iid)
            if lbl_usd:
                bbox_usd = self.tree_inv.bbox(iid, "precio_usd")
                if bbox_usd:
                    x, y, w, h = bbox_usd
                    bg = "#0d6efd" if is_sel else default_bg
                    fg = "#ffffff" if is_sel else "#2ecc71"
                    lbl_usd.configure(background=bg, foreground=fg)
                    lbl_usd.place(x=x, y=y, width=w, height=h)
                else:
                    lbl_usd.place_forget()

            # Reposicionar overlay VES
            lbl_ves = self.price_labels_ves.get(iid)
            if lbl_ves:
                bbox_ves = self.tree_inv.bbox(iid, "precio_ves")
                if bbox_ves:
                    x, y, w, h = bbox_ves
                    bg = "#0d6efd" if is_sel else default_bg
                    fg = "#ffffff" if is_sel else "#0dcaf0"
                    lbl_ves.configure(background=bg, foreground=fg)
                    lbl_ves.place(x=x, y=y, width=w, height=h)
                else:
                    lbl_ves.place_forget()

    def _on_currency_changed(self):
        """Callback al cambiar de moneda o actualizar la tasa BCV."""
        self.actualizar_tabla_inventario()

    def _crear_menu_contextual(self):
        self.context_menu = Menu(self, tearoff=0)
        self.context_menu.add_command(label="📦 Reponer Stock", command=self.abrir_modal_reponer_stock)
        self.context_menu.add_command(label="🗑️ Eliminar Producto", command=self.eliminar_producto_seleccionado)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="➕ Nuevo Producto", command=self.abrir_modal_nuevo_producto)

        # Clic derecho despliega el menú contextual
        self.tree_inv.bind("<Button-3>", lambda e: self._mostrar_menu_contextual(e))
        # Clic izquierdo en la tabla oculta el menú
        self.tree_inv.bind("<Button-1>", lambda e: self._ocultar_menu_contextual(e), add="+")

        # Escuchar clic izquierdo global en cualquier parte de la pantalla para ocultar el menú
        def _bind_global():
            top = self.winfo_toplevel()
            if top:
                top.bind_all("<Button-1>", lambda e: self._ocultar_menu_contextual(e), add="+")
                top.bind_all("<Escape>", lambda e: self._ocultar_menu_contextual(e), add="+")

        self.after(50, _bind_global)

    def actualizar_tabla_inventario(self):
        for lbl in self.price_labels_usd.values():
            lbl.destroy()
        self.price_labels_usd.clear()

        for lbl in self.price_labels_ves.values():
            lbl.destroy()
        self.price_labels_ves.clear()

        for row in self.tree_inv.get_children():
            self.tree_inv.delete(row)

        productos = self.product_repo.get_all()
        query = self.inv_search_var.get().lower().strip()
        bcv_rate = self.currency_service.bcv_rate

        filtrados = [
            p for p in productos
            if not query or (query in p.name.lower() or query in p.category.lower())
        ]

        for idx, p in enumerate(filtrados):
            tag = "fila_par" if idx % 2 == 0 else "fila_impar"
            precio_usd_str = f"${p.price:,.2f}"
            precio_ves_str = f"Bs. {p.price * bcv_rate:,.2f}"
            item_id = str(p.id)
            self.tree_inv.insert(
                "",
                END,
                iid=item_id,
                values=(
                    p.formatted_code,
                    p.name,
                    p.category,
                    f"{p.stock} unid.",
                    precio_usd_str,
                    precio_ves_str,
                    p.status_label
                ),
                tags=(tag,)
            )

            # Etiqueta overlay verde para destacar precio USD
            lbl_usd = tb.Label(
                self.tree_inv,
                text=precio_usd_str,
                foreground="#2ecc71",
                font=("Inter", 9, "bold"),
                anchor="center",
                cursor="hand2"
            )
            lbl_usd.bind("<Button-1>", lambda e, it=item_id: self._on_price_label_click(it))
            lbl_usd.bind("<Double-1>", lambda e, it=item_id: (self._on_price_label_click(it), self.after(20, self.abrir_modal_reponer_stock)))
            lbl_usd.bind("<Button-3>", lambda e, it=item_id: self._on_price_label_right_click(e, it))
            self.price_labels_usd[item_id] = lbl_usd

            # Etiqueta overlay cyan para destacar precio Bs.
            lbl_ves = tb.Label(
                self.tree_inv,
                text=precio_ves_str,
                foreground="#0dcaf0",
                font=("Inter", 9, "bold"),
                anchor="center",
                cursor="hand2"
            )
            lbl_ves.bind("<Button-1>", lambda e, it=item_id: self._on_price_label_click(it))
            lbl_ves.bind("<Double-1>", lambda e, it=item_id: (self._on_price_label_click(it), self.after(20, self.abrir_modal_reponer_stock)))
            lbl_ves.bind("<Button-3>", lambda e, it=item_id: self._on_price_label_right_click(e, it))
            self.price_labels_ves[item_id] = lbl_ves

        self.after_idle(self._reposition_price_labels)
        self.after(60, self._reposition_price_labels)

    def eliminar_producto_seleccionado(self):
        seleccion = self.tree_inv.selection()
        if not seleccion:
            messagebox.showwarning(
                "Selección Requerida",
                "Por favor, seleccione un producto de la tabla que desee eliminar."
            )
            return

        prod_id_str = seleccion[0]
        prod_data = self.tree_inv.item(prod_id_str, "values")
        codigo = prod_data[0]
        nombre = prod_data[1]

        confirmacion = messagebox.askyesno(
            "Confirmar Eliminación",
            f"¿Está seguro de que desea eliminar permanentemente este producto?\n\n"
            f"• Código: {codigo}\n"
            f"• Producto: {nombre}\n\n"
            "Esta acción no se puede deshacer.",
            icon="warning"
        )

        if not confirmacion:
            return

        try:
            prod_id = int(prod_id_str)
            eliminado = self.product_repo.delete(prod_id)

            if eliminado:
                self.actualizar_tabla_inventario()
                if self.on_inventory_changed:
                    self.on_inventory_changed()
                messagebox.showinfo(
                    "Producto Eliminado",
                    f"El producto '{nombre}' ({codigo}) fue eliminado con éxito del sistema."
                )
            else:
                messagebox.showerror("Error", "No se encontró el producto en la base de datos.")
        except Exception as e:
            messagebox.showerror("Error al Eliminar", f"Ocurrió un error inesperado: {e}")

    def abrir_modal_nuevo_producto(self):
        w, h = 430, 480
        pos = calcular_centro_pantalla(self, w, h)
        modal = tb.Toplevel(title="Agregar Nuevo Producto", size=(w, h), position=pos)
        modal.geometry(f"{w}x{h}+{pos[0]}+{pos[1]}")
        modal.resizable(False, False)
        hacer_modal(modal, self)

        tb.Label(modal, text="Nombre del Producto:", font=("Inter", 9, "bold")).pack(anchor=W, padx=25, pady=(10, 4))
        e_name = tb.Entry(modal, width=38)
        e_name.pack(padx=25)
        e_name.focus_set()

        tb.Label(modal, text="Categoría:", font=("Inter", 9, "bold")).pack(anchor=W, padx=25, pady=(8, 4))
        categorias_config = get_input_categories()
        e_cat = tb.Combobox(modal, values=categorias_config, width=36, state="readonly")
        e_cat.set(categorias_config[0] if categorias_config else "")
        e_cat.pack(padx=25)

        # Selector de Moneda de Registro (Dólares o Bolívares)
        tb.Label(modal, text="Moneda del Precio:", font=("Inter", 9, "bold")).pack(anchor=W, padx=25, pady=(8, 3))
        moneda_modal_var = StringVar(value="VES" if self.currency_service.is_ves else "USD")

        curr_frame = tb.Frame(modal)
        curr_frame.pack(fill=X, padx=25, pady=(0, 2))

        lbl_price_title = tb.Label(modal, text="Precio Unitario ($ USD):", font=("Inter", 9, "bold"))
        lbl_preview = tb.Label(modal, text="", font=("Inter", 8, "italic"), foreground="#2ecc71")

        price_var = StringVar()

        def actualizar_modo_moneda():
            moneda_sel = moneda_modal_var.get()
            simbolo = "$" if moneda_sel == "USD" else "Bs."
            lbl_price_title.configure(text=f"Precio Unitario ({simbolo} {moneda_sel}):")
            actualizar_preview_conversion()

        def actualizar_preview_conversion(*args):
            moneda_sel = moneda_modal_var.get()
            val_str = price_var.get().replace(",", ".").strip()
            try:
                val = float(val_str)
                if val <= 0:
                    lbl_preview.configure(text=f"Tasa BCV: {self.currency_service.bcv_rate:.2f} Bs/$")
                    return
                if moneda_sel == "USD":
                    bs_equiv = val * self.currency_service.bcv_rate
                    lbl_preview.configure(text=f"≈ Bs. {bs_equiv:,.2f}  (Tasa: {self.currency_service.bcv_rate:.2f} Bs/$)")
                else:
                    usd_equiv = val / self.currency_service.bcv_rate
                    lbl_preview.configure(text=f"≈ ${usd_equiv:,.2f} USD  (Tasa: {self.currency_service.bcv_rate:.2f} Bs/$)")
            except ValueError:
                lbl_preview.configure(text=f"Tasa BCV: {self.currency_service.bcv_rate:.2f} Bs/$")

        price_var.trace_add("write", actualizar_preview_conversion)

        tb.Radiobutton(
            curr_frame,
            text="$ Dólares (USD)",
            value="USD",
            variable=moneda_modal_var,
            bootstyle="primary",
            command=actualizar_modo_moneda
        ).pack(side=LEFT, padx=(0, 15))

        tb.Radiobutton(
            curr_frame,
            text="Bs. Bolívares (VES)",
            value="VES",
            variable=moneda_modal_var,
            bootstyle="primary",
            command=actualizar_modo_moneda
        ).pack(side=LEFT)

        lbl_price_title.pack(anchor=W, padx=25, pady=(6, 3))
        e_price = tb.Entry(modal, textvariable=price_var, width=38)
        e_price.pack(padx=25)
        lbl_preview.pack(anchor=W, padx=25, pady=(2, 0))
        actualizar_modo_moneda()

        tb.Label(modal, text="Stock Inicial:", font=("Inter", 9, "bold")).pack(anchor=W, padx=25, pady=(8, 4))
        e_stock = tb.Entry(modal, width=38)
        e_stock.pack(padx=25)

        def guardar():
            try:
                name = e_name.get().strip()
                cat = e_cat.get()
                price_str = price_var.get().replace(",", ".").strip()
                stock_str = e_stock.get().strip()

                if not name:
                    raise ValueError("El nombre del producto no puede estar vacío.")

                price_num = float(price_str)
                stock = int(stock_str)

                if price_num < 0 or stock < 0:
                    raise ValueError("El precio y el stock no pueden ser negativos.")

                # Convertir a precio base USD si el usuario lo ingresó en Bolívares
                moneda_sel = moneda_modal_var.get()
                if moneda_sel == "VES":
                    price_usd = price_num / self.currency_service.bcv_rate
                else:
                    price_usd = price_num

                self.product_repo.create(name=name, category=cat, price=round(price_usd, 4), stock=stock)

                self.actualizar_tabla_inventario()
                if self.on_inventory_changed:
                    self.on_inventory_changed()

                modal.destroy()
                ves_display = price_usd * self.currency_service.bcv_rate
                messagebox.showinfo(
                    "Éxito",
                    f"Producto '{name}' guardado correctamente.\n\n"
                    f"• Precio USD: ${price_usd:.2f}\n"
                    f"• Precio VES: Bs. {ves_display:,.2f}\n"
                    f"• Stock: {stock} unidades"
                )
            except ValueError as e:
                messagebox.showerror("Dato Inválido", f"Por favor revise los campos:\n{e}")
            except Exception as e:
                messagebox.showerror("Error", f"Error al guardar el producto: {e}")

        tb.Button(modal, text="Guardar Producto", bootstyle="primary", command=guardar).pack(pady=(16, 12))

    def abrir_modal_reponer_stock(self):
        seleccion = self.tree_inv.selection()
        if not seleccion:
            messagebox.showwarning(
                "Selección Requerida",
                "Por favor, seleccione un producto de la tabla para reponer o modificar su stock."
            )
            return

        try:
            prod_id = int(seleccion[0])
        except (ValueError, IndexError):
            return

        producto = self.product_repo.get_by_id(prod_id)
        if not producto:
            messagebox.showerror("Error", "No se encontró el producto en la base de datos.")
            return

        w, h = 480, 520
        pos = calcular_centro_pantalla(self, w, h)
        modal = tb.Toplevel(title=f"Reponer Stock - {producto.formatted_code}", size=(w, h), position=pos)
        modal.geometry(f"{w}x{h}+{pos[0]}+{pos[1]}")
        modal.resizable(False, False)
        hacer_modal(modal, self)

        # 1. Tarjeta de información del Producto
        card = tb.Frame(modal, bootstyle="dark", padding=15)
        card.pack(fill=X, padx=20, pady=(15, 10))

        tb.Label(
            card,
            text=producto.name,
            font=("Inter", 12, "bold"),
            bootstyle="inverse-dark"
        ).pack(anchor=W)

        tb.Label(
            card,
            text=f"Código: {producto.formatted_code}   |   Categoría: {producto.category}",
            font=("Inter", 9),
            foreground="#adb5bd",
            bootstyle="inverse-dark"
        ).pack(anchor=W, pady=(2, 8))

        # Indicadores de Stock actual y Precio
        info_row = tb.Frame(card, bootstyle="dark")
        info_row.pack(fill=X)

        stock_badge = tb.Label(
            info_row,
            text=f"Stock Actual: {producto.stock} unid.",
            font=("Inter", 10, "bold"),
            bootstyle="inverse-info",
            padding=(8, 4)
        )
        stock_badge.pack(side=LEFT)

        bcv_rate = self.currency_service.bcv_rate
        precio_actual_str = f"${producto.price:,.2f}  |  Bs. {producto.price * bcv_rate:,.2f}"
        tb.Label(
            info_row,
            text=f"Precio: {precio_actual_str}",
            font=("Inter", 10, "bold"),
            foreground="#2ecc71",
            bootstyle="inverse-dark"
        ).pack(side=RIGHT, padx=(10, 0))

        # 2. Selector de Modo de Ajuste
        tb.Label(
            modal,
            text="Tipo de ajuste de stock:",
            font=("Inter", 9, "bold")
        ).pack(anchor=W, padx=20, pady=(6, 4))

        mode_var = StringVar(value="sumar")
        mode_frame = tb.Frame(modal)
        mode_frame.pack(fill=X, padx=20, pady=(0, 8))

        tb.Radiobutton(
            mode_frame,
            text="➕ Reponer unidades (Sumar al stock existente)",
            value="sumar",
            variable=mode_var,
            bootstyle="primary",
            command=lambda: actualizar_interfaz()
        ).pack(anchor=W, pady=(0, 4))

        tb.Radiobutton(
            mode_frame,
            text="✏️ Ajustar stock total directamente",
            value="fijar",
            variable=mode_var,
            bootstyle="primary",
            command=lambda: actualizar_interfaz()
        ).pack(anchor=W)

        # 3. Entrada de Cantidad
        lbl_qty = tb.Label(modal, text="Unidades a agregar (+):", font=("Inter", 9, "bold"))
        lbl_qty.pack(anchor=W, padx=20, pady=(6, 3))

        qty_var = StringVar(value="12")
        qty_entry_frame = tb.Frame(modal)
        qty_entry_frame.pack(fill=X, padx=20, pady=(0, 4))

        e_qty = tb.Entry(
            qty_entry_frame,
            textvariable=qty_var,
            font=("Inter", 12, "bold"),
            width=12,
            justify="center"
        )
        e_qty.pack(side=LEFT)
        e_qty.focus_set()
        e_qty.select_range(0, END)

        # Botones de suma rápida (+1, +6, +12, +24, +48)
        quick_frame = tb.Frame(modal)
        quick_frame.pack(fill=X, padx=20, pady=(4, 8))

        def agregar_rapido(delta: int):
            if mode_var.get() == "sumar":
                try:
                    actual = int(qty_var.get() or "0")
                except ValueError:
                    actual = 0
                qty_var.set(str(max(1, actual + delta)))
            else:
                try:
                    actual = int(qty_var.get() or str(producto.stock))
                except ValueError:
                    actual = producto.stock
                qty_var.set(str(max(0, actual + delta)))

        for val in [1, 6, 12, 24, 48]:
            tb.Button(
                quick_frame,
                text=f"+{val}",
                bootstyle="outline-secondary",
                width=4,
                command=lambda v=val: agregar_rapido(v)
            ).pack(side=LEFT, padx=(0, 6))

        # 4. Cuadro de Previsualización Dinámica
        preview_box = tb.Frame(modal, bootstyle="secondary", padding=10)
        preview_box.pack(fill=X, padx=20, pady=(6, 12))

        lbl_preview = tb.Label(
            preview_box,
            text="",
            font=("Inter", 10, "bold"),
            bootstyle="inverse-secondary",
            anchor="center"
        )
        lbl_preview.pack(fill=X)

        def actualizar_interfaz(*args):
            modo = mode_var.get()
            val_str = qty_var.get().strip()

            if modo == "sumar":
                lbl_qty.configure(text="Unidades a agregar (+):")
                try:
                    unid = int(val_str)
                    if unid < 0:
                        lbl_preview.configure(text="⚠️ La cantidad no puede ser negativa")
                    else:
                        nuevo_tot = producto.stock + unid
                        lbl_preview.configure(
                            text=f"Stock Actual: {producto.stock}  ➜  Nuevo Stock: {nuevo_tot}  (+{unid} unid.)"
                        )
                except ValueError:
                    lbl_preview.configure(text="Ingrese un número entero válido")
            else:
                lbl_qty.configure(text="Nuevo stock total de unidades:")
                try:
                    nuevo_tot = int(val_str)
                    if nuevo_tot < 0:
                        lbl_preview.configure(text="⚠️ El stock no puede ser negativo")
                    else:
                        diff = nuevo_tot - producto.stock
                        sign = f"+{diff}" if diff > 0 else f"{diff}"
                        lbl_preview.configure(
                            text=f"Stock Actual: {producto.stock}  ➜  Nuevo Stock: {nuevo_tot}  ({sign} unid.)"
                        )
                except ValueError:
                    lbl_preview.configure(text="Ingrese un número entero válido")

        qty_var.trace_add("write", actualizar_interfaz)
        actualizar_interfaz()

        # 5. Botones de Acción (Guardar / Cancelar)
        btn_box = tb.Frame(modal)
        btn_box.pack(fill=X, padx=20, pady=(8, 15))

        def guardar():
            val_str = qty_var.get().strip()
            try:
                val = int(val_str)
                if val < 0:
                    raise ValueError("El valor no puede ser negativo.")

                modo = mode_var.get()
                if modo == "sumar":
                    if val == 0:
                        raise ValueError("Debe ingresar al menos 1 unidad para reponer.")
                    nuevo_stock = producto.stock + val
                    detalles_txt = f"Se agregaron +{val} unidades al inventario.\nNuevo stock disponible: {nuevo_stock} unidades."
                else:
                    nuevo_stock = val
                    detalles_txt = f"Stock actualizado a {nuevo_stock} unidades."

                self.product_repo.set_stock(prod_id, nuevo_stock)
                self.actualizar_tabla_inventario()
                if self.on_inventory_changed:
                    self.on_inventory_changed()

                modal.destroy()
                messagebox.showinfo(
                    "Stock Actualizado",
                    f"¡Stock de '{producto.name}' actualizado con éxito!\n\n{detalles_txt}"
                )
            except ValueError as e:
                messagebox.showerror("Valor Inválido", f"Por favor ingrese un número válido:\n{e}")
            except Exception as e:
                messagebox.showerror("Error", f"Ocurrió un error al actualizar el stock: {e}")

        tb.Button(
            btn_box,
            text="Confirmar Reposición",
            bootstyle="success",
            command=guardar,
            width=20
        ).pack(side=LEFT, padx=(0, 10))

        tb.Button(
            btn_box,
            text="Cancelar",
            bootstyle="secondary",
            command=modal.destroy,
            width=12
        ).pack(side=LEFT)
