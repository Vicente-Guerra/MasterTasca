"""
Cliente para la API de DolarApi.com (Venezuela).
Consulta exclusivamente la cotización oficial del Banco Central de Venezuela (BCV).
"""
import json
import urllib.request
from typing import Optional, Dict, Any

URL_OFICIAL_BCV = "https://ve.dolarapi.com/v1/dolares/oficial"


def obtener_tasa_oficial_bcv(timeout: int = 6) -> Optional[float]:
    """
    Consulta exclusivamente la cotización del Dólar Oficial del BCV desde ve.dolarapi.com.
    Retorna el valor numérico oficial o None si la conexión falla.
    """
    detalles = obtener_detalles_oficial_bcv(timeout=timeout)
    if detalles and "promedio" in detalles and detalles["promedio"]:
        try:
            val = float(detalles["promedio"])
            if val > 0:
                return round(val, 4)
        except (ValueError, TypeError):
            pass
    return None


def obtener_detalles_oficial_bcv(timeout: int = 6) -> Optional[Dict[str, Any]]:
    """
    Obtiene los datos completos del Dólar Oficial emitido por el BCV.
    """
    try:
        req = urllib.request.Request(
            URL_OFICIAL_BCV,
            headers={"User-Agent": "TascaMaster-POS/2.4 (compatible; Python/urllib)"}
        )
        with urllib.request.urlopen(req, timeout=timeout) as response:
            if response.status == 200:
                data = json.loads(response.read().decode("utf-8"))
                return data
    except Exception as e:
        print(f"[DolarApi] Error al consultar Dólar Oficial BCV ({URL_OFICIAL_BCV}): {e}")
    return None
