"""Punto de entrada principal y orquestador del backend de análisis de resistencia eléctrica."""

from pathlib import Path
import sys
import pandas as pd

if __package__ is None or __package__ == "":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.calculo_resistencia import (
    RANGO_BAJO_VALOR,
    RANGO_MEDIO_VALOR,
    calcular_deriva_patron,
    calcular_gammas_y_humedad,
    calcular_incertidumbre_resistencia,
    corregir_resistencias_por_temperatura,
    procesar_rango_bajo,
    procesar_rango_medio,
)
from backend.calculo_temperatura import (
    calcular_incertidumbre_temperatura,
    calcular_temperaturas_mediciones,
)
from backend.graficos import graficar_resultados
from backend.lectura_archivos import (
    armar_dict_sensor,
    cargar_archivo_dat,
    cargar_archivo_mea,
    cargar_base_datos,
    obtener_datos_patron,
)
from backend.presentacion import (
    imprimir_banner,
    imprimir_configuracion,
    imprimir_estado,
    imprimir_resumen_resultados,
    imprimir_tablas_mediciones,
)
from backend.utilidades import redondear_con_incertidumbre

# Ajuste de formato decimal para DataFrames
pd.options.display.float_format = "{:.11f}".format

# ============================================================================
# VARIABLES INDEPENDIENTES DE CONFIGURACIÓN (Rutas y parámetros del ensayo)
# ============================================================================
_DIRECTORIO_RAIZ = Path(__file__).resolve().parent.parent
_DIRECTORIO_ARCHIVOS = Path(__file__).resolve().parent / "files"

# --- Rutas de archivos de entrada ---
RUTA_ARCHIVO_MEA = str(_DIRECTORIO_ARCHIVOS / "AALN367.mea")
RUTA_ARCHIVO_DAT = str(_DIRECTORIO_ARCHIVOS / "AALN367.dat")
RUTA_ARCHIVO_BASE = str(_DIRECTORIO_ARCHIVOS / "Base-10-2026.txt")

# --- Selección de patrón, sensores y parámetros de análisis ---
PATRON_SELECCIONADO = "L&N-1 ohm (321)"

SENSOR_RS_SELECCIONADO = "RTD-ROSEMOUNT"
COLUMNA_DAT_RS = 1          # 1: Columna 1 (Mean S1), 2: Columna 2 (Mean S2)
DMM_RS = "HP34401A"         # Opciones: "HP34401A", "HP34420A", "HP3458A"

SENSOR_RX_SELECCIONADO = "LPCPT10002"
COLUMNA_DAT_RX = 2          # 1: Columna 1 (Mean S1), 2: Columna 2 (Mean S2)
DMM_RX = "HP34401A"         # Opciones: "HP34401A", "HP34420A", "HP3458A"

TIPO_RANGO = RANGO_BAJO_VALOR  # RANGO_BAJO_VALOR (0) o RANGO_MEDIO_VALOR (1)
MUESTRAS_ESTADISTICA = 25
RX_SETEADO_COMO_RS = False     # True si el mesurando Rx fue conectado a Rs en el puente
EXTENSOR_6011D_300 = True      # True si se utilizó el extensor de rango 6011D/300

# --- Opciones de gráficos ---
GRAFICAR_RESULTADOS = True
MOSTRAR_GRAFICOS = True
CARPETA_SALIDA_GRAFICOS = None  # Ejemplo: str(_DIRECTORIO_RAIZ / "graficos_salida")


def construir_tabla_mediciones(datos_mea, res_corr, temps):
    """
    Construye el DataFrame resumen por cada medición procesada.

    Parámetros:
        datos_mea (dict): Datos parseados del archivo .mea.
        res_corr (dict): Resistencias corregidas por temperatura y desvíos.
        temps (dict): Listas de temperaturas formateadas para Rs y Rx.

    Retorna:
        pd.DataFrame: Tabla consolidada con cada medición y sus metadatos temporales.
    """
    return pd.DataFrame(
        {
            "Medición": datos_mea["eje_mediciones"],
            "Resistencia Media [Ω]": res_corr["resistencias_corregidas"],
            "Desvío Estándar Muestral": res_corr["desvios_str"],
            "Temperatura del patrón [°C]": temps["temps_rs_str"],
            "Temperatura de Mesurando [°C]": temps["temps_rx_str"],
            "Fecha de inicio": datos_mea["start_date_list"],
            "Horario de Inicio": datos_mea["start_hour_list"],
            "Fecha de Finalización": datos_mea["stop_date_list"],
            "Horario de Finalización": datos_mea["stop_hour_list"],
        }
    )


def ejecutar_analisis(
    ruta_mea=RUTA_ARCHIVO_MEA,
    ruta_dat=RUTA_ARCHIVO_DAT,
    ruta_base=RUTA_ARCHIVO_BASE,
    nombre_patron=PATRON_SELECCIONADO,
    sensor_rs=SENSOR_RS_SELECCIONADO,
    columna_rs=COLUMNA_DAT_RS,
    dmm_rs=DMM_RS,
    sensor_rx=SENSOR_RX_SELECCIONADO,
    columna_rx=COLUMNA_DAT_RX,
    dmm_rx=DMM_RX,
    tipo_rango=TIPO_RANGO,
    n_muestras=MUESTRAS_ESTADISTICA,
    gamma_inv=RX_SETEADO_COMO_RS,
    usar_extensor=EXTENSOR_6011D_300,
    graficar=GRAFICAR_RESULTADOS,
    mostrar_graficos=MOSTRAR_GRAFICOS,
    carpeta_salida_graficos=CARPETA_SALIDA_GRAFICOS,
    mostrar_consola=True,
):
    """
    Ejecuta el flujo completo de carga, procesamiento, cálculo de incertidumbre y salida.

    Parámetros:
        ruta_mea (str): Ruta al archivo .mea de mediciones del puente MI6010.
        ruta_dat (str): Ruta al archivo .dat de temperaturas.
        ruta_base (str): Ruta al archivo .txt de base de datos de patrones y sensores.
        nombre_patron (str): Nombre del resistor patrón en la base de datos.
        sensor_rs (str): Nombre del sensor de temperatura para Rs.
        columna_rs (int): Número de columna del .dat para Rs (1 o 2).
        dmm_rs (str): Modelo del multímetro utilizado para Rs.
        sensor_rx (str): Nombre del sensor de temperatura para Rx.
        columna_rx (int): Número de columna del .dat para Rx (1 o 2).
        dmm_rx (str): Modelo del multímetro utilizado para Rx.
        tipo_rango (int): 0 para Rango Bajo, 1 para Rango Medio.
        n_muestras (int): Cantidad de muestras finales por medición para estadística.
        gamma_inv (bool): True si Rx fue conectado en los bornes de Rs.
        usar_extensor (bool): True si se utilizó el extensor de rango 6011D/300.
        graficar (bool): True para generar los gráficos con Matplotlib.
        mostrar_graficos (bool): True para mostrar los gráficos en pantalla.
        carpeta_salida_graficos (str | None): Carpeta opcional para guardar PNGs.
        mostrar_consola (bool): True para imprimir estados y tablas con Rich en consola.

    Retorna:
        dict: Diccionario completo con configuración, datos intermedios, incertidumbres y resultados finales.
    """
    if tipo_rango not in (RANGO_BAJO_VALOR, RANGO_MEDIO_VALOR):
        raise ValueError("tipo_rango debe ser 0 (Rango Bajo) o 1 (Rango Medio).")

    config = {
        "ruta_mea": ruta_mea,
        "ruta_dat": ruta_dat,
        "ruta_base": ruta_base,
        "nombre_patron": nombre_patron,
        "sensor_rs": sensor_rs,
        "columna_rs": columna_rs,
        "dmm_rs": dmm_rs,
        "sensor_rx": sensor_rx,
        "columna_rx": columna_rx,
        "dmm_rx": dmm_rx,
        "tipo_rango": tipo_rango,
        "n_muestras": n_muestras,
        "gamma_inv": gamma_inv,
        "usar_extensor": usar_extensor,
    }

    if mostrar_consola:
        imprimir_banner()
        imprimir_configuracion(config)
        imprimir_estado("Leyendo base de datos de patrones y sensores...", nivel="step")

    df_patrones, _, _, df_sensores = cargar_base_datos(ruta_base)
    patron_dict = obtener_datos_patron(df_patrones, nombre_patron)
    sensor_rs_dict = armar_dict_sensor(df_sensores, sensor_rs)
    sensor_rx_dict = armar_dict_sensor(df_sensores, sensor_rx)

    if mostrar_consola:
        imprimir_estado(
            f"Base cargada ({len(df_patrones)} patrones, {len(df_sensores)} sensores).",
            nivel="ok",
        )
        imprimir_estado("Procesando archivo de mediciones .mea...", nivel="step")

    datos_mea = cargar_archivo_mea(ruta_mea, n_muestras=n_muestras)

    if mostrar_consola:
        imprimir_estado(
            f"Archivo .mea procesado: {datos_mea['cantidad_mediciones']} mediciones válidas "
            f"(de {datos_mea['total_bloques_archivo']} bloques leídos).",
            nivel="ok",
        )
        imprimir_estado("Procesando archivo de temperatura .dat...", nivel="step")

    df_temp = cargar_archivo_dat(ruta_dat)
    temps = calcular_temperaturas_mediciones(
        datos_mea=datos_mea,
        df_temp=df_temp,
        sensor_rs_dict=sensor_rs_dict,
        columna_rs=columna_rs,
        sensor_rx_dict=sensor_rx_dict,
        columna_rx=columna_rx,
    )

    if mostrar_consola:
        imprimir_estado(
            f"Archivo .dat procesado ({len(df_temp)} registros de temperatura).",
            nivel="ok",
        )
        imprimir_estado("Calculando ratios, corrección térmica y deriva...", nivel="step")

    res_gammas = calcular_gammas_y_humedad(datos_mea, gamma_inv=gamma_inv)
    res_corr = corregir_resistencias_por_temperatura(
        gamma_list=res_gammas["gamma_list"],
        std_gamma_list=datos_mea["std_gamma_list"],
        temps_rs_c=temps["temps_rs_c"],
        patron_dict=patron_dict,
    )
    res_deriva = calcular_deriva_patron(
        patron_dict=patron_dict,
        fecha_medicion_str=datos_mea["start_date_list"][0],
    )

    if tipo_rango == RANGO_BAJO_VALOR:
        res_rango = procesar_rango_bajo(
            gamma_list=res_gammas["gamma_list"],
            resistencias_corregidas=res_corr["resistencias_corregidas"],
            cantidad_grupo=3,
        )
    else:
        res_rango = procesar_rango_medio(
            eje_mediciones=datos_mea["eje_mediciones"],
            gamma_list=res_gammas["gamma_list"],
            resistencias_corregidas=res_corr["resistencias_corregidas"],
            fechas_inicio=datos_mea["start_date_list"],
        )

    if mostrar_consola:
        imprimir_estado("Calculando incertidumbres combinadas (resistencia y temperatura)...", nivel="step")

    inc_resistencia = calcular_incertidumbre_resistencia(
        tipo_rango=tipo_rango,
        cantidad_mediciones=datos_mea["cantidad_mediciones"],
        patron_dict=patron_dict,
        res_gammas=res_gammas,
        res_rango=res_rango,
        res_deriva=res_deriva,
        usar_extensor=usar_extensor,
        k=2.0,
    )

    inc_temp_rs = calcular_incertidumbre_temperatura(
        lecturas_ohm=temps["temps_rs_ohm"],
        temp_promedio_ohm=temps["temp_avg_rs_ohm"],
        u_a_ohm=temps["ua_temp_rs_ohm"],
        sensor_dict=sensor_rs_dict,
        modelo_dmm=dmm_rs,
        k=2.0,
    )
    inc_temp_rx = calcular_incertidumbre_temperatura(
        lecturas_ohm=temps["temps_rx_ohm"],
        temp_promedio_ohm=temps["temp_avg_rx_ohm"],
        u_a_ohm=temps["ua_temp_rx_ohm"],
        sensor_dict=sensor_rx_dict,
        modelo_dmm=dmm_rx,
        k=2.0,
    )

    rx_sin_redondear = res_rango["avg_total_r"]
    rx_redondeado, uc_rx_formateada, decimales = redondear_con_incertidumbre(
        rx_sin_redondear, inc_resistencia["uc_rx"]
    )
    df_mediciones = construir_tabla_mediciones(datos_mea, res_corr, temps)

    resultados = {
        "configuracion": config,
        "patron": patron_dict,
        "sensor_rs": sensor_rs_dict,
        "sensor_rx": sensor_rx_dict,
        "datos_mea": datos_mea,
        "temperaturas": temps,
        "gammas_humedad": res_gammas,
        "resistencias_corregidas": res_corr,
        "deriva_patron": res_deriva,
        "resultados_rango": res_rango,
        "incertidumbre_resistencia": inc_resistencia,
        "incertidumbre_temp_rs": inc_temp_rs,
        "incertidumbre_temp_rx": inc_temp_rx,
        "df_mediciones": df_mediciones,
        "resumen_final": {
            "rx_sin_redondear": rx_sin_redondear,
            "rx_redondeado": rx_redondeado,
            "uc_rx_formateada": uc_rx_formateada,
            "uc_rx_ppm": inc_resistencia["uc_rx_ppm"],
            "decimales": decimales,
        },
        "rutas_graficos": [],
    }

    if mostrar_consola:
        imprimir_estado("Cálculos completados correctamente.", nivel="ok")
        imprimir_resumen_resultados(resultados)
        imprimir_tablas_mediciones(resultados)

    if graficar:
        if mostrar_consola:
            imprimir_estado("Generando gráficos con Matplotlib...", nivel="step")
        resultados["rutas_graficos"] = graficar_resultados(
            resultados,
            mostrar=mostrar_graficos,
            carpeta_salida=carpeta_salida_graficos,
        )
        if mostrar_consola:
            imprimir_estado("Gráficos generados.", nivel="ok")

    return resultados


if __name__ == "__main__":
    try:
        ejecutar_analisis()
    except Exception as error:
        imprimir_estado(f"Error durante la ejecución: {error}", nivel="error")
        raise
