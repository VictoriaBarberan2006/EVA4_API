"""Reglas de negocio: condiciones de trabajo según el clima y conversión de pagos."""
from decimal import ROUND_HALF_UP, Decimal

UMBRAL_LLUVIA_MM = 2.5
UMBRAL_CALOR_C = 35.0
UMBRAL_FRIO_C = 3.0
UMBRAL_VIENTO_KPH = 40.0
UMBRAL_HUMEDAD = 90.0


def evaluar_condiciones(clima: dict) -> list[str]:
    """Devuelve las alertas operativas para un proyecto en exterior (lista vacía = sin alertas)."""
    alertas = []
    if clima["precipitacion_mm"] >= UMBRAL_LLUVIA_MM:
        alertas.append("Precipitación relevante: considere reprogramar trabajos al aire libre.")
    if clima["temperatura_c"] >= UMBRAL_CALOR_C:
        alertas.append("Calor extremo: aplique pausas e hidratación obligatorias.")
    if clima["temperatura_c"] <= UMBRAL_FRIO_C:
        alertas.append("Frío intenso: riesgo de heladas para personal y equipos.")
    if clima["viento_kph"] >= UMBRAL_VIENTO_KPH:
        alertas.append("Viento fuerte: evite trabajos en altura y manejo de grúas.")
    if clima["humedad"] >= UMBRAL_HUMEDAD:
        alertas.append("Humedad muy alta: proteja equipos electrónicos y materiales.")
    return alertas


def calcular_pago(monto: Decimal, tasa: Decimal) -> Decimal:
    """Convierte `monto` usando `tasa` y redondea a 2 decimales."""
    return (monto * tasa).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
