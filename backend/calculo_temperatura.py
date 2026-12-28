"""Cálculo de temperatura (PT100 Callendar-Van Dusen y Rosemount ITS-90) e incertidumbres térmicas."""

import numpy as np

from .utilidades import resolver_cuadratica

_COEF_D_ITS90 = [
    439.932854,
    472.41802,
    37.684494,
    7.472018,
    2.920828,
    0.005184,
    -0.963864,
    -0.188732,
    0.191203,
    0.049025,
]
_DERIV_D_ITS90 = np.polynomial.polynomial.polyder(_COEF_D_ITS90)

_R3_CERT_DEFAULT = 25.535265
_A_CERT_DEFAULT = -3.124149312e-4
_U_R3_CERT_DEFAULT = 0.000052  # Ω, expandida k=2

_T_CERT = [0.0, 10.0, 29.7646]
_U_CERT_MK = [0.08, 0.32, 0.88]  # U(k=2) del certificado en mK


def calcular_its90(valor_r, r3, a, b=0.0):
    """
    Convierte la resistencia medida de una sonda SPRT Rosemount a temperatura en °C según ITS-90.

    Parámetros:
        valor_r (float): Resistencia medida de la sonda en ohmios.
        r3 (float): Resistencia calibrada en el punto triple del agua (R3) en ohmios.
        a (float): Coeficiente de desviación lineal 'a' de la calibración ITS-90.
        b (float): Coeficiente de desviación cuadrático 'b' (por defecto 0.0).

    Retorna:
        float: Temperatura calculada en grados Celsius (°C).
    """
    w = valor_r / r3
    wr = w - a * (w - 1.0) - b * ((w - 1.0) ** 2)

    t90 = 0.0
    for idx, coef in enumerate(_COEF_D_ITS90):
        t90 += coef * (((wr - 2.64) / 1.64) ** idx)

    return float(t90)


def convertir_a_celsius(valores_ohm, sensor_dict):
    """
    Convierte una lista de resistencias de sonda (Ω) a temperatura promedio en grados Celsius.

    Parámetros:
        valores_ohm (list[float]): Lista de lecturas de resistencia de la sonda en ohmios.
        sensor_dict (dict): Diccionario con el tipo ('PT100' o 'ROSEMOUNT') y coeficientes del sensor.

    Retorna:
        float: Temperatura promedio en °C (o NaN si no hay lecturas válidas).
    """
    if not valores_ohm:
        return float("nan")

    temps_c = []
    tipo = sensor_dict["Tipo"]

    if tipo == "PT100":
        r0 = sensor_dict["R0"]
        alfa = sensor_dict["alfa"]
        beta = sensor_dict["beta"]

        for val in valores_ohm:
            c = r0 - abs(val)
            b = r0 * alfa
            a = r0 * beta
            t1, t2 = resolver_cuadratica(a, b, c)
            if 0 < t2 < 35:
                temps_c.append(t2)
            elif 0 < t1 < 35:
                temps_c.append(t1)

    elif tipo == "ROSEMOUNT":
        r_final = sensor_dict["R_Final"]
        a = sensor_dict["a"]
        for val in valores_ohm:
            temps_c.append(calcular_its90(val, r_final, a))

    else:
        raise ValueError(f"Tipo de sensor no soportado: {tipo}")

    if not temps_c:
        return float("nan")

    return float(np.mean(temps_c))


def obtener_temperatura_en_rango(
    inicio_num, fin_num, df_temp, valores_sensor_ohm, sensor_dict
):
    """
    Filtra las lecturas de temperatura dentro de una ventana temporal y calcula su promedio en °C y Ω.

    Parámetros:
        inicio_num (int): Marca temporal de inicio en formato AAAAMMDDhhmmss.
        fin_num (int): Marca temporal de finalización en formato AAAAMMDDhhmmss.
        df_temp (pd.DataFrame): DataFrame del archivo .dat con columna 'Time T'.
        valores_sensor_ohm (list[float]): Lecturas en ohmios de la columna seleccionada del .dat.
        sensor_dict (dict): Diccionario de calibración de la sonda seleccionada.

    Retorna:
        tuple[float, float]: Tupla (temperatura_promedio_celsius, temperatura_promedio_ohms).
    """
    tiempos = df_temp["Time T"].to_numpy()
    mascara = (tiempos >= inicio_num) & (tiempos <= fin_num)
    valores_en_rango = np.asarray(valores_sensor_ohm, dtype=float)[mascara].tolist()

    if not valores_en_rango:
        return float("nan"), float("nan")

    temp_ohm = float(np.mean(valores_en_rango))
    temp_celsius = convertir_a_celsius(valores_en_rango, sensor_dict)
    return temp_celsius, temp_ohm


def calcular_temperaturas_mediciones(
    datos_mea,
    df_temp,
    sensor_rs_dict,
    columna_rs,
    sensor_rx_dict,
    columna_rx,
):
    """
    Calcula las temperaturas promedio por medición y globales (en °C y Ω) para el patrón y el mesurando.

    Parámetros:
        datos_mea (dict): Diccionario con fechas de inicio y fin de cada medición del .mea.
        df_temp (pd.DataFrame): DataFrame del archivo .dat con mediciones de temperatura.
        sensor_rs_dict (dict): Diccionario del sensor asignado al resistor patrón (Rs).
        columna_rs (int): Columna del .dat para Rs (1 para Mean S1, 2 para Mean S2).
        sensor_rx_dict (dict): Diccionario del sensor asignado al mesurando (Rx).
        columna_rx (int): Columna del .dat para Rx (1 para Mean S1, 2 para Mean S2).

    Retorna:
        dict: Diccionario con series por medición, promedios globales, desvíos e incertidumbres Tipo A.
    """
    mapa_columnas = {1: "Mean S1", 2: "Mean S2"}
    if columna_rs not in mapa_columnas or columna_rx not in mapa_columnas:
        raise ValueError("La columna del .dat debe ser 1 o 2.")

    val_sensor_rs = df_temp[mapa_columnas[columna_rs]].astype(float).tolist()
    val_sensor_rx = df_temp[mapa_columnas[columna_rx]].astype(float).tolist()

    cantidad_mediciones = datos_mea["cantidad_mediciones"]
    start_nums = datos_mea["start_date_num_list"]
    stop_nums = datos_mea["stop_date_num_list"]

    temps_rs_c = []
    temps_rs_ohm = []
    temps_rx_c = []
    temps_rx_ohm = []

    for idx in range(cantidad_mediciones):
        t_rs_c, t_rs_o = obtener_temperatura_en_rango(
            start_nums[idx], stop_nums[idx], df_temp, val_sensor_rs, sensor_rs_dict
        )
        t_rx_c, t_rx_o = obtener_temperatura_en_rango(
            start_nums[idx], stop_nums[idx], df_temp, val_sensor_rx, sensor_rx_dict
        )

        temps_rs_c.append(0.0 if np.isnan(t_rs_c) else round(t_rs_c, 5))
        temps_rs_ohm.append(t_rs_o if np.isnan(t_rs_o) else round(t_rs_o, 5))
        temps_rx_c.append(0.0 if np.isnan(t_rx_c) else round(t_rx_c, 5))
        temps_rx_ohm.append(t_rx_o if np.isnan(t_rx_o) else round(t_rx_o, 5))

    temp_avg_rs = float(np.nanmean(temps_rs_c))
    temp_avg_rx = float(np.nanmean(temps_rx_c))
    temp_avg_rs_ohm = float(np.nanmean(val_sensor_rs))
    temp_avg_rx_ohm = float(np.nanmean(val_sensor_rx))

    ddof_rs = 1 if len([x for x in temps_rs_ohm if not np.isnan(x)]) > 1 else 0
    ddof_rx = 1 if len([x for x in temps_rx_ohm if not np.isnan(x)]) > 1 else 0

    std_temp_rs_ohm = float(np.nanstd(temps_rs_ohm, ddof=ddof_rs))
    std_temp_rx_ohm = float(np.nanstd(temps_rx_ohm, ddof=ddof_rx))
    std_temp_rs_c = float(np.nanstd(temps_rs_c, ddof=ddof_rs))
    std_temp_rx_c = float(np.nanstd(temps_rx_c, ddof=ddof_rx))

    ua_temp_rs_ohm = float(std_temp_rs_ohm / np.sqrt(cantidad_mediciones))
    ua_temp_rx_ohm = float(std_temp_rx_ohm / np.sqrt(cantidad_mediciones))

    return {
        "val_sensor_rs": val_sensor_rs,
        "val_sensor_rx": val_sensor_rx,
        "temps_rs_c": temps_rs_c,
        "temps_rs_ohm": temps_rs_ohm,
        "temps_rx_c": temps_rx_c,
        "temps_rx_ohm": temps_rx_ohm,
        "temps_rs_str": [str(x) for x in temps_rs_c],
        "temps_rx_str": [str(x) for x in temps_rx_c],
        "temp_avg_rs": temp_avg_rs,
        "temp_avg_rx": temp_avg_rx,
        "temp_avg_rs_ohm": temp_avg_rs_ohm,
        "temp_avg_rx_ohm": temp_avg_rx_ohm,
        "std_temp_rs_ohm": std_temp_rs_ohm,
        "std_temp_rx_ohm": std_temp_rx_ohm,
        "std_temp_rs_c": std_temp_rs_c,
        "std_temp_rx_c": std_temp_rx_c,
        "ua_temp_rs_ohm": ua_temp_rs_ohm,
        "ua_temp_rx_ohm": ua_temp_rx_ohm,
    }


def incertidumbre_b_multimetro(modelo_dmm, lectura_ohm):
    """
    Calcula la incertidumbre estándar Tipo B (Ω) de un multímetro en el rango de 100 Ω.

    Parámetros:
        modelo_dmm (str): Identificador del multímetro ('HP34401A', 'HP34420A' o 'HP3458A').
        lectura_ohm (float): Lectura promedio de resistencia de la sonda en ohmios.

    Retorna:
        float: Incertidumbre estándar Tipo B del multímetro en ohmios.
    """
    rango = 100.0
    f_rec = 1.0 / np.sqrt(3.0)
    lectura = abs(float(lectura_ohm))

    if modelo_dmm == "HP34401A":
        ub_dmm = ((0.0001 * lectura) + (0.00004 * rango)) * f_rec
    elif modelo_dmm == "HP34420A":
        ub_dmm = ((0.00006 * lectura / 100.0) + (0.000002 * rango)) * f_rec
    elif modelo_dmm == "HP3458A":
        ub_dmm = ((12.0 * lectura * 1e-6) + (5.0 * rango * 1e-6)) * f_rec
    else:
        raise ValueError(
            f"Modelo de multímetro no soportado: '{modelo_dmm}'. Use HP34401A, HP34420A o HP3458A."
        )

    return float(ub_dmm)


def incertidumbre_calibracion_its90(t_celsius):
    """
    Interpola la incertidumbre estándar (°C) del certificado de calibración de la sonda Rosemount.

    Parámetros:
        t_celsius (float): Temperatura calculada en grados Celsius.

    Retorna:
        float: Incertidumbre estándar de calibración en °C.
    """
    return float(np.interp(t_celsius, _T_CERT, _U_CERT_MK) * 1e-3 / 2.0)


def incertidumbre_combinada_its90(
    lecturas_ohm,
    u_b_r,
    r3=_R3_CERT_DEFAULT,
    a=_A_CERT_DEFAULT,
    u_r3=_U_R3_CERT_DEFAULT / 2.0,
):
    """
    Calcula la incertidumbre estándar combinada (°C) para una sonda Rosemount bajo ITS-90.

    Parámetros:
        lecturas_ohm (list[float]): Lista de mediciones promedio de resistencia de la sonda (Ω).
        u_b_r (float): Incertidumbre estándar Tipo B de la medición de resistencia (Ω).
        r3 (float): Resistencia en el punto triple del agua R3 (Ω).
        a (float): Coeficiente 'a' de calibración ITS-90.
        u_r3 (float): Incertidumbre estándar de R3 (Ω).

    Retorna:
        dict: Diccionario con temperatura, u_c (°C) y desglose de contribuciones en °C.
    """
    r = np.asarray([x for x in lecturas_ohm if not np.isnan(x)], dtype=float)
    n = r.size
    if n < 2:
        raise ValueError("Se necesitan al menos 2 lecturas válidas para estimar la tipo A.")

    r_prom = float(r.mean())
    u_a_r = float(r.std(ddof=1) / np.sqrt(n))

    w = r_prom / r3
    if not (1.0 - 1e-9 <= w <= 1.118020 + 1e-4):
        raise ValueError(f"W={w:.6f} fuera del rango del certificado (0,01–29,7646 °C)")

    wr = w - a * (w - 1.0)
    x = (wr - 2.64) / 1.64
    t = float(np.polynomial.polynomial.polyval(x, _COEF_D_ITS90))
    dt_dwr = float(np.polynomial.polynomial.polyval(x, _DERIV_D_ITS90) / 1.64)

    c_r = dt_dwr * (1.0 - a) / r3
    c_r3 = -dt_dwr * (1.0 - a) * r_prom / (r3**2)

    u_tipo_a = abs(c_r * u_a_r)
    u_tipo_b = abs(c_r * u_b_r)
    u_ref_r3 = abs(c_r3 * u_r3)
    u_cert = incertidumbre_calibracion_its90(t)

    u_c = float(np.sqrt(u_tipo_a**2 + u_tipo_b**2 + u_ref_r3**2 + u_cert**2))
    return {
        "temp_c": t,
        "u_c": u_c,
        "contribuciones": {
            "Tipo A (repetibilidad)": u_tipo_a,
            "Tipo B (multímetro)": u_tipo_b,
            "Incertidumbre R3": u_ref_r3,
            "Calibración sensor": u_cert,
        },
    }


def calcular_incertidumbre_temperatura(
    lecturas_ohm,
    temp_promedio_ohm,
    u_a_ohm,
    sensor_dict,
    modelo_dmm,
    k=2.0,
    u_extra_c=0.0,
):
    """
    Calcula la incertidumbre combinada y expandida (°C) de temperatura para sondas PT100 o Rosemount.

    Parámetros:
        lecturas_ohm (list[float]): Resistencias promedio de la sonda por medición (Ω).
        temp_promedio_ohm (float): Resistencia promedio total de la sonda (Ω).
        u_a_ohm (float): Incertidumbre estándar Tipo A en ohmios.
        sensor_dict (dict): Diccionario de parámetros del sensor seleccionado.
        modelo_dmm (str): Modelo del multímetro utilizado para la sonda.
        k (float): Factor de cobertura (por defecto 2.0).
        u_extra_c (float): Incertidumbre estándar adicional en °C (autocalentamiento, baño, etc.).

    Retorna:
        dict: Diccionario con temperatura (°C), u_c (°C), U_expandida (°C) y contribuciones.
    """
    ub_dmm = incertidumbre_b_multimetro(modelo_dmm, temp_promedio_ohm)
    tipo = sensor_dict["Tipo"]

    if tipo == "ROSEMOUNT":
        r3 = sensor_dict.get("R_Final", _R3_CERT_DEFAULT)
        a = sensor_dict.get("a", _A_CERT_DEFAULT)
        res_its90 = incertidumbre_combinada_its90(lecturas_ohm, u_b_r=ub_dmm, r3=r3, a=a)
        u_c = res_its90["u_c"]
        return {
            "tipo_sensor": tipo,
            "temp_c": res_its90["temp_c"],
            "u_c": u_c,
            "U_expandida": float(k * u_c),
            "u_b_dmm": ub_dmm,
            "contribuciones": res_its90["contribuciones"],
        }

    if tipo == "PT100":
        u_cal_ohm = sensor_dict["Unc_ppm"]
        k_cal = 2.0

        r = abs(float(temp_promedio_ohm))
        r0 = sensor_dict["R0"]
        alfa = sensor_dict["alfa"]
        beta = sensor_dict["beta"]

        radicando = alfa**2 - 4.0 * beta * (1.0 - r / r0)
        if radicando < 0:
            raise ValueError("R fuera del dominio del modelo Callendar-Van Dusen")

        temp_c = float((-alfa + np.sqrt(radicando)) / (2.0 * beta))
        c_r = float(1.0 / (r0 * (alfa + 2.0 * beta * temp_c)))

        contribuciones = {
            "Tipo A (repetibilidad)": abs(c_r * u_a_ohm),
            "Tipo B (multímetro)": abs(c_r * ub_dmm),
            "Calibración sensor": abs(c_r * (u_cal_ohm / k_cal)),
            "Otras (°C)": float(u_extra_c),
        }

        u_c = float(np.sqrt(sum(v**2 for v in contribuciones.values())))
        return {
            "tipo_sensor": tipo,
            "temp_c": temp_c,
            "u_c": u_c,
            "U_expandida": float(k * u_c),
            "u_b_dmm": ub_dmm,
            "contribuciones": contribuciones,
        }

    raise ValueError(f"Tipo de sensor no soportado: {tipo}")
