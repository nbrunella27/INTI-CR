"""Generación de gráficos de resultados con Matplotlib (equivalentes a los del notebook)."""

import os
import matplotlib.pyplot as plt
import numpy as np

from .calculo_resistencia import RANGO_BAJO_VALOR, RANGO_MEDIO_VALOR
from .utilidades import diferencia_a_ppm


def _finalizar_figura(fig, mostrar, ruta_guardado):
    """
    Guarda opcionalmente una figura en disco y la muestra o cierra según corresponda.

    Parámetros:
        fig (matplotlib.figure.Figure): Figura generada con Matplotlib.
        mostrar (bool): Si es True llama a plt.show().
        ruta_guardado (str | None): Ruta de archivo donde guardar la imagen PNG, o None.

    Retorna:
        str | None: Ruta del archivo guardado o None si no se guardó.
    """
    if ruta_guardado:
        os.makedirs(os.path.dirname(ruta_guardado), exist_ok=True)
        fig.savefig(ruta_guardado, dpi=150, bbox_inches="tight")

    if mostrar:
        plt.show()
    else:
        plt.close(fig)

    return ruta_guardado


def graficar_medicion_y_temperatura(
    eje_x,
    resistencias,
    incertidumbre,
    temperaturas_rx,
    mostrar=True,
    ruta_guardado=None,
):
    """
    Grafica la resistencia medida centrada en su promedio (con barras de error) y la temperatura de Rx.

    Parámetros:
        eje_x (list[str]): Etiquetas del eje X (número de medición).
        resistencias (list[float]): Valores de resistencia corregidos por temperatura en Ω.
        incertidumbre (list[float]): Incertidumbre expandida por medición en Ω.
        temperaturas_rx (list[float]): Temperaturas del mesurando en °C por medición.
        mostrar (bool): Si es True muestra la ventana gráfica.
        ruta_guardado (str | None): Ruta opcional para exportar el gráfico a PNG.

    Retorna:
        str | None: Ruta del archivo guardado si ruta_guardado fue especificado; None en caso contrario.
    """
    colores_default = plt.rcParams["axes.prop_cycle"].by_key()["color"]
    azul_default = colores_default[0]

    r_y_array = np.array(resistencias, dtype=float)
    r_y_array = r_y_array - r_y_array.mean()
    t_y_array = np.array(temperaturas_rx, dtype=float)

    fig, ax_izq = plt.subplots(figsize=(15, 6))
    ax_der = ax_izq.twinx()

    ax_izq.errorbar(eje_x, r_y_array, yerr=incertidumbre, fmt="o", capsize=5)
    ax_der.plot(eje_x, t_y_array, color="red")

    ax_izq.tick_params(axis="y", colors=azul_default)
    ax_der.tick_params(axis="y", colors="red")

    ax_izq.set_xlabel("Medición")
    ax_izq.set_ylabel("Valor medido - Valor promedio (Ω)", color=azul_default)
    ax_der.set_ylabel("Temperatura (°C)", color="red")
    ax_izq.set_title("Resultado de Medición y Temperatura")
    ax_izq.grid(True)

    return _finalizar_figura(fig, mostrar, ruta_guardado)


def graficar_por_dia(
    eje_x, resistencias_dia, incertidumbre, mostrar=True, ruta_guardado=None
):
    """
    Grafica el valor promedio diario de resistencia centrado en el promedio total con barras de error.

    Parámetros:
        eje_x (list[str]): Etiquetas de los días de medición.
        resistencias_dia (list[float]): Promedios diarios de resistencia en Ω.
        incertidumbre (list[float]): Incertidumbre expandida por día en Ω.
        mostrar (bool): Si es True muestra la ventana gráfica.
        ruta_guardado (str | None): Ruta opcional para exportar el gráfico a PNG.

    Retorna:
        str | None: Ruta del archivo guardado si ruta_guardado fue especificado; None en caso contrario.
    """
    r_y_array = np.array(resistencias_dia, dtype=float)
    r_y_array = r_y_array - r_y_array.mean()

    fig, ax = plt.subplots(figsize=(15, 6))
    ax.errorbar(eje_x, r_y_array, yerr=incertidumbre, fmt="o", capsize=5)
    ax.set_xlabel("Día de Medición")
    ax.set_ylabel("Valor medido - Valor promedio (Ω)")
    ax.set_title("Medición con Incertidumbre")
    ax.grid(True)

    return _finalizar_figura(fig, mostrar, ruta_guardado)


def graficar_por_set(
    eje_x, resistencias_set, incertidumbre, mostrar=True, ruta_guardado=None
):
    """
    Grafica los promedios por set de medición (Rango Bajo) centrados en el promedio total en Ω.

    Parámetros:
        eje_x (list[str]): Etiquetas de cada set de medición.
        resistencias_set (list[float]): Promedios de resistencia por set en Ω.
        incertidumbre (list[float]): Incertidumbre expandida por set en Ω.
        mostrar (bool): Si es True muestra la ventana gráfica.
        ruta_guardado (str | None): Ruta opcional para exportar el gráfico a PNG.

    Retorna:
        str | None: Ruta del archivo guardado si ruta_guardado fue especificado; None en caso contrario.
    """
    r_y_array = np.array(resistencias_set, dtype=float)
    r_y_array = r_y_array - r_y_array.mean()

    fig, ax = plt.subplots(figsize=(15, 6))
    ax.errorbar(eje_x, r_y_array, yerr=incertidumbre, fmt="o", capsize=5)
    ax.set_xlabel("Set de Medición")
    ax.set_ylabel("Valor medido - Valor promedio (Ω)")
    ax.set_title("Resultado de Resistencia por set + Incertidumbre")
    ax.grid(True)

    return _finalizar_figura(fig, mostrar, ruta_guardado)


def graficar_en_ppm(
    eje_x, resistencias_set, incertidumbre_ppm, mostrar=True, ruta_guardado=None
):
    """
    Grafica los desvíos por set respecto al promedio expresados en ppm (µΩ/Ω) con su incertidumbre.

    Parámetros:
        eje_x (list[str]): Etiquetas de cada set de medición.
        resistencias_set (list[float]): Promedios de resistencia por set en Ω.
        incertidumbre_ppm (list[float]): Incertidumbre expandida en ppm (µΩ/Ω).
        mostrar (bool): Si es True muestra la ventana gráfica.
        ruta_guardado (str | None): Ruta opcional para exportar el gráfico a PNG.

    Retorna:
        str | None: Ruta del archivo guardado si ruta_guardado fue especificado; None en caso contrario.
    """
    colores_default = plt.rcParams["axes.prop_cycle"].by_key()["color"]
    azul_default = colores_default[0]

    r_y_array = np.array(resistencias_set, dtype=float)
    promedio = float(r_y_array.mean())
    r_y_ppm = diferencia_a_ppm(r_y_array, promedio)

    fig, ax = plt.subplots(figsize=(15, 6))
    ax.errorbar(eje_x, r_y_ppm, yerr=incertidumbre_ppm, fmt="o", capsize=5)
    ax.tick_params(axis="y", colors=azul_default)
    ax.set_xlabel("Set de Medición")
    ax.set_ylabel("Valor medido - Valor promedio (µΩ / Ω)", color=azul_default)
    ax.set_title("Resultado de Medición por set en ppm")
    ax.grid(True)

    return _finalizar_figura(fig, mostrar, ruta_guardado)


def graficar_resultados(resultados, mostrar=True, carpeta_salida=None):
    """
    Genera todos los gráficos correspondientes al modo de análisis (Rango Bajo o Rango Medio).

    Parámetros:
        resultados (dict): Diccionario completo de resultados retornado por ejecutar_analisis.
        mostrar (bool): Si es True muestra los gráficos interactivamente con plt.show().
        carpeta_salida (str | None): Carpeta opcional donde guardar los archivos PNG generados.

    Retorna:
        list[str]: Lista de rutas de imágenes guardadas (vacía si carpeta_salida es None).
    """
    rutas_guardadas = []
    tipo_rango = resultados["configuracion"]["tipo_rango"]
    datos_mea = resultados["datos_mea"]
    temps = resultados["temperaturas"]
    res_corr = resultados["resistencias_corregidas"]
    res_rango = resultados["resultados_rango"]
    inc_res = resultados["incertidumbre_resistencia"]

    ruta_1 = (
        os.path.join(carpeta_salida, "medicion_y_temperatura.png")
        if carpeta_salida
        else None
    )
    if graficar_medicion_y_temperatura(
        datos_mea["eje_mediciones"],
        res_corr["resistencias_corregidas"],
        inc_res["vector_inc_full"],
        temps["temps_rx_c"],
        mostrar=mostrar,
        ruta_guardado=ruta_1,
    ):
        rutas_guardadas.append(ruta_1)

    if tipo_rango == RANGO_BAJO_VALOR:
        ruta_2 = (
            os.path.join(carpeta_salida, "resistencia_por_set_ohm.png")
            if carpeta_salida
            else None
        )
        if graficar_por_set(
            res_rango["eje_sets"],
            res_rango["promedios_set"],
            inc_res["vector_inc_abs_set"],
            mostrar=mostrar,
            ruta_guardado=ruta_2,
        ):
            rutas_guardadas.append(ruta_2)

        ruta_3 = (
            os.path.join(carpeta_salida, "resistencia_por_set_ppm.png")
            if carpeta_salida
            else None
        )
        if graficar_en_ppm(
            res_rango["eje_sets"],
            res_rango["promedios_set"],
            inc_res["vector_inc_ppm_set"],
            mostrar=mostrar,
            ruta_guardado=ruta_3,
        ):
            rutas_guardadas.append(ruta_3)

    elif tipo_rango == RANGO_MEDIO_VALOR:
        ruta_2 = (
            os.path.join(carpeta_salida, "resistencia_por_dia_ohm.png")
            if carpeta_salida
            else None
        )
        if graficar_por_dia(
            res_rango["eje_dias"],
            res_rango["avg_dia_r"],
            inc_res["vector_inc_dia_r"],
            mostrar=mostrar,
            ruta_guardado=ruta_2,
        ):
            rutas_guardadas.append(ruta_2)

    return rutas_guardadas
