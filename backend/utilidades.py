"""Funciones utilitarias matemáticas, de fechas, conversiones de unidades y redondeo."""

import cmath
import math
import numpy as np


def contar_valores_distintos(lista):
    """
    Cuenta la cantidad de valores únicos presentes en una lista.

    Parámetros:
        lista (list): Lista de valores numéricos o de texto.

    Retorna:
        int: Cantidad de elementos distintos encontrados en la lista.
    """
    valores_distintos = set(lista)
    return len(valores_distintos)


def resolver_cuadratica(a, b, c):
    """
    Resuelve la ecuación cuadrática a*x^2 + b*x + c = 0 devolviendo raíces reales.

    Parámetros:
        a (float): Coeficiente cuadrático.
        b (float): Coeficiente lineal.
        c (float): Término independiente.

    Retorna:
        tuple[float, float]: Tupla (raiz_1, raiz_2); devuelve NaN si la raíz es compleja.
    """
    discriminante = cmath.sqrt(b**2 - 4 * a * c)

    raiz_1 = (-b + discriminante) / (2 * a)
    raiz_2 = (-b - discriminante) / (2 * a)

    raiz_1 = raiz_1.real if abs(raiz_1.imag) < 1e-10 else float("nan")
    raiz_2 = raiz_2.real if abs(raiz_2.imag) < 1e-10 else float("nan")

    return float(raiz_1), float(raiz_2)


def parsear_fecha_hora(fecha_hora_str):
    """
    Convierte una cadena con fecha y hora ('dd/mm/aaaa hh:mm:ss') a sus componentes y entero ordenable.

    Parámetros:
        fecha_hora_str (str): Cadena de texto con fecha y hora separadas por espacio.

    Retorna:
        tuple[str, int, str]: Tupla (fecha_str, fecha_num_aaaammddhhmmss, hora_str).
    """
    partes = fecha_hora_str.split()
    fecha = partes[0]
    hora = partes[1]

    dia, mes, anio = fecha.split("/")
    hh, mm, ss = hora.split(":")

    if int(dia) < 10 and len(dia) == 1:
        dia = "0" + dia
    if int(mes) < 10 and len(mes) == 1:
        mes = "0" + mes

    fecha_num = int(anio + mes + dia + hh + mm + ss)
    return fecha, fecha_num, hora


def parsear_fecha_con_hora(fecha_hora_str, hora):
    """
    Combina la fecha de una cadena ('dd/mm/aaaa ...') con una hora dada en formato 'hh:mm:ss'.

    Parámetros:
        fecha_hora_str (str): Cadena de texto que inicia con la fecha 'dd/mm/aaaa'.
        hora (str): Hora en formato 'hh:mm:ss'.

    Retorna:
        tuple[str, int, str]: Tupla (fecha_str, fecha_num_aaaammddhhmmss, hora_str).
    """
    fecha = fecha_hora_str.split()[0]
    dia, mes, anio = fecha.split("/")
    hh, mm, ss = hora.split(":")

    if int(dia) < 10 and len(dia) == 1:
        dia = "0" + dia
    if int(mes) < 10 and len(mes) == 1:
        mes = "0" + mes

    fecha_num = int(anio + mes + dia + hh + mm + ss)
    return fecha, fecha_num, hora


def validar_texto_numeros(texto):
    """
    Valida si un texto representa un entero único o una lista de enteros separados por coma.

    Parámetros:
        texto (str): Cadena de entrada a validar.

    Retorna:
        tuple[int | list[int] | None, int]: Valor o lista de enteros válidos y la cantidad encontrada.
    """
    texto_limpio = texto.strip()
    if texto_limpio.isdigit():
        return int(texto_limpio), 1

    numeros = texto_limpio.split(",")
    numeros_validos = [num.strip() for num in numeros if num.strip().isdigit()]

    if numeros_validos:
        return [int(num) for num in numeros_validos], len(numeros_validos)

    return None, 0


def pitagoras(ua, cb, ub, cc, uc, k):
    """
    Calcula la incertidumbre expandida combinada por suma en cuadratura.

    Parámetros:
        ua (float): Primera contribución de incertidumbre (coeficiente unitario).
        cb (float): Coeficiente de sensibilidad para ub.
        ub (float): Segunda contribución de incertidumbre.
        cc (float): Coeficiente de sensibilidad para uc.
        uc (float): Tercera contribución de incertidumbre.
        k (float): Factor de cobertura.

    Retorna:
        float: Incertidumbre expandida combinada k * sqrt(ua^2 + (cb*ub)^2 + (cc*uc)^2).
    """
    return float(k * np.sqrt((ua) ** 2 + (cb * ub) ** 2 + (cc * uc) ** 2))


def abs_a_ppm(u_abs, valor_abs):
    """
    Convierte una incertidumbre o diferencia absoluta (en ohmios) a partes por millón (ppm / µΩ/Ω).

    Parámetros:
        u_abs (float): Magnitud absoluta.
        valor_abs (float): Valor de referencia en ohmios.

    Retorna:
        float: Valor expresado en ppm redondeado a 3 decimales.
    """
    return float(round((u_abs * 10**6) / valor_abs, 3))


def ppm_a_abs(u_ppm, valor_abs):
    """
    Convierte un valor expresado en ppm a magnitud absoluta en ohmios.

    Parámetros:
        u_ppm (float): Magnitud en partes por millón (ppm).
        valor_abs (float): Valor de referencia en ohmios.

    Retorna:
        float: Magnitud absoluta en ohmios.
    """
    return float((u_ppm * valor_abs) / 10**6)


def orden_de_magnitud(numero):
    """
    Calcula el orden decimal del dígito más significativo de un número.

    Parámetros:
        numero (float): Número real a evaluar.

    Retorna:
        int: Posición decimal del dígito más significativo (0 si el número es 0).
    """
    if numero == 0:
        return 0
    return int(abs(math.floor(math.log10(abs(numero)))))


def diferencia_a_ppm(valores, promedio):
    """
    Calcula la diferencia relativa en ppm de cada elemento respecto a un promedio dado.

    Parámetros:
        valores (list[float] | np.ndarray): Secuencia de valores de resistencia.
        promedio (float): Valor promedio de referencia en ohmios.

    Retorna:
        list[float]: Lista con las diferencias respecto al promedio expresadas en ppm.
    """
    return [float(abs_a_ppm(val - promedio, promedio)) for val in valores]


def redondear_con_incertidumbre(valor, incertidumbre):
    """
    Redondea el valor medio y formatea la incertidumbre con dos cifras significativas de la incertidumbre.

    Parámetros:
        valor (float): Valor medio calculado en ohmios.
        incertidumbre (float): Incertidumbre expandida en ohmios.

    Retorna:
        tuple[float, str, int]: Tupla (valor_redondeado, incertidumbre_formateada, decimales).
    """
    if incertidumbre <= 0 or math.isnan(incertidumbre):
        return valor, str(incertidumbre), 6

    magnitud_sig = -math.floor(math.log10(incertidumbre))
    decimales = max(magnitud_sig + 1, 0)
    valor_redondeado = round(valor, decimales)
    incertidumbre_formateada = f"{incertidumbre:.{decimales}f}"
    return valor_redondeado, incertidumbre_formateada, decimales
