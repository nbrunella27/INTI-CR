"""Lectura y parseo de archivos de base de datos (.txt), mediciones (.mea) y temperatura (.dat)."""

from pathlib import Path
import pandas as pd

from .utilidades import parsear_fecha_con_hora, parsear_fecha_hora

_RUTA_DESIGNACIONES_MEA = Path(__file__).resolve().parent / "Designaciones_de_Archivo_resistencia.txt"


def leer_lineas_archivo(ruta_archivo, ignorar_errores_codificacion=False):
    """
    Abre un archivo de texto y retorna todas sus líneas en una lista.

    Parámetros:
        ruta_archivo (str): Ruta al archivo a leer.
        ignorar_errores_codificacion (bool): Si es True usa UTF-8 ignorando errores de codificación.

    Retorna:
        list[str]: Lista de líneas del archivo.
    """
    kwargs = {"mode": "r"}
    if ignorar_errores_codificacion:
        kwargs["encoding"] = "utf-8"
        kwargs["errors"] = "ignore"

    with open(ruta_archivo, **kwargs) as archivo:
        return archivo.readlines()


def cargar_base_datos(ruta_base):
    """
    Lee el archivo de base de datos (.txt) y construye los DataFrames de patrones y sensores.

    Parámetros:
        ruta_base (str): Ruta al archivo .txt de base de datos de patrones y sondas.

    Retorna:
        tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
            (df_patrones, df_pt100, df_rosemount, df_sensores_unificado).
    """
    lineas_b = leer_lineas_archivo(ruta_base, ignorar_errores_codificacion=True)

    lista_patrones = []
    lista_sensores = []
    seccion = None

    for linea in lineas_b:
        marca = linea.strip()
        if not marca:
            continue

        if set(marca) == {"*"}:
            seccion = {3: "patrones", 4: "sensores"}.get(len(marca))
            continue

        if seccion == "patrones":
            lista_patrones.append(linea)
        elif seccion == "sensores":
            lista_sensores.append(linea)

    df_patrones = pd.DataFrame(
        [[c.strip() for c in linea.split(",")] for linea in lista_patrones],
        columns=[
            "Nombre",
            "Serie",
            "Valor Nominal",
            "α",
            "β",
            "Unc. en ppm",
            "T0",
            "Fecha de calibración",
            "Drift Anual",
        ],
    )

    campos = [[c.strip() for c in l.split(",")] for l in lista_sensores]
    filas_rosemount = [f for f in campos if "ROSEMOUNT" in f[0].upper()]
    filas_pt100 = [f for f in campos if "ROSEMOUNT" not in f[0].upper()]

    cols_pt100 = [
        "Nombre",
        "Valor Nominal",
        "α",
        "β",
        "Unc. en ppm",
        "T0",
        "Fecha de calibración",
    ]
    df_pt100 = pd.DataFrame(filas_pt100, columns=cols_pt100)
    if not df_pt100.empty:
        df_pt100[cols_pt100[1:6]] = df_pt100[cols_pt100[1:6]].apply(pd.to_numeric)
        df_pt100["Fecha de calibración"] = pd.to_datetime(
            df_pt100["Fecha de calibración"], dayfirst=True
        )

    cols_ros = [
        "Nombre",
        "R3 (Ω)",
        "a",
        "t Ga (°C)",
        "W(t Ga)",
        "U_W (k=2)",
        "Fecha de calibración",
    ]
    df_rosemount = pd.DataFrame(filas_rosemount, columns=cols_ros)
    if not df_rosemount.empty:
        df_rosemount[cols_ros[1:6]] = df_rosemount[cols_ros[1:6]].apply(pd.to_numeric)
        df_rosemount["Fecha de calibración"] = pd.to_datetime(
            df_rosemount["Fecha de calibración"], dayfirst=True
        )

    df_sensores = pd.concat(
        [
            df_pt100.assign(Tipo="PT100"),
            df_rosemount.assign(Tipo="ROSEMOUNT"),
        ],
        ignore_index=True,
    )
    cols = ["Nombre", "Tipo"] + [
        c for c in df_sensores.columns if c not in ("Nombre", "Tipo")
    ]
    df_sensores = df_sensores[cols]

    return df_patrones, df_pt100, df_rosemount, df_sensores


def obtener_datos_patron(df_patrones, nombre_patron):
    """
    Extrae y convierte a tipos numéricos los parámetros del resistor patrón seleccionado.

    Parámetros:
        df_patrones (pd.DataFrame): DataFrame con los patrones de la base de datos.
        nombre_patron (str): Nombre exacto del patrón a seleccionar.

    Retorna:
        dict: Diccionario con nombre, serie, R0, alfa, beta, unc_ppm, T0, fecha_calibracion y drift_anual_ppm.
    """
    coincidencia = df_patrones.loc[df_patrones["Nombre"] == nombre_patron]
    if coincidencia.empty:
        disponibles = ", ".join(df_patrones["Nombre"].tolist())
        raise ValueError(
            f"Patrón '{nombre_patron}' no encontrado en la base. Disponibles: {disponibles}"
        )

    fila = coincidencia.iloc[0]
    return {
        "Nombre": str(fila["Nombre"]).strip(),
        "Serie": str(fila["Serie"]).strip(),
        "R0": float(fila["Valor Nominal"]),
        "alfa": float(fila["α"]),
        "beta": float(fila["β"]),
        "unc_ppm": float(fila["Unc. en ppm"]),
        "T0": float(fila["T0"]),
        "fecha_calibracion": str(fila["Fecha de calibración"]).strip(),
        "drift_anual_ppm": float(fila["Drift Anual"]),
    }


def armar_dict_sensor(df_sensores, nombre_sensor):
    """
    Construye un diccionario con los coeficientes de calibración del sensor seleccionado.

    Parámetros:
        df_sensores (pd.DataFrame): DataFrame unificado de sensores de temperatura.
        nombre_sensor (str): Nombre exacto del sensor a utilizar.

    Retorna:
        dict: Diccionario con tipo ('PT100' o 'ROSEMOUNT') y parámetros del sensor.
    """
    coincidencia = df_sensores.loc[df_sensores["Nombre"] == nombre_sensor]
    if coincidencia.empty:
        disponibles = ", ".join(df_sensores["Nombre"].tolist())
        raise ValueError(
            f"Sensor '{nombre_sensor}' no encontrado en la base. Disponibles: {disponibles}"
        )

    fila = coincidencia.iloc[0]
    tipo = fila["Tipo"]

    if tipo == "PT100":
        return {
            "Tipo": "PT100",
            "Nombre": str(fila["Nombre"]),
            "R0": float(fila["Valor Nominal"]),
            "alfa": float(fila["α"]),
            "beta": float(fila["β"]),
            "Unc_ppm": float(fila["Unc. en ppm"]),
            "T0": float(fila["T0"]),
            "Fecha_calib": fila["Fecha de calibración"],
        }

    if tipo == "ROSEMOUNT":
        return {
            "Tipo": "ROSEMOUNT",
            "Nombre": str(fila["Nombre"]),
            "R_Final": float(fila["R3 (Ω)"]),
            "a": float(fila["a"]),
            "t_Ga": float(fila["t Ga (°C)"]),
            "W_Ga": float(fila["W(t Ga)"]),
            "U_W_k2": float(fila["U_W (k=2)"]),
            "u_W": float(fila["U_W (k=2)"]) / 2.0,
            "Fecha_calib": fila["Fecha de calibración"],
        }

    raise ValueError(f"Tipo de sensor desconocido: {tipo}")


def _clasificar_campo_encabezado(indice, etiqueta):
    """Asigna una categoría descriptiva a cada campo del encabezado del archivo .mea."""
    if indice <= 10:
        return "equipos"
    if etiqueta.startswith("Rs "):
        return "rs"
    if etiqueta.startswith("Rx ") and indice >= 54:
        return "rx"
    return "ensayo"


def parsear_encabezado_mea(lineas_cabecera):
    """
    Extrae y etiqueta los campos del encabezado técnico de un bloque .mea según
    Designaciones_de_Archivo_resistencia.txt.

    Parámetros:
        lineas_cabecera (list[str]): Primeras líneas de cabecera de un bloque .mea (hasta 81 líneas).

    Retorna:
        dict: Diccionario con software, reporte y lista estructurada de campos del encabezado.
    """
    etiquetas = _RUTA_DESIGNACIONES_MEA.read_text(encoding="utf-8").splitlines()
    software = lineas_cabecera[0].strip() if len(lineas_cabecera) > 0 else ""
    reporte = lineas_cabecera[1].strip() if len(lineas_cabecera) > 1 else ""

    campos = []
    for idx, etiqueta_raw in enumerate(etiquetas):
        etiqueta = etiqueta_raw.strip().rstrip(":")
        if not etiqueta:
            continue
        pos_mea = idx + 2
        valor = lineas_cabecera[pos_mea].strip() if pos_mea < len(lineas_cabecera) else ""
        campos.append(
            {
                "indice": idx,
                "linea_mea": pos_mea + 1,
                "etiqueta": etiqueta,
                "valor": valor,
                "grupo": _clasificar_campo_encabezado(idx, etiqueta),
            }
        )

    return {
        "software": software,
        "reporte": reporte,
        "campos": campos,
    }


def leer_encabezado_mea(ruta_mea, ln_preface=81):
    """
    Lee únicamente el encabezado inicial de un archivo .mea y retorna sus metadatos etiquetados.

    Parámetros:
        ruta_mea (str): Ruta al archivo .mea.
        ln_preface (int): Cantidad máxima de líneas de cabecera a leer.

    Retorna:
        dict: Diccionario con software, reporte y campos del encabezado.
    """
    lineas_cabecera = []
    with open(ruta_mea, mode="r", encoding="utf-8", errors="ignore") as archivo:
        for _ in range(ln_preface):
            linea = archivo.readline()
            if not linea:
                break
            lineas_cabecera.append(linea)

    if len(lineas_cabecera) < 15:
        raise ValueError("El archivo .mea no contiene un encabezado válido.")

    return parsear_encabezado_mea(lineas_cabecera)


def parsear_archivo_mea(lineas_mea, ln_preface=81):
    """
    Divide las líneas de un archivo .mea en bloques de cabecera, muestras y resumen por medición.

    Parámetros:
        lineas_mea (list[str]): Líneas leídas del archivo .mea.
        ln_preface (int): Número de líneas de cabecera técnica antes de los datos.

    Retorna:
        tuple[list, list, list, int]:
            (qlist_init, qlist_datos, qlist_final, cantidad_mediciones).
    """
    chunks = []
    qlist = []
    chunks_init = []
    qlist_init = []
    chunks_final = []
    qlist_final = []
    nn = 0
    cantidad_mediciones = 0
    en_resumen = 0

    for linea in lineas_mea:
        if nn > ln_preface and linea != "\n" and en_resumen == 0:
            chunks.append(linea)
            nn += 1
        elif nn < ln_preface:
            chunks_init.append(linea)
            nn += 1
        elif nn > ln_preface and linea == "\n":
            en_resumen = 1
            nn += 1
        elif nn > ln_preface and en_resumen == 1 and linea != "***\n":
            chunks_final.append(linea)
            nn += 1
        elif linea == "***\n":
            en_resumen = 0
            cantidad_mediciones += 1
            nn = 0
            qlist.append(chunks)
            qlist_init.append(chunks_init)
            qlist_final.append(chunks_final)
            chunks = []
            chunks_init = []
            chunks_final = []
        else:
            nn += 1

    return qlist_init, qlist, qlist_final, cantidad_mediciones


def filtrar_mediciones_completas(qlist_init_aux, qlist_aux, qlist_final_aux):
    """
    Filtra las mediciones truncadas manteniendo solo aquellas cuyo resumen final tiene 12 líneas.

    Parámetros:
        qlist_init_aux (list[list[str]]): Lista de cabeceras técnicas por medición.
        qlist_aux (list[list[str]]): Lista de muestras crudas por medición.
        qlist_final_aux (list[list[str]]): Lista de bloques de resumen final por medición.

    Retorna:
        tuple[list, list, list, int]: Listas filtradas y cantidad de mediciones válidas.
    """
    qlist_init = []
    qlist = []
    qlist_final = []

    for i in range(len(qlist_final_aux)):
        if len(qlist_final_aux[i]) == 12:
            qlist_init.append(qlist_init_aux[i])
            qlist.append(qlist_aux[i])
            qlist_final.append(qlist_final_aux[i])

    return qlist_init, qlist, qlist_final, len(qlist)


def crear_df_medicion(qlist, indice, n_muestras):
    """
    Convierte un bloque de datos del .mea en un DataFrame tomando las últimas n_muestras filas.

    Parámetros:
        qlist (list[list[str]]): Lista de bloques de muestras crudas.
        indice (int): Índice de la medición a procesar.
        n_muestras (int): Cantidad de muestras finales a conservar para estadística.

    Retorna:
        pd.DataFrame: DataFrame con columnas ['Ratio', 'Measure', 'Time'].
    """
    df_aux = pd.DataFrame([sub.split(";") for sub in qlist[indice]])
    tamano = df_aux.shape[0]
    muestras_reales = tamano if tamano < n_muestras else n_muestras

    df = df_aux.tail(muestras_reales).copy()
    df.columns = ["Ratio", "Measure", "Time"]
    df["Time"] = df["Time"].str.strip()
    return df


def expandir_lista_de_listas(lista_de_listas):
    """
    Convierte una lista con un único bloque [[a, b, ...]] en puntos individuales [[a], [b], ...].

    Parámetros:
        lista_de_listas (list[list]): Lista de listas con las muestras de una medición única.

    Retorna:
        list[list]: Lista expandida donde cada muestra forma su propia sublista.
    """
    resultado = []
    for sublista in lista_de_listas:
        for item in sublista:
            resultado.append([item])
    return resultado


def cargar_archivo_mea(ruta_mea, n_muestras=25):
    """
    Lee, filtra y extrae los metadatos, muestras y ratios de un archivo .mea del puente MI6010.

    Parámetros:
        ruta_mea (str): Ruta al archivo .mea de medición.
        n_muestras (int): Cantidad de últimas muestras por bloque a incluir en el análisis.

    Retorna:
        dict: Diccionario con listas de ratios, medidas, fechas, corrientes, modelos, humedad y conteos.
    """
    lineas = leer_lineas_archivo(ruta_mea)
    qlist_init_aux, qlist_aux, qlist_final_aux, total_bruto = parsear_archivo_mea(
        lineas, ln_preface=81
    )
    qlist_init, qlist, qlist_final, cantidad_tandas = filtrar_mediciones_completas(
        qlist_init_aux, qlist_aux, qlist_final_aux
    )

    if cantidad_tandas == 0:
        raise ValueError("No se encontraron mediciones completas válidas en el archivo .mea")

    dfs = [crear_df_medicion(qlist, i, n_muestras) for i in range(cantidad_tandas)]

    measure_f_aux = [df["Measure"].astype(float).tolist() for df in dfs]
    ratio_aux = [df["Ratio"].astype(float).tolist() for df in dfs]
    time_h_aux = [df["Time"].astype(str).tolist() for df in dfs]

    if cantidad_tandas == 1:
        measure_f = expandir_lista_de_listas(measure_f_aux)
        ratio = expandir_lista_de_listas(ratio_aux)
        time_h = expandir_lista_de_listas(time_h_aux)
        cantidad_mediciones = len(measure_f)
    else:
        measure_f = measure_f_aux
        ratio = ratio_aux
        time_h = time_h_aux
        cantidad_mediciones = cantidad_tandas

    eje_mediciones = [f"{i + 1}" for i in range(cantidad_mediciones)]

    i_list = [0] * cantidad_mediciones
    rs_list = [0] * cantidad_mediciones
    rx_list = [0] * cantidad_mediciones
    start_date_list = [0] * cantidad_mediciones
    start_date_num_list = [0] * cantidad_mediciones
    stop_date_list = [0] * cantidad_mediciones
    stop_date_num_list = [0] * cantidad_mediciones
    start_hour_list = [0] * cantidad_mediciones
    stop_hour_list = [0] * cantidad_mediciones
    rs_model_list = [0] * cantidad_mediciones
    rx_model_list = [0] * cantidad_mediciones
    rs_id_list = [0] * cantidad_mediciones
    rx_id_list = [0] * cantidad_mediciones
    hum_list = [0] * cantidad_mediciones
    std_gamma_list = [0] * cantidad_mediciones
    gamma_final_list = [0] * cantidad_mediciones

    for i in range(cantidad_mediciones):
        idx_bloque = i if cantidad_tandas > 1 else 0
        start_date_aux = qlist_init[idx_bloque][13].strip()
        stop_date_aux = qlist_final[idx_bloque][11].strip()

        if cantidad_tandas > 1:
            start_date_list[i], start_date_num_list[i], start_hour_list[i] = (
                parsear_fecha_hora(start_date_aux)
            )
        else:
            start_date_list[i], start_date_num_list[i], start_hour_list[i] = (
                parsear_fecha_con_hora(start_date_aux, time_h[i][0])
            )

        stop_date_list[i], stop_date_num_list[i], stop_hour_list[i] = (
            parsear_fecha_hora(stop_date_aux)
        )

        hum_list[i] = qlist_init[idx_bloque][16].strip()
        i_list[i] = qlist_init[idx_bloque][22].strip()
        rs_list[i] = qlist_init[idx_bloque][33].strip()
        rs_model_list[i] = qlist_init[idx_bloque][43].strip()
        rs_id_list[i] = qlist_init[idx_bloque][39].strip()
        rx_list[i] = qlist_init[idx_bloque][57].strip()
        rx_model_list[i] = qlist_init[idx_bloque][68].strip()
        rx_id_list[i] = qlist_init[idx_bloque][64].strip()

        gamma_final_list[i] = float(qlist_final[idx_bloque][0].strip())
        std_gamma_list[i] = float(qlist_final[idx_bloque][1].strip())

    anio_actual = float(start_date_list[0].split("/")[-1])

    return {
        "total_bloques_archivo": total_bruto,
        "cantidad_tandas": cantidad_tandas,
        "cantidad_mediciones": cantidad_mediciones,
        "eje_mediciones": eje_mediciones,
        "measure_f": measure_f,
        "ratio": ratio,
        "time_h": time_h,
        "i_list": i_list,
        "rs_list": rs_list,
        "rx_list": rx_list,
        "start_date_list": start_date_list,
        "start_date_num_list": start_date_num_list,
        "stop_date_list": stop_date_list,
        "stop_date_num_list": stop_date_num_list,
        "start_hour_list": start_hour_list,
        "stop_hour_list": stop_hour_list,
        "rs_model_list": rs_model_list,
        "rx_model_list": rx_model_list,
        "rs_id_list": rs_id_list,
        "rx_id_list": rx_id_list,
        "hum_list": hum_list,
        "std_gamma_list": std_gamma_list,
        "gamma_final_list": gamma_final_list,
        "anio_actual": anio_actual,
        "encabezado": parsear_encabezado_mea(qlist_init[0]),
    }


def cargar_archivo_dat(ruta_dat):
    """
    Lee el archivo de temperatura (.dat) generado por LabVIEW y lo estructura en un DataFrame.

    Parámetros:
        ruta_dat (str): Ruta al archivo .dat de mediciones de temperatura.

    Retorna:
        pd.DataFrame: DataFrame con columnas ['Date Hour T', 'Mean S1', 'Mean S2', 'Time T'].
    """
    lineas_t = leer_lineas_archivo(ruta_dat, ignorar_errores_codificacion=True)
    registros = []

    for linea in lineas_t:
        if linea[:6] != "sensor" and ":" in linea:
            registros.append(linea.strip())

    if not registros:
        raise ValueError("No se encontraron registros válidos en el archivo .dat")

    df_t = pd.DataFrame(
        [linea.split(",") for linea in registros],
        columns=["Date Hour T", "Mean S1", "Mean S2", "Time T"],
    )
    df_t["Time T"] = df_t["Time T"].str.strip().astype(int)
    df_t["Mean S1"] = df_t["Mean S1"].astype(float)
    df_t["Mean S2"] = df_t["Mean S2"].astype(float)
    return df_t
