"""Cálculo de ratios gamma, corrección térmica, deriva, modos de rango e incertidumbre combinada de Rx."""

from datetime import datetime
import math
import warnings
import numpy as np
import pandas as pd

from .utilidades import abs_a_ppm, ppm_a_abs

RANGO_BAJO_VALOR = 0
RANGO_MEDIO_VALOR = 1

_TABLA_BAJO_RANGO = [
    (1e-6, 10e-6, None, 0.5e-6),
    (100e-6, 1e-3, None, 0.4e-6),
    (1e-3, 10e-3, 5.0e-6, 0.4e-6),
    (10e-3, 100e-3, 0.5e-6, 0.3e-6),
    (100e-3, 1, 0.04e-6, 0.3e-6),
    (1, 10, 0.04e-6, 0.3e-6),
]

_TABLA_1_1 = [
    (0.1, 0.1e-6),
    (1, 0.04e-6),
    (10, 0.04e-6),
    (25, 0.04e-6),
    (100, 0.04e-6),
    (1e3, 0.04e-6),
    (10e3, 0.1e-6),
]

_TABLA_10_1 = [
    (0.1, 1, 0.04e-6),
    (1, 10, 0.04e-6),
    (10, 100, 0.04e-6),
    (100, 1e3, 0.04e-6),
    (1e3, 10e3, 0.04e-6),
    (10e3, 100e3, 0.1e-6),
]

_TABLA_EXTENSOR_RATIO = {
    -6: 2.0e-6,
    -5: 2.0e-6,
    -4: 1.0e-6,
    -3: 0.41e-6,
    -2: 0.31e-6,
    -1: 0.21e-6,
}


def calcular_gammas_y_humedad(datos_mea, gamma_inv=False):
    """
    Calcula los promedios e incertidumbres estándar de gamma (Rx/Rs) y la humedad ambiente promedio.

    Parámetros:
        datos_mea (dict): Diccionario obtenido de cargar_archivo_mea.
        gamma_inv (bool): True si Rx fue conectado en los bornes de Rs en el puente (invierte ratio).

    Retorna:
        dict: Diccionario con gamma_list, u_std_gamma_list, gamma_mean, std_gamma_global,
              std_gamma_global_ppm, humedad_promedio, humedad_str y hum_s_list.
    """
    cantidad_mediciones = datos_mea["cantidad_mediciones"]
    ratios = datos_mea["ratio"]
    hum_list = datos_mea["hum_list"]

    gamma_list = [0.0] * cantidad_mediciones
    u_std_gamma_list = [0.0] * cantidad_mediciones

    for i in range(cantidad_mediciones):
        muestras = ratios[i]
        n_muestras = len(muestras)
        ratio_aux = float(np.mean(muestras))

        if not gamma_inv:
            gamma_list[i] = ratio_aux
            u_std_gamma_list[i] = float(np.std(muestras) / np.sqrt(n_muestras))
        else:
            gamma_list[i] = float(1.0 / ratio_aux)
            divisor = np.sqrt(max(n_muestras - 1, 1))
            u_std_aux = float(np.std(muestras) / divisor)
            u_std_gamma_list[i] = float(u_std_aux / (ratio_aux**2))

    gamma_mean = float(np.mean(gamma_list))
    if cantidad_mediciones > 1:
        std_gamma = float(np.std(gamma_list) / np.sqrt(cantidad_mediciones - 1))
    else:
        std_gamma = 0.0
    std_gamma_ppm = float((std_gamma * 1_000_000.0) / gamma_mean)

    hum_f_list = []
    hum_s_list = []
    for hum in hum_list:
        if hum == "":
            hum_s_list.append("No se ha medido humedad")
        else:
            hum_float = float(hum)
            if hum_float > 30:
                hum_f_list.append(hum_float)
                hum_s_list.append(hum)
            else:
                hum_s_list.append("No se ha medido humedad")

    humedad_promedio = float(np.mean(hum_f_list)) if hum_f_list else float("nan")
    humedad_str = (
        str(round(humedad_promedio, 0))
        if not math.isnan(humedad_promedio)
        else "No medida"
    )

    return {
        "gamma_list": gamma_list,
        "u_std_gamma_list": u_std_gamma_list,
        "gamma_mean": gamma_mean,
        "std_gamma_global": std_gamma,
        "std_gamma_global_ppm": std_gamma_ppm,
        "humedad_promedio": humedad_promedio,
        "humedad_str": humedad_str,
        "hum_s_list": hum_s_list,
    }


def corregir_resistencias_por_temperatura(
    gamma_list, std_gamma_list, temps_rs_c, patron_dict
):
    """
    Corrige cada medición de resistencia por la temperatura del resistor patrón Rs.

    Parámetros:
        gamma_list (list[float]): Lista de ratios promedio Rx/Rs por medición.
        std_gamma_list (list[float]): Desvíos reportados de gamma en ppm por medición.
        temps_rs_c (list[float]): Temperaturas promedio de Rs en °C por medición.
        patron_dict (dict): Parámetros del patrón (R0, alfa, beta, T0).

    Retorna:
        dict: Diccionario con resistencias corregidas en Ω y desvíos muestrales en Ω y str.
    """
    r0 = patron_dict["R0"]
    alfa = patron_dict["alfa"]
    beta = patron_dict["beta"]
    t0 = patron_dict["T0"]

    resistencias_corregidas = []
    desvios_abs = []
    desvios_str = []

    for idx, gamma in enumerate(gamma_list):
        temp = temps_rs_c[idx]
        if np.isnan(temp):
            termino_alfa = 0.0
            termino_beta = 0.0
        else:
            delta_t = temp - t0
            termino_alfa = alfa * delta_t
            termino_beta = beta * (delta_t**2)

        r_corr = float(gamma * r0 * (1.0 + termino_alfa + termino_beta))
        desvio = ppm_a_abs(std_gamma_list[idx], gamma)

        resistencias_corregidas.append(r_corr)
        desvios_abs.append(desvio)
        desvios_str.append(str(round(desvio, 15)))

    return {
        "resistencias_corregidas": resistencias_corregidas,
        "desvios_abs": desvios_abs,
        "desvios_str": desvios_str,
    }


def calcular_deriva_patron(patron_dict, fecha_medicion_str):
    """
    Calcula la deriva acumulada del patrón desde su fecha de calibración hasta el día de medición.

    Parámetros:
        patron_dict (dict): Diccionario con R0, fecha_calibracion y drift_anual_ppm.
        fecha_medicion_str (str): Fecha de inicio de la medición en formato 'dd/mm/aaaa'.

    Retorna:
        dict: Diccionario con dias_transcurridos, fraccion_anual, drift_anual_ohm y drift_rs_ohm.
    """
    fecha_inicio_dt = datetime.strptime(patron_dict["fecha_calibracion"], "%d/%m/%Y")
    fecha_fin_dt = datetime.strptime(fecha_medicion_str, "%d/%m/%Y")

    diferencia_dias = (fecha_fin_dt - fecha_inicio_dt).days
    fraccion_anual = diferencia_dias / 365.0

    rs_anual_drift = ppm_a_abs(patron_dict["drift_anual_ppm"], patron_dict["R0"])
    drift_rs = float(rs_anual_drift * fraccion_anual)

    return {
        "dias_transcurridos": diferencia_dias,
        "fraccion_anual": fraccion_anual,
        "drift_anual_ohm": rs_anual_drift,
        "drift_rs_ohm": drift_rs,
    }


def calcular_std_shunt(lista_ratios, cantidad_grupo=3):
    """
    Agrupa una lista de ratios en bloques consecutivos y calcula el desvío estándar entre promedios.

    Parámetros:
        lista_ratios (list[float]): Lista original de ratios medidos.
        cantidad_grupo (int): Cantidad de elementos por grupo (bloque).

    Retorna:
        tuple[float, int]: Tupla (desvio_estandar_entre_grupos, cantidad_de_grupos).
    """
    if not lista_ratios:
        return 0.0, 0
    if cantidad_grupo <= 0:
        raise ValueError("cantidad_grupo debe ser un entero positivo.")

    promedios_grupo = []
    for i in range(0, len(lista_ratios), cantidad_grupo):
        grupo = lista_ratios[i : i + cantidad_grupo]
        promedios_grupo.append(sum(grupo) / len(grupo))

    cantidad_grupos = len(promedios_grupo)
    ddof = 1 if cantidad_grupos > 1 else 0
    std_shunt = float(np.nanstd(promedios_grupo, ddof=ddof))
    return std_shunt, cantidad_grupos


def calcular_promedios_shunt(lista_valores, cantidad_grupo=3):
    """
    Promedia los valores de una lista en bloques consecutivos de tamaño cantidad_grupo.

    Parámetros:
        lista_valores (list[float]): Lista original de valores numéricos.
        cantidad_grupo (int): Tamaño de cada bloque a promediar.

    Retorna:
        list[float]: Lista con el promedio de cada bloque.
    """
    if not lista_valores:
        return []
    if cantidad_grupo <= 0:
        raise ValueError("cantidad_grupo debe ser un entero positivo.")

    return [
        sum(lista_valores[i : i + cantidad_grupo])
        / len(lista_valores[i : i + cantidad_grupo])
        for i in range(0, len(lista_valores), cantidad_grupo)
    ]


def procesar_rango_bajo(gamma_list, resistencias_corregidas, cantidad_grupo=3):
    """
    Procesa los promedios y la dispersión por sets de mediciones para el modo Rango Bajo.

    Parámetros:
        gamma_list (list[float]): Lista de ratios por medición.
        resistencias_corregidas (list[float]): Lista de resistencias corregidas en Ω.
        cantidad_grupo (int): Cantidad de mediciones por set (por defecto 3).

    Retorna:
        dict: Promedio total de resistencia, promedio total de gamma, std_desv_gamma,
              cantidad_sets, eje_sets y promedios por set.
    """
    avg_total_r = float(np.nanmean(resistencias_corregidas))
    avg_total_g = float(np.nanmean(gamma_list))

    std_desv_gamma, cantidad_sets = calcular_std_shunt(gamma_list, cantidad_grupo)
    promedios_set = calcular_promedios_shunt(resistencias_corregidas, cantidad_grupo)
    eje_sets = [f"{i + 1}" for i in range(cantidad_sets)]

    return {
        "avg_total_r": avg_total_r,
        "avg_total_g": avg_total_g,
        "std_desv_gamma": std_desv_gamma,
        "cantidad_sets": cantidad_sets,
        "eje_sets": eje_sets,
        "promedios_set": promedios_set,
    }


def procesar_rango_medio(
    eje_mediciones, gamma_list, resistencias_corregidas, fechas_inicio
):
    """
    Agrupa las mediciones por día de inicio y calcula promedios y desvíos diarios (modo Rango Medio).

    Parámetros:
        eje_mediciones (list[str]): Etiquetas de cada medición.
        gamma_list (list[float]): Lista de ratios por medición.
        resistencias_corregidas (list[float]): Lista de resistencias corregidas en Ω.
        fechas_inicio (list[str]): Fechas de inicio de cada medición ('dd/mm/aaaa').

    Retorna:
        dict: Promedios diarios, desvíos diarios, promedios totales, std entre días y DataFrame resumen.
    """
    df_g = pd.DataFrame(
        {
            "Medición": eje_mediciones,
            "Relación Rx/Rs [Ω/Ω]": gamma_list,
            "Fecha de inicio": fechas_inicio,
        }
    )
    df_r = pd.DataFrame(
        {
            "Medición": eje_mediciones,
            "Resistencia Media [Ω]": resistencias_corregidas,
            "Fecha de inicio": fechas_inicio,
        }
    )

    fechas_unicas = list(df_r["Fecha de inicio"].unique())
    cantidad_dias = len(fechas_unicas)

    grupos_g = [[] for _ in range(cantidad_dias)]
    grupos_r = [[] for _ in range(cantidad_dias)]

    for i in range(len(eje_mediciones)):
        fecha = fechas_inicio[i]
        idx_dia = fechas_unicas.index(fecha)
        grupos_g[idx_dia].append(float(df_g.iloc[i]["Relación Rx/Rs [Ω/Ω]"]))
        grupos_r[idx_dia].append(float(df_r.iloc[i]["Resistencia Media [Ω]"]))

    avg_dia_g = []
    avg_dia_r = []
    std_dia_g = []
    std_dia_r = []

    for i in range(cantidad_dias):
        avg_dia_g.append(float(np.mean(grupos_g[i])))
        avg_dia_r.append(float(np.mean(grupos_r[i])))
        ddof = 1 if len(grupos_g[i]) > 1 else 0
        std_dia_g.append(float(np.std(grupos_g[i], ddof=ddof)))
        std_dia_r.append(float(np.std(grupos_r[i], ddof=ddof)))

    avg_total_g = float(np.mean(avg_dia_g))
    avg_total_r = float(np.mean(avg_dia_r))

    ddof_dias = 1 if cantidad_dias > 1 else 0
    std_desv_gamma = float(np.std(avg_dia_g, ddof=ddof_dias))
    std_desv_resis = float(np.std(avg_dia_r, ddof=ddof_dias))

    df_promedios_dia = pd.DataFrame(
        {
            "Resistencia promedio por dia [Ω]": avg_dia_r,
            "Desvío Estándar Muestral": std_dia_r,
            "Fecha de inicio": fechas_unicas,
        }
    )

    return {
        "fechas_unicas": fechas_unicas,
        "cantidad_dias": cantidad_dias,
        "eje_dias": [f"{i + 1}" for i in range(cantidad_dias)],
        "avg_dia_g": avg_dia_g,
        "avg_dia_r": avg_dia_r,
        "std_dia_g": std_dia_g,
        "std_dia_r": std_dia_r,
        "avg_total_g": avg_total_g,
        "avg_total_r": avg_total_r,
        "std_desv_gamma": std_desv_gamma,
        "std_desv_resis": std_desv_resis,
        "df_promedios_dia": df_promedios_dia,
    }


def _buscar_en_rango(valor, tabla):
    """
    Busca la primera fila de una tabla de especificaciones donde valor esté entre límite inferior y superior.

    Parámetros:
        valor (float): Valor de resistencia de referencia en Ω.
        tabla (list[tuple]): Lista de tuplas (lim_inf, lim_sup, ...).

    Retorna:
        tuple | None: Fila coincidente o None si está fuera de rango.
    """
    for fila in tabla:
        if fila[0] <= valor <= fila[1]:
            return fila
    return None


def _valor_patron_mas_cercano(valor, tabla):
    """
    Encuentra la entrada de tabla 1:1 logarítmicamente más cercana al valor de referencia.

    Parámetros:
        valor (float): Valor de resistencia en Ω.
        tabla (list[tuple]): Lista de tuplas (valor_nominal, exactitud).

    Retorna:
        tuple: Fila de la tabla más cercana en escala logarítmica.
    """
    return min(tabla, key=lambda fila: abs(math.log10(valor) - math.log10(fila[0])))


def _accuracy_mas_conservadora(tabla, columna_idx):
    """
    Obtiene el mayor valor de exactitud (peor caso) de una columna en una tabla dada.

    Parámetros:
        tabla (list[tuple]): Tabla de especificaciones.
        columna_idx (int): Índice de la columna de exactitud.

    Retorna:
        float: Máxima exactitud encontrada ignorando valores None.
    """
    return max(fila[columna_idx] for fila in tabla if fila[columna_idx] is not None)


def _accuracy_maxima_global():
    """
    Determina el peor caso de exactitud sin extensor considerando todas las tablas del MI6010.

    Parámetros:
        Sin parámetros.

    Retorna:
        float: Máxima exactitud de las tablas de página 1.
    """
    valores = []
    for fila in _TABLA_BAJO_RANGO:
        valores += [v for v in (fila[2], fila[3]) if v is not None]
    valores += [fila[1] for fila in _TABLA_1_1]
    valores += [fila[2] for fila in _TABLA_10_1]
    return max(valores)


def _accuracy_maxima_extensor():
    """
    Determina el peor caso de exactitud cuando se utiliza el extensor 6011D/300.

    Parámetros:
        Sin parámetros.

    Retorna:
        float: Máxima exactitud de las tablas del extensor.
    """
    valores = list(_TABLA_EXTENSOR_RATIO.values())
    valores += [fila[3] for fila in _TABLA_BAJO_RANGO]
    return max(valores)


def _accuracy_bajo_rango(r_ref, usar_extensor):
    """
    Obtiene la exactitud del puente MI6010 en la tabla de bajo rango (< 0.1 Ω).

    Parámetros:
        r_ref (float): Resistencia de referencia min(Rx, Rs) en Ω.
        usar_extensor (bool): Indica si se utilizó el extensor de rango 6011D/300.

    Retorna:
        float: Exactitud relativa especificada por el fabricante (k=2).
    """
    columna_idx = 3 if usar_extensor else 2
    fila = _buscar_en_rango(r_ref, _TABLA_BAJO_RANGO)
    if fila is None:
        accuracy = _accuracy_mas_conservadora(_TABLA_BAJO_RANGO, columna_idx)
        warnings.warn(
            f"R_ref={r_ref:g} Ohm fuera de los rangos de bajo-rango del fabricante; "
            f"se usa el accuracy más conservador de la tabla ({accuracy:g})."
        )
        return accuracy

    accuracy = fila[columna_idx]
    if accuracy is None:
        accuracy = _accuracy_mas_conservadora(_TABLA_BAJO_RANGO, columna_idx)
        warnings.warn(
            f"No hay especificación de exactitud (sin extensor) para R_ref={r_ref:g} Ohm; "
            f"se usa el accuracy más conservador de la tabla ({accuracy:g})."
        )
    return accuracy


def _accuracy_tablas_ratio(r_ref, categoria):
    """
    Obtiene la exactitud del puente MI6010 sin extensor en las tablas 1:1 o 10:1.

    Parámetros:
        r_ref (float): Resistencia de referencia min(Rx, Rs) en Ω.
        categoria (float): Categoría nominal de relación (1, 10 o 0.1).

    Retorna:
        float: Exactitud relativa especificada por el fabricante (k=2).
    """
    if categoria == 1:
        return _valor_patron_mas_cercano(r_ref, _TABLA_1_1)[1]

    fila = _buscar_en_rango(r_ref, _TABLA_10_1)
    if fila is None:
        accuracy = _accuracy_mas_conservadora(_TABLA_10_1, 2)
        warnings.warn(
            f"R_ref={r_ref:g} Ohm fuera de los rangos de la tabla 10:1 del fabricante; "
            f"se usa el accuracy más conservador ({accuracy:g})."
        )
        return accuracy
    return fila[2]


def _decada_extensor(ratio_prom, tolerancia=0.25):
    """
    Determina la década k (10^k:1, k=-6..-1) correspondiente a un ratio medido con extensor.

    Parámetros:
        ratio_prom (float): Relación promedio Rx/Rs.
        tolerancia (float): Tolerancia relativa respecto a 10^k (por defecto 0.25).

    Retorna:
        int | None: Exponente k si coincide dentro de la tolerancia; None en caso contrario.
    """
    k = round(math.log10(ratio_prom))
    if k in _TABLA_EXTENSOR_RATIO and abs(ratio_prom - 10**k) <= tolerancia * (10**k):
        return k
    return None


def _accuracy_con_extensor(rx, ratio_prom):
    """
    Obtiene la exactitud del sistema MI6010 + extensor 6011D/300 según la década del ratio.

    Parámetros:
        rx (float): Resistencia medida Rx en Ω.
        ratio_prom (float): Relación promedio Rx/Rs.

    Retorna:
        float: Exactitud relativa especificada por el fabricante (k=2).
    """
    k = _decada_extensor(ratio_prom)
    if k is None:
        accuracy = _accuracy_maxima_extensor()
        warnings.warn(
            f"Con extensor, ratio_prom={ratio_prom:g} no corresponde a ninguna relación "
            f"10^-k:1 (k=1..6) del datasheet; se usa el peor caso del extensor ({accuracy:g})."
        )
        return accuracy

    return _TABLA_EXTENSOR_RATIO[k]


def ub_mi6010(rx, ratio_prom, usar_extensor=False):
    """
    Calcula la incertidumbre estándar Tipo B (k=1) de la relación r=Rx/Rs medida con MI6010.

    Parámetros:
        rx (float): Valor estimado del mesurando Rx en Ω.
        ratio_prom (float): Relación promedio medida Rx/Rs.
        usar_extensor (bool): True si se utilizó el extensor de rango 6011D/300.

    Retorna:
        float: Incertidumbre estándar Tipo B de la relación en [Ω/Ω].
    """
    if rx <= 0:
        raise ValueError("Rx debe ser mayor a 0")
    if ratio_prom <= 0:
        raise ValueError("ratio_prom debe ser mayor a 0")

    usar_extensor = bool(usar_extensor)
    k_fabricante = 2.0

    if usar_extensor:
        accuracy = _accuracy_con_extensor(rx, ratio_prom)
        return float((accuracy * ratio_prom) / k_fabricante)

    tolerancia = 0.25
    categoria = None
    for nominal in (1, 10, 0.1):
        if abs(ratio_prom - nominal) <= tolerancia * nominal:
            categoria = nominal
            break

    if categoria is None:
        return float((_accuracy_maxima_global() * ratio_prom) / k_fabricante)

    r_ref = min(rx, rx / ratio_prom)
    if r_ref < 0.1:
        accuracy = _accuracy_bajo_rango(r_ref, False)
    else:
        accuracy = _accuracy_tablas_ratio(r_ref, categoria)

    return float((accuracy * ratio_prom) / k_fabricante)


def calcular_incertidumbre_resistencia(
    tipo_rango,
    cantidad_mediciones,
    patron_dict,
    res_gammas,
    res_rango,
    res_deriva,
    usar_extensor=False,
    k=2.0,
):
    """
    Calcula las componentes y la incertidumbre expandida combinada de Rx según el modelo del puente.

    Parámetros:
        tipo_rango (int): Modo de análisis (0: Rango Bajo, 1: Rango Medio).
        cantidad_mediciones (int): Cantidad total de mediciones válidas.
        patron_dict (dict): Parámetros del patrón seleccionado.
        res_gammas (dict): Resultados de gamma_mean y listas de gammas.
        res_rango (dict): Resultados estadísticos de procesar_rango_bajo o procesar_rango_medio.
        res_deriva (dict): Resultados de calcular_deriva_patron.
        usar_extensor (bool): Indica si se utilizó el extensor 6011D/300.
        k (float): Factor de cobertura (por defecto 2.0).

    Retorna:
        dict: Incertidumbres parciales (u1, u2, u3), Uc_Rx en Ω y ppm, y vectores para graficar.
    """
    if cantidad_mediciones == 1:
        f_std = 1.0
    elif tipo_rango == RANGO_BAJO_VALOR:
        f_std = float(1.0 / np.sqrt(cantidad_mediciones))
    else:
        f_std = float(1.0 / np.sqrt(res_rango["cantidad_dias"]))

    rs_r0 = patron_dict["R0"]
    rs_un_ppm = patron_dict["unc_ppm"]
    gamma_mean = res_gammas["gamma_mean"]
    avg_total_r = res_rango["avg_total_r"]
    avg_total_g = res_rango["avg_total_g"]
    std_desv_gamma = res_rango["std_desv_gamma"]
    drift_rs = res_deriva["drift_rs_ohm"]

    c_gamma = rs_r0
    ua_gamma = std_desv_gamma * f_std
    ub_gamma = ub_mi6010(avg_total_r, avg_total_g, usar_extensor)
    u_gamma = float(np.sqrt(ua_gamma**2 + ub_gamma**2))

    c_rs = gamma_mean
    f_rs = 0.5
    ub_rs = ppm_a_abs(rs_un_ppm, rs_r0) * f_rs

    c_drift = gamma_mean
    f_drift = 1.0 / float(np.sqrt(3.0))
    u_drift = drift_rs * f_drift

    u1 = float(c_gamma * u_gamma)
    u2 = float(c_rs * ub_rs)
    u3 = float(c_drift * u_drift)

    uc_rx = float(k * np.sqrt(u1**2 + u2**2 + u3**2))

    u1_ppm = abs_a_ppm(u1, avg_total_r)
    u2_ppm = abs_a_ppm(u2, avg_total_r)
    u3_ppm = abs_a_ppm(u3, avg_total_r)
    uc_rx_ppm = abs_a_ppm(uc_rx, avg_total_r)

    vector_inc_full = [uc_rx] * cantidad_mediciones
    vector_inc_full_ppm = [uc_rx_ppm] * cantidad_mediciones

    resultado = {
        "k": k,
        "f_std": f_std,
        "ua_gamma": ua_gamma,
        "ub_gamma": ub_gamma,
        "u_gamma": u_gamma,
        "ub_rs": ub_rs,
        "u_drift": u_drift,
        "u1": u1,
        "u2": u2,
        "u3": u3,
        "u1_ppm": u1_ppm,
        "u2_ppm": u2_ppm,
        "u3_ppm": u3_ppm,
        "uc_rx": uc_rx,
        "uc_rx_ppm": uc_rx_ppm,
        "vector_inc_full": vector_inc_full,
        "vector_inc_full_ppm": vector_inc_full_ppm,
    }

    if tipo_rango == RANGO_BAJO_VALOR:
        n_sets = res_rango["cantidad_sets"]
        resultado["vector_inc_abs_set"] = [uc_rx] * n_sets
        resultado["vector_inc_ppm_set"] = [uc_rx_ppm] * n_sets
    else:
        n_dias = res_rango["cantidad_dias"]
        resultado["vector_inc_dia_r"] = [uc_rx] * n_dias

    return resultado
