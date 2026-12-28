"""Visualización en consola de estados, configuración, tablas y resultados usando Rich."""

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box

from .calculo_resistencia import RANGO_BAJO_VALOR, RANGO_MEDIO_VALOR

_CONSOLE = Console()


def imprimir_banner():
    """
    Muestra el encabezado de inicio de la aplicación de análisis de resistencia INTI.

    Parámetros:
        Sin parámetros.

    Retorna:
        None
    """
    contenido = (
        "[bold cyan]Analizador de Medición de Resistencia Eléctrica (MI6010SW v1.8.4)[/bold cyan]\n"
        "[dim]Departamento de Patrones Cuánticos - INTI | Backend v8 (Rango Bajo y Medio)[/dim]"
    )
    _CONSOLE.print(Panel(contenido, border_style="bright_blue", expand=False))


def imprimir_estado(mensaje, nivel="info"):
    """
    Imprime un mensaje de estado en consola con formato y color según el nivel indicado.

    Parámetros:
        mensaje (str): Texto descriptivo del estado o etapa en ejecución.
        nivel (str): Nivel visual ('info', 'ok', 'warn', 'error', 'step').

    Retorna:
        None
    """
    estilos = {
        "step": "[bold blue]▶[/bold blue]",
        "info": "[cyan]ℹ[/cyan]",
        "ok": "[bold green]✔[/bold green]",
        "warn": "[bold yellow]⚠[/bold yellow]",
        "error": "[bold red]✖[/bold red]",
    }
    colores_texto = {
        "step": "bold white",
        "info": "cyan",
        "ok": "green",
        "warn": "yellow",
        "error": "bold red",
    }
    prefijo = estilos.get(nivel, estilos["info"])
    estilo_texto = colores_texto.get(nivel, "white")
    _CONSOLE.print(f"{prefijo} [{estilo_texto}]{mensaje}[/{estilo_texto}]")


def imprimir_configuracion(config):
    """
    Muestra una tabla en consola con las rutas de archivos y parámetros seleccionados del ensayo.

    Parámetros:
        config (dict): Diccionario de configuración del ensayo.

    Retorna:
        None
    """
    tabla = Table(
        title="Configuración de Archivos y Parámetros del Ensayo",
        box=box.ROUNDED,
        header_style="bold cyan",
        border_style="blue",
    )
    tabla.add_column("Parámetro", style="bold white")
    tabla.add_column("Valor configurado", style="green")

    rango_str = (
        "Rango Bajo (0)"
        if config["tipo_rango"] == RANGO_BAJO_VALOR
        else "Rango Medio (1)"
    )
    conexion_str = (
        "Mesurando conectado a Rs (gamma invertido)"
        if config["gamma_inv"]
        else "Conexión normal (Patrón en Rs, Mesurando en Rx)"
    )
    extensor_str = (
        "Sí (Extensor 6011D/300 habilitado)"
        if config["usar_extensor"]
        else "No (Sin extensor)"
    )

    filas = [
        ("Archivo .mea", str(config["ruta_mea"])),
        ("Archivo .dat", str(config["ruta_dat"])),
        ("Base de datos .txt", str(config["ruta_base"])),
        ("Resistor patrón (Rs)", str(config["nombre_patron"])),
        ("Muestras por medición", str(config["n_muestras"])),
        ("Sensor temperatura Rs", f"{config['sensor_rs']} (Columna {config['columna_rs']}, DMM {config['dmm_rs']})"),
        ("Sensor temperatura Rx", f"{config['sensor_rx']} (Columna {config['columna_rx']}, DMM {config['dmm_rx']})"),
        ("Modo de análisis", rango_str),
        ("Conexión en puente", conexion_str),
        ("Extensor de rango", extensor_str),
    ]

    for clave, valor in filas:
        tabla.add_row(clave, valor)

    _CONSOLE.print(tabla)


def imprimir_resumen_resultados(resultados):
    """
    Imprime el panel de resultado final y las tablas de contribuciones de incertidumbre.

    Parámetros:
        resultados (dict): Diccionario completo de resultados producido por ejecutar_analisis.

    Retorna:
        None
    """
    datos_mea = resultados["datos_mea"]
    res_gammas = resultados["gammas_humedad"]
    temps = resultados["temperaturas"]
    inc_temp_rs = resultados["incertidumbre_temp_rs"]
    inc_temp_rx = resultados["incertidumbre_temp_rx"]
    inc_res = resultados["incertidumbre_resistencia"]
    res_final = resultados["resumen_final"]
    config = resultados["configuracion"]

    cantidad = datos_mea["cantidad_mediciones"]
    fecha_inicio = f"{datos_mea['start_date_list'][0]} {datos_mea['start_hour_list'][0]}"
    fecha_fin = f"{datos_mea['stop_date_list'][cantidad - 1]} {datos_mea['stop_hour_list'][cantidad - 1]}"

    tabla_resumen = Table(
        title="Resumen de Resultados de la Medición",
        box=box.HEAVY_EDGE,
        header_style="bold magenta",
        border_style="bright_green",
    )
    tabla_resumen.add_column("Magnitud / Dato", style="bold white")
    tabla_resumen.add_column("Valor", style="bold yellow")

    tabla_resumen.add_row("Resistor Incógnita (Rx)", str(datos_mea["rx_model_list"][0]))
    tabla_resumen.add_row("Resistor Patrón (Rs)", f"{config['nombre_patron']} (R0 = {resultados['patron']['R0']} Ω)")
    tabla_resumen.add_row("Corriente de medición", f"{datos_mea['i_list'][0]} A")
    tabla_resumen.add_row("Inicio -> Fin", f"{fecha_inicio}  →  {fecha_fin}")
    tabla_resumen.add_row("Mediciones válidas analizadas", str(cantidad))
    tabla_resumen.add_row("Rx sin redondear", f"{res_final['rx_sin_redondear']:.11f} Ω")
    tabla_resumen.add_row(
        "Resultado final Rx (k=2)",
        f"[bold green]{res_final['rx_redondeado']} Ω ± {res_final['uc_rx_formateada']} Ω ({inc_res['uc_rx_ppm']} µΩ/Ω)[/bold green]",
    )
    tabla_resumen.add_row(
        "Temperatura promedio patrón (TRp)",
        f"{round(temps['temp_avg_rs'], 2)} °C ± {round(inc_temp_rs['U_expandida'], 4)} °C",
    )
    tabla_resumen.add_row(
        "Temperatura promedio mesurando (TRx)",
        f"{round(temps['temp_avg_rx'], 2)} °C ± {round(inc_temp_rx['U_expandida'], 4)} °C",
    )
    tabla_resumen.add_row(
        "Humedad ambiente (%)",
        f"{res_gammas['humedad_str']} ± 10 %",
    )

    _CONSOLE.print(tabla_resumen)

    tabla_unc_r = Table(
        title="Presupuesto de Incertidumbre de Resistencia (Rx)",
        box=box.SIMPLE_HEAVY,
        header_style="bold cyan",
    )
    tabla_unc_r.add_column("Componente", style="white")
    tabla_unc_r.add_column("Estándar u (Ω)", justify="right", style="cyan")
    tabla_unc_r.add_column("Contribución (µΩ/Ω)", justify="right", style="yellow")

    tabla_unc_r.add_row("u1: Ratio γ (Tipo A + Tipo B MI6010)", f"{inc_res['u1']:.6e}", f"{inc_res['u1_ppm']}")
    tabla_unc_r.add_row("u2: Calibración patrón Rs", f"{inc_res['u2']:.6e}", f"{inc_res['u2_ppm']}")
    tabla_unc_r.add_row("u3: Deriva del patrón (Drift)", f"{inc_res['u3']:.6e}", f"{inc_res['u3_ppm']}")
    tabla_unc_r.add_row(
        "[bold]Uc(Rx) Expandida (k=2)[/bold]",
        f"[bold green]{inc_res['uc_rx']:.6e}[/bold green]",
        f"[bold green]{inc_res['uc_rx_ppm']}[/bold green]",
    )
    _CONSOLE.print(tabla_unc_r)

    tabla_unc_t = Table(
        title="Presupuesto de Incertidumbre de Temperatura",
        box=box.SIMPLE_HEAVY,
        header_style="bold cyan",
    )
    tabla_unc_t.add_column("Sonda", style="bold white")
    tabla_unc_t.add_column("Fuente", style="white")
    tabla_unc_t.add_column("u (°C)", justify="right", style="cyan")

    for etiqueta, info_t in (("Patrón (Rs)", inc_temp_rs), ("Mesurando (Rx)", inc_temp_rx)):
        for fuente, valor in info_t["contribuciones"].items():
            tabla_unc_t.add_row(etiqueta, fuente, f"{valor:.5f}")
        tabla_unc_t.add_row(
            f"[bold]{etiqueta} Total[/bold]",
            f"[bold]u_c / U(k=2) (T={info_t['temp_c']:.4f} °C)[/bold]",
            f"[bold green]{info_t['u_c']:.5f} / {info_t['U_expandida']:.5f}[/bold green]",
        )

    _CONSOLE.print(tabla_unc_t)


def imprimir_tablas_mediciones(resultados):
    """
    Muestra en consola la tabla detallada por medición y, en Rango Medio, el resumen diario.

    Parámetros:
        resultados (dict): Diccionario completo de resultados producido por ejecutar_analisis.

    Retorna:
        None
    """
    df_show = resultados["df_mediciones"]
    tabla = Table(
        title="Detalle de Mediciones Procesadas",
        box=box.ROUNDED,
        header_style="bold cyan",
        show_lines=False,
    )
    encabezados = {
        "Medición": ("#", "right"),
        "Resistencia Media [Ω]": ("R Media [Ω]", "right"),
        "Desvío Estándar Muestral": ("Desvío", "right"),
        "Temperatura del patrón [°C]": ("T Rs [°C]", "right"),
        "Temperatura de Mesurando [°C]": ("T Rx [°C]", "right"),
        "Fecha de inicio": ("F. Inicio", "center"),
        "Horario de Inicio": ("H. Ini", "center"),
        "Fecha de Finalización": ("F. Fin", "center"),
        "Horario de Finalización": ("H. Fin", "center"),
    }
    for col in df_show.columns:
        titulo, alineacion = encabezados.get(col, (col, "left"))
        tabla.add_column(titulo, justify=alineacion, overflow="fold")

    for _, fila in df_show.iterrows():
        valores_fila = []
        for col in df_show.columns:
            val = fila[col]
            if isinstance(val, float):
                valores_fila.append(f"{val:.11f}")
            else:
                valores_fila.append(str(val))
        tabla.add_row(*valores_fila)

    _CONSOLE.print(tabla)

    if resultados["configuracion"]["tipo_rango"] == RANGO_MEDIO_VALOR:
        df_dias = resultados["resultados_rango"]["df_promedios_dia"]
        tabla_dias = Table(
            title="Promedios por Día (Modo Rango Medio)",
            box=box.ROUNDED,
            header_style="bold magenta",
        )
        for col in df_dias.columns:
            tabla_dias.add_column(col)

        for _, fila in df_dias.iterrows():
            tabla_dias.add_row(
                f"{fila['Resistencia promedio por dia [Ω]']:.11f}",
                f"{fila['Desvío Estándar Muestral']:.11e}",
                str(fila["Fecha de inicio"]),
            )
        _CONSOLE.print(tabla_dias)
