"""
Utilidades auxiliares para la interfaz de usuario (UI).
"""
import queue
import threading
import tkinter as tk
from tkinter import messagebox, StringVar
import ttkbootstrap as tb
from ttkbootstrap.constants import W, X, LEFT, RIGHT
from ui.icons import get_icon_image


def calcular_centro_pantalla(widget: tk.Misc, ancho: int, alto: int) -> tuple[int, int]:
    """
    Calcula las coordenadas (x, y) para posicionar una ventana en el centro de la pantalla.

    Args:
        widget: Cualquier widget de Tkinter activo para obtener las métricas de pantalla.
        ancho: Ancho de la ventana en píxeles.
        alto: Alto de la ventana en píxeles.

    Returns:
        tuple[int, int]: Coordenadas (x, y) centradas.
    """
    try:
        widget.update_idletasks()
        sw = widget.winfo_screenwidth()
        sh = widget.winfo_screenheight()
        x = max(0, (sw - ancho) // 2)
        y = max(0, (sh - alto) // 2)
        return (x, y)
    except Exception:
        return (100, 100)


_modales_activos = []
_listeners_instalados = False


def _gestionar_clic_global(event):
    """
    Cierra automáticamente cualquier ventana modal/popup activa si el usuario
    hace clic izquierdo o derecho en cualquier parte de la pantalla fuera de ella.
    """
    if not _modales_activos:
        return None

    hubo_cierre = False
    for modal in list(reversed(_modales_activos)):
        if not modal.winfo_exists():
            if modal in _modales_activos:
                _modales_activos.remove(modal)
            continue

        w = event.widget

        # 1. Verificar si el widget clicado es el propio modal o está dentro de él
        try:
            if w == modal or w.winfo_toplevel() == modal or str(w).startswith(str(modal)):
                continue
        except Exception:
            pass

        # 2. Verificar por coordenadas de pantalla (incluyendo margen superior de barra de título)
        try:
            x0 = modal.winfo_rootx()
            y0 = modal.winfo_rooty()
            w_box = modal.winfo_width()
            h_box = modal.winfo_height()
            x1 = x0 + w_box
            y1 = y0 + h_box
            if (x0 <= event.x_root <= x1) and (y0 - 45 <= event.y_root <= y1):
                continue
        except Exception:
            pass

        # Clic fuera detectado: destruir el modal
        try:
            modal.destroy()
            hubo_cierre = True
        except Exception:
            pass

    if hubo_cierre:
        return "break"
    return None


def hacer_modal(modal: tk.Toplevel, parent: tk.Misc | None = None):
    """
    Configura una ventana Toplevel para que actúe como diálogo flotante que:
    1. Se mantiene siempre visible sobre la ventana principal (transient).
    2. Recibe el foco de teclado para escribir de inmediato.
    3. Se cierra automáticamente al hacer clic izquierdo o derecho en cualquier parte fuera de ella.
    4. Se cierra al presionar la tecla Escape.
    """
    global _listeners_instalados
    top = parent.winfo_toplevel() if parent else modal.master
    if top:
        try:
            modal.transient(top)
        except Exception:
            pass

    # Cerrar con tecla Escape
    try:
        modal.bind("<Escape>", lambda e: modal.destroy(), add="+")
    except Exception:
        pass

    # Instalar listener global una sola vez en la aplicación
    if not _listeners_instalados and top:
        try:
            top.bind_all("<Button-1>", _gestionar_clic_global, add="+")
            top.bind_all("<Button-3>", _gestionar_clic_global, add="+")
            _listeners_instalados = True
        except Exception:
            pass

    # Registrar el modal en la lista de ventanas activas tras breve lapso
    # para evitar que el clic que abrió la ventana la cierre inmediatamente
    def _registrar():
        if modal.winfo_exists() and modal not in _modales_activos:
            _modales_activos.append(modal)

    modal.after(80, _registrar)

    # Remover de la lista al cerrarse
    def _al_destruir(e):
        if e.widget == modal and modal in _modales_activos:
            _modales_activos.remove(modal)

    modal.bind("<Destroy>", _al_destruir, add="+")

    try:
        modal.focus_set()
    except Exception:
        pass


def abrir_modal_tasa_bcv(parent: tk.Misc):
    """Abre un modal centrado para configurar o sincronizar la tasa del dólar mediante DolarApi.com."""
    from services.currency_service import CurrencyService
    cs = CurrencyService.get_instance()

    w, h = 420, 350
    pos = calcular_centro_pantalla(parent, w, h)
    modal = tb.Toplevel(title="Tasa de Cambio del Dólar", size=(w, h), position=pos)
    modal.geometry(f"{w}x{h}+{pos[0]}+{pos[1]}")
    modal.resizable(False, False)
    hacer_modal(modal, parent)

    ico_sync = get_icon_image("exchange", size=15, color="#ffffff")

    tb.Label(
        modal,
        text="Tasa de Cambio (VES / $):",
        font=("Inter", 11, "bold"),
        bootstyle="inverse-dark"
    ).pack(anchor=W, padx=25, pady=(18, 4))

    tb.Label(
        modal,
        text="Actualice la tasa automáticamente o ingrésela manualmente:",
        font=("Inter", 8),
        foreground="#adb5bd",
        bootstyle="inverse-dark"
    ).pack(anchor=W, padx=25, pady=(0, 10))

    # Botón para sincronización automática con DolarApi.com
    lbl_api_feedback = tb.Label(
        modal,
        text="Fuente en línea: ve.dolarapi.com",
        font=("Inter", 8, "italic"),
        foreground="#0dcaf0",
        bootstyle="inverse-dark"
    )

    def sincronizar_desde_api():
        btn_sync.configure(state="disabled", text=" Consultando DolarApi.com...")
        lbl_api_feedback.configure(text="Conectando con la API en tiempo real...", foreground="#ffc107")

        q = queue.Queue()

        def _hilo():
            from services.dolar_api import obtener_detalles_oficial_bcv
            try:
                detalles = obtener_detalles_oficial_bcv(timeout=8)
                if detalles and "promedio" in detalles and detalles["promedio"]:
                    tasa = float(detalles["promedio"])
                    if tasa > 0:
                        q.put((True, tasa, "Sincronizado con éxito"))
                        return
                q.put((False, None, "No se recibió respuesta válida de DolarApi.com"))
            except Exception as e:
                q.put((False, None, f"Error de conexión: {e}"))

        threading.Thread(target=_hilo, daemon=True).start()

        def _verificar_resultado():
            try:
                exito, tasa, msg = q.get_nowait()
                btn_sync.configure(state="normal", text=" Sincronizar Dólar Oficial BCV (DolarApi.com)")
                if exito and tasa:
                    cs.set_bcv_rate(tasa)
                    var_tasa.set(f"{tasa:.4f}")
                    lbl_api_feedback.configure(
                        text=f"✅ Sincronizado con éxito: {tasa:.4f} Bs/$",
                        foreground="#2ecc71"
                    )
                else:
                    lbl_api_feedback.configure(
                        text=f"❌ {msg}",
                        foreground="#dc3545"
                    )
            except queue.Empty:
                if modal.winfo_exists():
                    modal.after(50, _verificar_resultado)

        modal.after(50, _verificar_resultado)

    btn_sync = tb.Button(
        modal,
        text=" Sincronizar Dólar Oficial BCV (DolarApi.com)",
        image=ico_sync,
        compound=LEFT,
        bootstyle="info",
        command=sincronizar_desde_api
    )
    btn_sync.pack(fill=X, padx=25, pady=(0, 4))
    lbl_api_feedback.pack(anchor=W, padx=25, pady=(0, 12))

    tb.Separator(modal, bootstyle="secondary").pack(fill=X, padx=25, pady=(0, 12))

    tb.Label(
        modal,
        text="Valor de la Tasa en Bolívares:",
        font=("Inter", 9, "bold"),
        bootstyle="inverse-dark"
    ).pack(anchor=W, padx=25, pady=(0, 4))

    var_tasa = StringVar(value=f"{cs.bcv_rate:.4f}")
    e_tasa = tb.Entry(modal, textvariable=var_tasa, width=32, font=("Inter", 11, "bold"))
    e_tasa.pack(padx=25, pady=(0, 5))
    e_tasa.focus_set()
    e_tasa.select_range(0, tk.END)

    def guardar():
        try:
            val_str = var_tasa.get().replace(",", ".").strip()
            nueva_tasa = float(val_str)
            if nueva_tasa <= 0:
                raise ValueError("La tasa debe ser mayor a 0.")

            cs.set_bcv_rate(nueva_tasa)
            modal.destroy()
            messagebox.showinfo(
                "Tasa Actualizada",
                f"La tasa oficial fue actualizada a {nueva_tasa:.4f} Bs/$.\nTodos los precios se han recalculado automáticamente."
            )
        except ValueError as err:
            messagebox.showerror("Error", f"Valor inválido para la tasa:\n{err}")

    e_tasa.bind("<Return>", lambda event: guardar())

    btn_box = tb.Frame(modal)
    btn_box.pack(fill=X, padx=25, pady=(15, 10))

    tb.Button(btn_box, text="Cancelar", bootstyle="secondary-outline", command=modal.destroy).pack(side=LEFT, expand=True, fill=X, padx=(0, 5))
    tb.Button(btn_box, text="Guardar y Aplicar", bootstyle="primary", command=guardar).pack(side=RIGHT, expand=True, fill=X, padx=(5, 0))
