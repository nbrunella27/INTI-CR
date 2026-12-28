"""Servidor web Flask para el frontend HTML del Analizador de Medición de Resistencia Eléctrica."""

import base64
import math
from pathlib import Path
import tempfile
import threading

import matplotlib

matplotlib.use("Agg")

from flask import Flask, jsonify, request, send_from_directory

from backend.calculo_resistencia import RANGO_BAJO_VALOR, RANGO_MEDIO_VALOR
from backend.graficos import graficar_resultados
from backend.lectura_archivos import cargar_base_datos, leer_encabezado_mea
from backend.main import (
    COLUMNA_DAT_RS,
    COLUMNA_DAT_RX,
    DMM_RS,
    DMM_RX,
    EXTENSOR_6011D_300,
    MUESTRAS_ESTADISTICA,
    PATRON_SELECCIONADO,
    RX_SETEADO_COMO_RS,
    SENSOR_RS_SELECCIONADO,
    SENSOR_RX_SELECCIONADO,
    TIPO_RANGO,
    ejecutar_analisis,
)

_RAIZ_PROYECTO = Path(__file__).resolve().parent
_CARPETA_BACKEND = _RAIZ_PROYECTO / "backend"
_CARPETA_FRONTEND = _RAIZ_PROYECTO / "frontend"

_LOCK_GRAFICOS = threading.Lock()

app = Flask(__name__, static_folder=str(_CARPETA_FRONTEND), static_url_path="")


def _limpiar_para_json(valor):
    """Convierte valores NumPy/NaN/Inf a tipos nativos serializables en JSON."""
    if isinstance(valor, dict):
        return {k: _limpiar_para_json(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_limpiar_para_json(v) for v in valor]
    if hasattr(valor, "item"):
        valor = valor.item()
    if isinstance(valor, float) and (math.isnan(valor) or math.isinf(valor)):
        return None
    return valor


def _extraer_catalogos_base(ruta_base):
    """Lee la base de datos .txt y retorna listas de patrones y sensores para los desplegables."""
    df_patrones, _, _, df_sensores = cargar_base_datos(ruta_base)

    patrones = []
    for _, fila in df_patrones.iterrows():
        patrones.append(
            {
                "nombre": str(fila["Nombre"]).strip(),
                "serie": str(fila["Serie"]).strip(),
                "valor_nominal": str(fila["Valor Nominal"]).strip(),
                "t0": str(fila["T0"]).strip(),
                "fecha_calibracion": str(fila["Fecha de calibración"]).strip(),
            }
        )

    sensores = []
    for _, fila in df_sensores.iterrows():
        fecha_cal = fila.get("Fecha de calibración")
        fecha_str = (
            fecha_cal.strftime("%d/%m/%Y")
            if hasattr(fecha_cal, "strftime")
            else str(fecha_cal)
        )
        sensores.append(
            {
                "nombre": str(fila["Nombre"]).strip(),
                "tipo": str(fila["Tipo"]).strip(),
                "fecha_calibracion": fecha_str,
            }
        )

    return {"patrones": patrones, "sensores": sensores}


def _guardar_archivo_subido(campo_archivo, extension_esperada, etiqueta, carpeta_tmp):
    """Valida y guarda un archivo subido en el directorio temporal de la petición."""
    archivo = request.files.get(campo_archivo)
    if not archivo or not archivo.filename:
        raise ValueError(f"Debe seleccionar un archivo {etiqueta} ({extension_esperada}).")

    nombre = Path(archivo.filename).name
    if Path(nombre).suffix.lower() != extension_esperada:
        raise ValueError(
            f"El archivo '{nombre}' ({etiqueta}) debe tener extensión {extension_esperada}."
        )

    destino = carpeta_tmp / nombre
    archivo.save(destino)
    return str(destino), nombre


def _parsear_bool(valor, defecto=False):
    """Convierte valores de formulario ('true', '1', 'on') a booleano."""
    if valor is None:
        return defecto
    return str(valor).strip().lower() in {"1", "true", "si", "sí", "on", "yes"}


def _construir_respuesta_resultados(resultados, graficos_codificados):
    """Serializa el diccionario de resultados de ejecutar_analisis para el frontend."""
    datos_mea = resultados["datos_mea"]
    res_gammas = resultados["gammas_humedad"]
    temps = resultados["temperaturas"]
    inc_temp_rs = resultados["incertidumbre_temp_rs"]
    inc_temp_rx = resultados["incertidumbre_temp_rx"]
    inc_res = resultados["incertidumbre_resistencia"]
    res_final = resultados["resumen_final"]
    config = resultados["configuracion"]
    res_rango = resultados["resultados_rango"]

    cantidad = datos_mea["cantidad_mediciones"]
    fecha_inicio = f"{datos_mea['start_date_list'][0]} {datos_mea['start_hour_list'][0]}"
    fecha_fin = (
        f"{datos_mea['stop_date_list'][cantidad - 1]} "
        f"{datos_mea['stop_hour_list'][cantidad - 1]}"
    )

    df_med = resultados["df_mediciones"]
    mediciones = []
    for idx, fila in df_med.iterrows():
        mediciones.append(
            {
                "medicion": str(fila["Medición"]),
                "resistencia_media": float(fila["Resistencia Media [Ω]"]),
                "desvio_estandar": str(fila["Desvío Estándar Muestral"]),
                "temp_rs": str(fila["Temperatura del patrón [°C]"]),
                "temp_rx": str(fila["Temperatura de Mesurando [°C]"]),
                "fecha_inicio": str(fila["Fecha de inicio"]),
                "hora_inicio": str(fila["Horario de Inicio"]),
                "fecha_fin": str(fila["Fecha de Finalización"]),
                "hora_fin": str(fila["Horario de Finalización"]),
                "gamma": float(res_gammas["gamma_list"][idx]),
                "u_std_gamma": float(res_gammas["u_std_gamma_list"][idx]),
                "humedad": str(res_gammas["hum_s_list"][idx]),
            }
        )

    promedios_dia = []
    if config["tipo_rango"] == RANGO_MEDIO_VALOR:
        df_dias = res_rango["df_promedios_dia"]
        for _, fila in df_dias.iterrows():
            promedios_dia.append(
                {
                    "resistencia_promedio": float(
                        fila["Resistencia promedio por dia [Ω]"]
                    ),
                    "desvio_estandar": float(fila["Desvío Estándar Muestral"]),
                    "fecha_inicio": str(fila["Fecha de inicio"]),
                }
            )

    promedios_set = []
    if config["tipo_rango"] == RANGO_BAJO_VALOR:
        for idx, eje in enumerate(res_rango["eje_sets"]):
            promedios_set.append(
                {
                    "set": str(eje),
                    "resistencia_promedio": float(res_rango["promedios_set"][idx]),
                    "incertidumbre_abs": float(inc_res["vector_inc_abs_set"][idx]),
                    "incertidumbre_ppm": float(inc_res["vector_inc_ppm_set"][idx]),
                }
            )

    payload = {
        "configuracion": {
            "archivo_mea": Path(config["ruta_mea"]).name,
            "archivo_dat": Path(config["ruta_dat"]).name,
            "archivo_base": Path(config["ruta_base"]).name,
            "nombre_patron": config["nombre_patron"],
            "sensor_rs": config["sensor_rs"],
            "columna_rs": config["columna_rs"],
            "dmm_rs": config["dmm_rs"],
            "sensor_rx": config["sensor_rx"],
            "columna_rx": config["columna_rx"],
            "dmm_rx": config["dmm_rx"],
            "tipo_rango": config["tipo_rango"],
            "n_muestras": config["n_muestras"],
            "gamma_inv": config["gamma_inv"],
            "usar_extensor": config["usar_extensor"],
        },
        "instrumental": {
            "patron": resultados["patron"],
            "sensor_rs": {
                clave: (
                    valor.strftime("%d/%m/%Y")
                    if hasattr(valor, "strftime")
                    else valor
                )
                for clave, valor in resultados["sensor_rs"].items()
            },
            "sensor_rx": {
                clave: (
                    valor.strftime("%d/%m/%Y")
                    if hasattr(valor, "strftime")
                    else valor
                )
                for clave, valor in resultados["sensor_rx"].items()
            },
        },
        "encabezado_mea": datos_mea.get("encabezado", {}),
        "resumen": {
            "rx_model": str(datos_mea["rx_model_list"][0]),
            "rx_nominal": str(datos_mea["rx_list"][0]),
            "rx_id": str(datos_mea["rx_id_list"][0]),
            "nombre_patron": config["nombre_patron"],
            "rs_model": str(datos_mea["rs_model_list"][0]),
            "patron_r0": float(resultados["patron"]["R0"]),
            "rs_id": str(datos_mea["rs_id_list"][0]),
            "corriente": str(datos_mea["i_list"][0]),
            "fecha_inicio": fecha_inicio,
            "fecha_fin": fecha_fin,
            "cantidad_mediciones": cantidad,
            "total_bloques_archivo": datos_mea["total_bloques_archivo"],
            "rx_sin_redondear": float(res_final["rx_sin_redondear"]),
            "rx_redondeado": str(res_final["rx_redondeado"]),
            "uc_rx_formateada": str(res_final["uc_rx_formateada"]),
            "uc_rx_ppm": float(res_final["uc_rx_ppm"]),
            "decimales": int(res_final["decimales"]),
            "temp_avg_rs": round(float(temps["temp_avg_rs"]), 2),
            "u_exp_temp_rs": round(float(inc_temp_rs["U_expandida"]), 4),
            "temp_avg_rx": round(float(temps["temp_avg_rx"]), 2),
            "u_exp_temp_rx": round(float(inc_temp_rx["U_expandida"]), 4),
            "humedad_str": str(res_gammas["humedad_str"]),
        },
        "incertidumbre_resistencia": {
            "u1": float(inc_res["u1"]),
            "u1_ppm": float(inc_res["u1_ppm"]),
            "u2": float(inc_res["u2"]),
            "u2_ppm": float(inc_res["u2_ppm"]),
            "u3": float(inc_res["u3"]),
            "u3_ppm": float(inc_res["u3_ppm"]),
            "uc_rx": float(inc_res["uc_rx"]),
            "uc_rx_ppm": float(inc_res["uc_rx_ppm"]),
        },
        "incertidumbre_temp_rs": {
            "temp_c": float(inc_temp_rs["temp_c"]),
            "u_c": float(inc_temp_rs["u_c"]),
            "U_expandida": float(inc_temp_rs["U_expandida"]),
            "contribuciones": dict(inc_temp_rs["contribuciones"]),
        },
        "incertidumbre_temp_rx": {
            "temp_c": float(inc_temp_rx["temp_c"]),
            "u_c": float(inc_temp_rx["u_c"]),
            "U_expandida": float(inc_temp_rx["U_expandida"]),
            "contribuciones": dict(inc_temp_rx["contribuciones"]),
        },
        "mediciones": mediciones,
        "promedios_dia": promedios_dia,
        "promedios_set": promedios_set,
        "graficos": graficos_codificados,
    }
    return _limpiar_para_json(payload)


@app.route("/")
def index():
    """Sirve la página principal del frontend HTML."""
    return send_from_directory(_CARPETA_FRONTEND, "index.html")


@app.route("/inti_logo.png")
def logo_inti():
    """Sirve el logo oficial de INTI ubicado en la carpeta backend."""
    return send_from_directory(_CARPETA_BACKEND, "inti_logo.png")


@app.route("/api/defaults", methods=["GET"])
def obtener_defaults():
    """Retorna parámetros por defecto y opciones estáticas para los desplegables."""
    return jsonify(
        {
            "defaults": {
                "nombre_patron": PATRON_SELECCIONADO,
                "sensor_rs": SENSOR_RS_SELECCIONADO,
                "columna_rs": COLUMNA_DAT_RS,
                "dmm_rs": DMM_RS,
                "sensor_rx": SENSOR_RX_SELECCIONADO,
                "columna_rx": COLUMNA_DAT_RX,
                "dmm_rx": DMM_RX,
                "tipo_rango": TIPO_RANGO,
                "n_muestras": MUESTRAS_ESTADISTICA,
                "gamma_inv": RX_SETEADO_COMO_RS,
                "usar_extensor": EXTENSOR_6011D_300,
            },
            "opciones": {
                "columnas": [
                    {"value": 1, "label": "Columna 1 (Mean S1)"},
                    {"value": 2, "label": "Columna 2 (Mean S2)"},
                ],
                "dmms": ["HP34401A", "HP34420A", "HP3458A"],
                "rangos": [
                    {"value": RANGO_BAJO_VALOR, "label": "Rango Bajo"},
                    {"value": RANGO_MEDIO_VALOR, "label": "Rango Medio"},
                ],
            },
        }
    )


@app.route("/api/base-datos", methods=["POST"])
def cargar_base_datos_endpoint():
    """Parsea un archivo de base de datos (.txt) subido para poblar los desplegables."""
    try:
        with tempfile.TemporaryDirectory() as tmp_dir:
            ruta_base, nombre = _guardar_archivo_subido(
                "archivo_base", ".txt", "base de datos", Path(tmp_dir)
            )
            catalogos = _extraer_catalogos_base(ruta_base)
        return jsonify({"archivo": nombre, "catalogos": catalogos})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/api/mea-encabezado", methods=["POST"])
def leer_encabezado_mea_endpoint():
    """Lee el encabezado técnico del archivo .mea subido y retorna sus campos etiquetados."""
    try:
        with tempfile.TemporaryDirectory() as tmp_dir:
            ruta_mea, nombre = _guardar_archivo_subido(
                "archivo_mea", ".mea", "de mediciones (.mea)", Path(tmp_dir)
            )
            encabezado = leer_encabezado_mea(ruta_mea)
        return jsonify({"archivo": nombre, "encabezado": encabezado})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400


@app.route("/api/analizar", methods=["POST"])
def analizar_endpoint():
    """Ejecuta el análisis completo con los archivos subidos y parámetros seleccionados."""
    try:
        with tempfile.TemporaryDirectory() as tmp_dir:
            carpeta_tmp = Path(tmp_dir)
            ruta_mea, _ = _guardar_archivo_subido(
                "archivo_mea", ".mea", "de mediciones (.mea)", carpeta_tmp
            )
            ruta_dat, _ = _guardar_archivo_subido(
                "archivo_dat", ".dat", "de temperaturas (.dat)", carpeta_tmp
            )
            ruta_base, _ = _guardar_archivo_subido(
                "archivo_base", ".txt", "de base de datos (.txt)", carpeta_tmp
            )

            nombre_patron = (request.form.get("nombre_patron") or "").strip()
            sensor_rs = (request.form.get("sensor_rs") or "").strip()
            sensor_rx = (request.form.get("sensor_rx") or "").strip()
            dmm_rs = (request.form.get("dmm_rs") or DMM_RS).strip()
            dmm_rx = (request.form.get("dmm_rx") or DMM_RX).strip()
            columna_rs = int(request.form.get("columna_rs", COLUMNA_DAT_RS))
            columna_rx = int(request.form.get("columna_rx", COLUMNA_DAT_RX))
            tipo_rango = int(request.form.get("tipo_rango", TIPO_RANGO))
            n_muestras = int(request.form.get("n_muestras", MUESTRAS_ESTADISTICA))
            gamma_inv = _parsear_bool(request.form.get("gamma_inv"), False)
            usar_extensor = _parsear_bool(request.form.get("usar_extensor"), False)

            if not nombre_patron or not sensor_rs or not sensor_rx:
                raise ValueError(
                    "Debe cargar la base de datos (.txt) y seleccionar patrón y sensores."
                )
            if n_muestras < 1:
                raise ValueError("La cantidad de muestras debe ser mayor o igual a 1.")
            if columna_rs not in (1, 2) or columna_rx not in (1, 2):
                raise ValueError("Las columnas del archivo .dat deben ser 1 o 2.")

            resultados = ejecutar_analisis(
                ruta_mea=ruta_mea,
                ruta_dat=ruta_dat,
                ruta_base=ruta_base,
                nombre_patron=nombre_patron,
                sensor_rs=sensor_rs,
                columna_rs=columna_rs,
                dmm_rs=dmm_rs,
                sensor_rx=sensor_rx,
                columna_rx=columna_rx,
                dmm_rx=dmm_rx,
                tipo_rango=tipo_rango,
                n_muestras=n_muestras,
                gamma_inv=gamma_inv,
                usar_extensor=usar_extensor,
                graficar=False,
                mostrar_graficos=False,
                mostrar_consola=False,
            )

            carpeta_graficos = carpeta_tmp / "graficos"
            with _LOCK_GRAFICOS:
                rutas_graficos = graficar_resultados(
                    resultados,
                    mostrar=False,
                    carpeta_salida=str(carpeta_graficos),
                )

            titulos_graficos = {
                "medicion_y_temperatura.png": "Resultado de Medición y Temperatura",
                "resistencia_por_set_ohm.png": "Resultado de Resistencia por Set + Incertidumbre (Ω)",
                "resistencia_por_set_ppm.png": "Resultado de Medición por Set en ppm (µΩ/Ω)",
                "resistencia_por_dia_ohm.png": "Medición con Incertidumbre por Día (Ω)",
            }
            graficos_codificados = []
            for ruta_png in rutas_graficos:
                archivo_png = Path(ruta_png)
                contenido_b64 = base64.b64encode(archivo_png.read_bytes()).decode("ascii")
                graficos_codificados.append(
                    {
                        "filename": archivo_png.name,
                        "titulo": titulos_graficos.get(archivo_png.name, archivo_png.name),
                        "data_url": f"data:image/png;base64,{contenido_b64}",
                    }
                )

            return jsonify(_construir_respuesta_resultados(resultados, graficos_codificados))
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400


if __name__ == "__main__":
    print("Iniciando Analizador de Medición de Resistencia Eléctrica en http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False)
