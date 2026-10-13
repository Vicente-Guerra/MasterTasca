"""
Vista de Configuración del Sistema (Ajuste de Impuestos y Gestión de Categorías).
Permite personalizar parámetros fiscales y categorías directamente desde la interfaz.
"""
from tkinter import StringVar, messagebox
import ttkbootstrap as tb
from ttkbootstrap.constants import LEFT, RIGHT, BOTH, X, Y, W, END

from config import COLORS
from database.repository import ProductRepository
from services.settings_service import SettingsService
from services.currency_service import CurrencyService
from ui.utils import abrir_modal_tasa_bcv
from ui.icons import get_icon_image


class SettingsView(tb.Frame):
    def __init__(self, parent, on_settings_changed=None, **kwargs):
        super().__init__(parent, style="AppBackground.TFrame", **kwargs)
        self.on_settings_changed = on_settings_changed
        self.settings_service = SettingsService.get_instance()
        self.currency_service = CurrencyService.get_instance()
        self.product_repo = ProductRepository()

        # Iconos
        self.ico_percent = get_icon_image("percent", size=20, color=COLORS["info"])
        self.ico_label = get_icon_image("label", size=20, color=COLORS["warning"])
        self.ico_add = get_icon_image("add", size=16, color="#ffffff")
        self.ico_delete = get_icon_image("delete", size=16, color="#ffffff")
        self.ico_refresh = get_icon_image("refresh", size=16, color="#ffffff")
        self.ico_exchange = get_icon_image("exchange", size=18, color=COLORS["success"])

        self._crear_layout()
        self.actualizar_ui()

    def _crear_layout(self):
        # 1. Contenedor Principal en Dos Columnas (Impuestos a la izquierda, Categorías a la derecha)
        main_box = tb.Frame(self, style="AppBackground.TFrame")
        main_box.pack(expand=True, fill=BOTH)

        col_left = tb.Frame(main_box, style="AppBackground.TFrame")
        col_left.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 10))

        col_right = tb.Frame(main_box, style="AppBackground.TFrame")
        col_right.pack(side=RIGHT, fill=BOTH, expand=True, padx=(10, 0))

        # ==============================================================
        # PANEL IZQUIERDO: CONFIGURACIÓN DE IMPUESTO / SERVICIO
        # ==============================================================
        card_tax = tb.Frame(col_left, bootstyle="dark", padding=20)
        card_tax.pack(fill=X, pady=(0, 15))

        tax_header = tb.Frame(card_tax, bootstyle="dark")
        tax_header.pack(fill=X, pady=(0, 10))
        tb.Label(tax_header, image=self.ico_percent, bootstyle="inverse-dark").pack(side=LEFT, padx=(0, 8))
        tb.Label(tax_header, text="Impuesto / Servicio (%)", font=("Inter", 12, "bold"), bootstyle="inverse-dark").pack(side=LEFT)

        tb.Label(
            card_tax,
            text="Establece el porcentaje que se aplicará automáticamente sobre el subtotal de cada compra en el Punto de Venta.",
            font=("Inter", 9),
            foreground="#adb5bd",
            wraplength=480,
            bootstyle="inverse-dark"
        ).pack(anchor=W, pady=(0, 15))

        # Formulario de Impuesto
        input_box = tb.Frame(card_tax, bootstyle="dark")
        input_box.pack(fill=X, pady=(0, 15))

        tb.Label(input_box, text="Porcentaje de Impuesto (%):", font=("Inter", 10, "bold"), bootstyle="inverse-dark").pack(side=LEFT, padx=(0, 10))
        self.tax_var = StringVar(value=f"{self.settings_service.tax_percent:g}")
        self.e_tax = tb.Entry(input_box, textvariable=self.tax_var, width=10, font=("Inter", 11, "bold"))
        self.e_tax.pack(side=LEFT, padx=(0, 12))

        tb.Button(
            input_box,
            text="Guardar Impuesto",
            bootstyle="primary",
            command=self._guardar_impuesto
        ).pack(side=LEFT)

        # Previsualización interactiva de cálculo
        self.lbl_tax_preview = tb.Label(
            card_tax,
            text="",
            font=("Inter", 9, "italic"),
            foreground="#2ecc71",
            bootstyle="inverse-dark"
        )
        self.lbl_tax_preview.pack(anchor=W)
        self.tax_var.trace_add("write", lambda *args: self._actualizar_preview_tax())
        self._actualizar_preview_tax()

        # ==============================================================
        # PANEL INFERIOR IZQUIERDO: TASA OFICIAL BCV Y DIVISAS
        # ==============================================================
        card_curr = tb.Frame(col_left, bootstyle="dark", padding=20)
        card_curr.pack(fill=X)

        curr_header = tb.Frame(card_curr, bootstyle="dark")
        curr_header.pack(fill=X, pady=(0, 10))
        tb.Label(curr_header, image=self.ico_exchange, bootstyle="inverse-dark").pack(side=LEFT, padx=(0, 8))
        tb.Label(curr_header, text="Tasa de Cambio Oficial (BCV)", font=("Inter", 12, "bold"), bootstyle="inverse-dark").pack(side=LEFT)

        tb.Label(
            card_curr,
            text="La tasa oficial del Banco Central de Venezuela (BCV) sincroniza los precios y equivalencias en Bolívares (VES) y Dólares (USD).",
            font=("Inter", 9),
            foreground="#adb5bd",
            wraplength=480,
            bootstyle="inverse-dark"
        ).pack(anchor=W, pady=(0, 12))

        box_bcv_info = tb.Frame(card_curr, bootstyle="dark")
        box_bcv_info.pack(fill=X)

        self.lbl_bcv_status = tb.Label(
            box_bcv_info,
            text=f"Tasa activa: {self.currency_service.bcv_rate:.2f} Bs/$",
            font=("Inter", 11, "bold"),
            foreground="#0dcaf0",
            bootstyle="inverse-dark"
        )
        self.lbl_bcv_status.pack(side=LEFT, padx=(0, 15))

        tb.Button(
            box_bcv_info,
            text=" Sincronizar / Editar Tasa BCV",
            bootstyle="info-outline",
            command=lambda: abrir_modal_tasa_bcv(self)
        ).pack(side=LEFT)

        # ==============================================================
        # PANEL DERECHO: GESTIÓN DE CATEGORÍAS
        # ==============================================================
        card_cats = tb.Frame(col_right, bootstyle="dark", padding=20)
        card_cats.pack(fill=BOTH, expand=True)

        cats_header = tb.Frame(card_cats, bootstyle="dark")
        cats_header.pack(fill=X, pady=(0, 10))
        tb.Label(cats_header, image=self.ico_label, bootstyle="inverse-dark").pack(side=LEFT, padx=(0, 8))
        tb.Label(cats_header, text="Categorías de Productos", font=("Inter", 12, "bold"), bootstyle="inverse-dark").pack(side=LEFT)

        tb.Label(
            card_cats,
            text="Añade o elimina las categorías disponibles en el catálogo del Punto de Venta y en el formulario de Nuevo Producto.",
            font=("Inter", 9),
            foreground="#adb5bd",
            wraplength=480,
            bootstyle="inverse-dark"
        ).pack(anchor=W, pady=(0, 15))

        # Agregar nueva categoría
        add_box = tb.Frame(card_cats, bootstyle="dark")
        add_box.pack(fill=X, pady=(0, 12))

        self.new_cat_var = StringVar()
        tb.Label(add_box, text="Nueva Categoría:", font=("Inter", 9, "bold"), bootstyle="inverse-dark").pack(side=LEFT, padx=(0, 8))
        self.e_new_cat = tb.Entry(add_box, textvariable=self.new_cat_var, width=20, font=("Inter", 10))
        self.e_new_cat.pack(side=LEFT, padx=(0, 8))
        self.e_new_cat.bind("<Return>", lambda e: self._agregar_categoria())

        tb.Button(
            add_box,
            text=" Agregar",
            image=self.ico_add,
            compound=LEFT,
            bootstyle="success",
            command=self._agregar_categoria
        ).pack(side=LEFT)

        # Tabla / Lista de Categorías
        cat_table_frame = tb.Frame(card_cats, bootstyle="dark")
        cat_table_frame.pack(fill=BOTH, expand=True, pady=(0, 12))

        cols = ("categoria", "productos")
        self.tree_cats = tb.Treeview(cat_table_frame, columns=cols, show="headings", height=8, bootstyle="dark")
        self.tree_cats.heading("categoria", text="Categoría", anchor="w")
        self.tree_cats.heading("productos", text="Productos Asociados", anchor="center")
        self.tree_cats.column("categoria", width=220, anchor="w")
        self.tree_cats.column("productos", width=140, anchor="center")

        scroll_cats = tb.Scrollbar(cat_table_frame, orient="vertical", bootstyle="round", command=self.tree_cats.yview)
        self.tree_cats.configure(yscrollcommand=scroll_cats.set)

        self.tree_cats.pack(side=LEFT, fill=BOTH, expand=True)
        scroll_cats.pack(side=RIGHT, fill=Y)

        # Botones de Acción para Categorías
        cat_actions = tb.Frame(card_cats, bootstyle="dark")
        cat_actions.pack(fill=X)

        tb.Button(
            cat_actions,
            text=" Eliminar Categoría",
            image=self.ico_delete,
            compound=LEFT,
            bootstyle="danger-outline",
            command=self._eliminar_categoria
        ).pack(side=LEFT, padx=(0, 10))

        tb.Button(
            cat_actions,
            text=" Restaurar Valores Iniciales",
            image=self.ico_refresh,
            compound=LEFT,
            bootstyle="secondary-outline",
            command=self._restaurar_valores_iniciales
        ).pack(side=RIGHT)

    def _actualizar_preview_tax(self):
        try:
            val_str = self.tax_var.get().replace(",", ".").strip()
            val = float(val_str)
            if val < 0:
                self.lbl_tax_preview.configure(text="El impuesto no puede ser negativo.")
                return
            sub_ejemplo = 100.0
            tax_calc = sub_ejemplo * (val / 100.0)
            tot_calc = sub_ejemplo + tax_calc
            self.lbl_tax_preview.configure(
                text=f"Ejemplo: Subtotal $100.00  +  Impuesto (${tax_calc:.2f})  =  Total a Cobrar: ${tot_calc:.2f}"
            )
        except ValueError:
            self.lbl_tax_preview.configure(text="Ingrese un número válido.")

    def _guardar_impuesto(self):
        try:
            val_str = self.tax_var.get().replace(",", ".").strip()
            val = float(val_str)
            if val < 0:
                raise ValueError("El porcentaje de impuesto no puede ser negativo.")

            self.settings_service.set_tax_percent(val)
            messagebox.showinfo(
                "Impuesto Actualizado",
                f"El porcentaje de impuesto se ha configurado en {val:g}% correctamente.\n"
                "Se aplicará de inmediato en todas las ventas del Punto de Venta."
            )
        except ValueError as e:
            messagebox.showerror("Valor Inválido", f"Por favor ingrese un porcentaje válido:\n{e}")

    def _agregar_categoria(self):
        cat_nombre = self.new_cat_var.get().strip()
        if not cat_nombre:
            messagebox.showwarning("Campo Vacío", "Por favor escriba el nombre de la categoría a agregar.")
            return

        if cat_nombre.lower() == "todos":
            messagebox.showwarning("Nombre Reservado", "'Todos' es una categoría reservada por el sistema.")
            return

        agregada = self.settings_service.add_category(cat_nombre)
        if agregada:
            self.new_cat_var.set("")
            self.actualizar_ui()
            messagebox.showinfo("Éxito", f"La categoría '{cat_nombre}' fue agregada con éxito.")
        else:
            messagebox.showwarning("Categoría Existente", f"La categoría '{cat_nombre}' ya se encuentra registrada.")

    def _eliminar_categoria(self):
        seleccion = self.tree_cats.selection()
        if not seleccion:
            messagebox.showwarning("Seleccione una Categoría", "Seleccione la categoría que desea eliminar de la lista.")
            return

        item = self.tree_cats.item(seleccion[0])
        cat_nombre = item["values"][0]

        # Verificar si hay productos en esta categoría
        todos_prod = self.product_repo.get_all()
        prod_en_cat = [p for p in todos_prod if p.category.lower() == cat_nombre.lower()]

        aviso_extra = ""
        if prod_en_cat:
            aviso_extra = f"\n\n⚠️ Atención: Hay {len(prod_en_cat)} producto(s) asignados a esta categoría actualmente."

        confirm = messagebox.askyesno(
            "Confirmar Eliminación",
            f"¿Está seguro de que desea eliminar la categoría '{cat_nombre}'?{aviso_extra}",
            icon="warning"
        )
        if not confirm:
            return

        eliminada = self.settings_service.delete_category(cat_nombre)
        if eliminada:
            self.actualizar_ui()
            messagebox.showinfo("Categoría Eliminada", f"La categoría '{cat_nombre}' fue eliminada.")
        else:
            messagebox.showerror("Error", "No se pudo eliminar la categoría seleccionada.")

    def _restaurar_valores_iniciales(self):
        confirm = messagebox.askyesno(
            "Restaurar Valores por Defecto",
            "¿Desea restaurar el impuesto al 10% y las categorías iniciales ('Alcohol', 'Snacks')?",
            icon="question"
        )
        if not confirm:
            return

        self.settings_service.reset_defaults()
        self.tax_var.set(f"{self.settings_service.tax_percent:g}")
        self.actualizar_ui()
        messagebox.showinfo("Valores Restaurados", "Se han restablecido los valores por defecto del sistema.")

    def actualizar_ui(self):
        """Refresca la lista de categorías y el estado de la vista."""
        # 1. Actualizar tasa BCV
        if hasattr(self, "lbl_bcv_status"):
            self.lbl_bcv_status.configure(text=f"Tasa activa: {self.currency_service.bcv_rate:.2f} Bs/$")

        # 2. Actualizar campo de impuesto
        if hasattr(self, "tax_var"):
            self.tax_var.set(f"{self.settings_service.tax_percent:g}")

        # 3. Actualizar tabla de categorías
        for row in self.tree_cats.get_children():
            self.tree_cats.delete(row)

        categorias = self.settings_service.get_categories(include_todos=False)
        productos = self.product_repo.get_all()

        conteo_por_cat = {}
        for p in productos:
            cat_p = p.category
            conteo_por_cat[cat_p.lower()] = conteo_por_cat.get(cat_p.lower(), 0) + 1

        for c in categorias:
            cant = conteo_por_cat.get(c.lower(), 0)
            self.tree_cats.insert("", END, values=(c, f"{cant} prod."))
