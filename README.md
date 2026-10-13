# TascaMaster - Sistema POS & Control de Inventario

Sistema de punto de venta (POS) y gestión de inventario para tasca/restaurante desarrollado en Python con **ttkbootstrap** y **SQLite**.

---

## 📁 Estructura del Proyecto

El proyecto está organizado siguiendo una arquitectura modular por capas (Separación de Responsabilidades):

```text
inventario-venta/
├── assets/                  # Recursos estáticos (fuentes, iconos, imágenes)
│   └── fonts/
│       └── MaterialIcons-Regular.ttf
├── database/                # Capa de persistencia y datos
│   ├── __init__.py
│   ├── connection.py        # Gestor de conexión y esquema SQLite
│   └── repository.py        # Operaciones CRUD (productos y ventas)
├── models/                  # Entidades de dominio (dataclasses)
│   ├── __init__.py
│   ├── product.py           # Modelo de Producto
│   └── sale.py              # Modelo de Venta y Detalle de Venta
├── ui/                      # Capa de Presentación (Interfaz Gráfica)
│   ├── __init__.py
│   ├── style.py             # Tema oscuro corporativo y estilos ttkbootstrap
│   ├── components/          # Componentes visuales reutilizables
│   │   ├── __init__.py
│   │   ├── sidebar.py       # Barra lateral de navegación
│   │   └── header.py        # Encabezado superior dinámico
│   └── views/               # Vistas principales del sistema
│       ├── __init__.py
│       ├── pos_view.py       # Punto de Venta (Catálogo, Ticket y Cobro)
│       ├── inventory_view.py # Control de Inventario y Modal de nuevo producto
│       └── sales_view.py     # Métricas del día y Registro de Transacciones
├── config.py                # Variables de configuración global y negocio
├── main.py                  # Punto de entrada de la aplicación
├── requirements.txt         # Dependencias del entorno
└── tasca.db                 # Base de datos local SQLite
```

---

## ✨ Características Principales

1. **Punto de Venta (POS):**
   - Catálogo interactivo de productos con filtrado por categoría y búsqueda en tiempo real.
   - Carrito de compras con cálculo automático de subtotal, servicio/impuestos (10%) y total.
   - Múltiples formas de pago: *Efectivo*, *Tarjeta* (con solicitud de referencia) y *Pago Móvil* (con solicitud de referencia).
   - Validación y registro de número de referencia para operaciones electrónicas.
   - Descuento de stock en tiempo real con validación de existencia.

2. **Control de Inventario:**
   - Visualización tabular con alertas de estado (*Disponible*, *Stock Bajo*, *Agotado*).
   - Búsqueda en vivo por nombre o categoría.
   - Modal para agregar nuevos productos con validación de datos.
   - **Eliminación de productos** con confirmación de seguridad y sincronización en tiempo real con el Punto de Venta (POS).
   - Menú contextual (clic derecho) y atajo con la tecla `Supr` / `Delete`.

3. **Módulo de Ventas & Métricas:**
   - Métricas en tiempo real: Ventas Totales, Productos Vendidos, Transacciones y Ticket Promedio.
   - Historial detallado de tickets del día persistido en SQLite, incluyendo **Fecha**, **Hora**, **Método de Pago** y **N° de Referencia**.

4. **Diseño y Rendimiento:**
   - Iconografía vectorial basada en **Google Material Icons** (`assets/fonts/MaterialIcons-Regular.ttf`).
   - Tema oscuro corporativo *Tasca Dark* con diseño moderno y filas cebradas.
   - Totalmente compatible con Python 3.14 y Tcl 9 (sin advertencias de obsolescencia).

---

## 🚀 Instalación y Ejecución

### 1. Activar el entorno virtual
```bash
source .venv/bin/activate
```

### 2. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 3. Ejecutar la aplicación
```bash
python main.py
```
