(() => {
  "use strict";

  const state = {
    defaultsData: null,
    catalogos: { patrones: [], sensores: [] },
    uploadedFiles: { mea: null, dat: null, base: null },
    encabezadoMea: null,
    ultimoResultado: null,
  };

  const els = {
    form: document.getElementById("analysis-form"),
    statusPill: document.getElementById("status-pill"),
    alertBanner: document.getElementById("alert-banner"),
    alertText: document.getElementById("alert-text"),
    alertClose: document.getElementById("alert-close"),

    inputMea: document.getElementById("input-mea"),
    inputDat: document.getElementById("input-dat"),
    inputBase: document.getElementById("input-base"),
    clearMea: document.getElementById("clear-mea"),
    clearDat: document.getElementById("clear-dat"),
    clearBase: document.getElementById("clear-base"),
    estadoMea: document.getElementById("estado-mea"),
    estadoDat: document.getElementById("estado-dat"),
    estadoBase: document.getElementById("estado-base"),

    meaHeaderCard: document.getElementById("mea-header-card"),
    meaHeaderSubtitle: document.getElementById("mea-header-subtitle"),
    meaHeaderGroups: document.getElementById("mea-header-groups"),
    checkMeaVacios: document.getElementById("check-mea-vacios"),

    baseSummary: document.getElementById("base-summary"),
    selectPatron: document.getElementById("select-patron"),
    patronMeta: document.getElementById("patron-meta"),
    selectRango: document.getElementById("select-rango"),
    inputMuestras: document.getElementById("input-muestras"),
    checkGammaInv: document.getElementById("check-gamma-inv"),
    checkExtensor: document.getElementById("check-extensor"),

    selectSensorRs: document.getElementById("select-sensor-rs"),
    sensorRsMeta: document.getElementById("sensor-rs-meta"),
    selectColRs: document.getElementById("select-col-rs"),
    selectDmmRs: document.getElementById("select-dmm-rs"),

    selectSensorRx: document.getElementById("select-sensor-rx"),
    sensorRxMeta: document.getElementById("sensor-rx-meta"),
    selectColRx: document.getElementById("select-col-rx"),
    selectDmmRx: document.getElementById("select-dmm-rx"),

    btnConsultarRutas: document.getElementById("btn-consultar-rutas"),
    btnCerrarRutas: document.getElementById("btn-cerrar-rutas"),
    rutasPanel: document.getElementById("rutas-panel"),
    rutasContenido: document.getElementById("rutas-contenido"),

    btnReset: document.getElementById("btn-reset"),
    btnEjecutar: document.getElementById("btn-ejecutar"),
    btnExportPdf: document.getElementById("btn-export-pdf"),
    runSpinner: document.getElementById("run-spinner"),
    runLabel: document.getElementById("run-label"),

    resultsSection: document.getElementById("results-section"),
    resValorFinal: document.getElementById("res-valor-final"),
    resSinRedondear: document.getElementById("res-sin-redondear"),
    resMetaGrid: document.getElementById("res-meta-grid"),
    tbodyUncR: document.getElementById("tbody-unc-r"),
    tbodyUncT: document.getElementById("tbody-unc-t"),
    medicionesCountLabel: document.getElementById("mediciones-count-label"),
    selectMedicion: document.getElementById("select-medicion"),
    medicionDetalleCard: document.getElementById("medicion-detalle-card"),
    tbodyMediciones: document.getElementById("tbody-mediciones"),
    resumenAgrupadoCard: document.getElementById("resumen-agrupado-card"),
    resumenAgrupadoTitulo: document.getElementById("resumen-agrupado-titulo"),
    theadAgrupado: document.getElementById("thead-agrupado"),
    tbodyAgrupado: document.getElementById("tbody-agrupado"),
    graficosGrid: document.getElementById("graficos-grid"),

    chartModal: document.getElementById("chart-modal"),
    modalBackdrop: document.getElementById("modal-backdrop"),
    modalClose: document.getElementById("modal-close"),
    modalTitle: document.getElementById("modal-title"),
    modalImg: document.getElementById("modal-img"),
  };

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function setStatus(texto, tipo) {
    els.statusPill.textContent = texto;
    els.statusPill.className = `status-pill status-${tipo}`;
  }

  function showAlert(mensaje, tipo = "error") {
    els.alertText.textContent = mensaje;
    els.alertBanner.className = `alert-banner is-${tipo}`;
  }

  function hideAlert() {
    els.alertBanner.classList.add("hidden");
  }

  function poblarSelect(selectEl, items, valorPreferido) {
    selectEl.innerHTML = "";
    items.forEach((item) => {
      const opt = document.createElement("option");
      const val = typeof item === "object" ? item.value : item;
      const label = typeof item === "object" ? item.label : item;
      opt.value = String(val);
      opt.textContent = String(label);
      selectEl.appendChild(opt);
    });

    if (valorPreferido !== undefined && valorPreferido !== null) {
      const target = String(valorPreferido);
      const existe = Array.from(selectEl.options).some((o) => o.value === target);
      if (existe) {
        selectEl.value = target;
      }
    }
  }

  function limpiarCatalogosUI() {
    state.catalogos = { patrones: [], sensores: [] };
    [els.selectPatron, els.selectSensorRs, els.selectSensorRx].forEach((sel) => {
      sel.innerHTML = '<option value="">Suba primero el archivo Base (.txt)...</option>';
      sel.disabled = true;
    });
    els.patronMeta.textContent = "";
    els.sensorRsMeta.textContent = "";
    els.sensorRxMeta.textContent = "";
    els.baseSummary.textContent = "Cargue el archivo Base (.txt) para listar patrones y sensores";
  }

  function actualizarEstadoArchivo(tipo) {
    const map = {
      mea: { clear: els.clearMea, estado: els.estadoMea },
      dat: { clear: els.clearDat, estado: els.estadoDat },
      base: { clear: els.clearBase, estado: els.estadoBase },
    };
    const cfg = map[tipo];
    const archivoLocal = state.uploadedFiles[tipo];

    if (archivoLocal) {
      const kb = (archivoLocal.size / 1024).toFixed(1);
      cfg.estado.textContent = `Archivo seleccionado: ${archivoLocal.name} (${kb} KB)`;
      cfg.estado.classList.add("loaded");
      cfg.clear.classList.remove("hidden");
    } else {
      cfg.estado.textContent = "Ningún archivo seleccionado";
      cfg.estado.classList.remove("loaded");
      cfg.clear.classList.add("hidden");
    }
  }

  function actualizarMetadatosSeleccion() {
    const patronSel = state.catalogos.patrones.find(
      (p) => p.nombre === els.selectPatron.value
    );
    els.patronMeta.textContent = patronSel
      ? `Serie ${patronSel.serie} · R0 = ${patronSel.valor_nominal} Ω · T0 = ${patronSel.t0} °C · Cal: ${patronSel.fecha_calibracion}`
      : "";

    const sensorRs = state.catalogos.sensores.find(
      (s) => s.nombre === els.selectSensorRs.value
    );
    els.sensorRsMeta.textContent = sensorRs
      ? `Tipo: ${sensorRs.tipo} · Cal: ${sensorRs.fecha_calibracion}`
      : "";

    const sensorRx = state.catalogos.sensores.find(
      (s) => s.nombre === els.selectSensorRx.value
    );
    els.sensorRxMeta.textContent = sensorRx
      ? `Tipo: ${sensorRx.tipo} · Cal: ${sensorRx.fecha_calibracion}`
      : "";
  }

  function aplicarCatalogos(catalogos, valoresPreferidos = {}) {
    state.catalogos = catalogos;

    const patronesOpts = catalogos.patrones.map((p) => ({
      value: p.nombre,
      label: `${p.nombre} (${p.valor_nominal} Ω)`,
    }));
    const sensoresOpts = catalogos.sensores.map((s) => ({
      value: s.nombre,
      label: `${s.nombre} (${s.tipo})`,
    }));

    const defaults = state.defaultsData?.defaults || {};
    poblarSelect(
      els.selectPatron,
      patronesOpts,
      valoresPreferidos.nombre_patron ?? (els.selectPatron.value || defaults.nombre_patron)
    );
    poblarSelect(
      els.selectSensorRs,
      sensoresOpts,
      valoresPreferidos.sensor_rs ?? (els.selectSensorRs.value || defaults.sensor_rs)
    );
    poblarSelect(
      els.selectSensorRx,
      sensoresOpts,
      valoresPreferidos.sensor_rx ?? (els.selectSensorRx.value || defaults.sensor_rx)
    );

    els.selectPatron.disabled = false;
    els.selectSensorRs.disabled = false;
    els.selectSensorRx.disabled = false;

    els.baseSummary.textContent = `${catalogos.patrones.length} patrones · ${catalogos.sensores.length} sensores disponibles`;
    actualizarMetadatosSeleccion();
  }

  function renderEncabezadoMea(encabezado) {
    state.encabezadoMea = encabezado;
    if (!encabezado || !Array.isArray(encabezado.campos)) {
      els.meaHeaderCard.classList.add("hidden");
      return;
    }

    const mostrarVacios = els.checkMeaVacios.checked;
    const partesSubtitulo = [encabezado.software, encabezado.reporte].filter(Boolean);
    els.meaHeaderSubtitle.textContent = partesSubtitulo.join(" · ");

    const definicionGrupos = [
      { id: "equipos", titulo: "Instrumentos y Números de Serie" },
      { id: "ensayo", titulo: "Condiciones Ambientales y Configuración del Puente" },
      { id: "rs", titulo: "Patrón (Rs) registrado en .mea" },
      { id: "rx", titulo: "Mesurando (Rx) registrado en .mea" },
    ];

    const htmlGrupos = definicionGrupos
      .map((grp) => {
        const camposGrupo = encabezado.campos.filter((c) => {
          if (c.grupo !== grp.id) return false;
          return mostrarVacios || c.valor !== "";
        });

        const filasHtml = camposGrupo.length
          ? camposGrupo
              .map(
                (c) => `
              <div class="mea-kv-row">
                <div class="mea-kv-label">${escapeHtml(c.etiqueta)}</div>
                <div class="mea-kv-val ${c.valor === "" ? "is-empty" : ""}">${
                  c.valor === "" ? "—" : escapeHtml(c.valor)
                }</div>
              </div>`
              )
              .join("")
          : '<p class="muted-text">Sin campos informados en este grupo.</p>';

        return `
          <div class="mea-group-box">
            <h3>${escapeHtml(grp.titulo)}</h3>
            <div class="mea-kv-list">${filasHtml}</div>
          </div>`;
      })
      .join("");

    els.meaHeaderGroups.innerHTML = htmlGrupos;
    els.meaHeaderCard.classList.remove("hidden");
  }

  async function cargarBaseDatosSubida() {
    if (!state.uploadedFiles.base) return;
    const formData = new FormData();
    formData.append("archivo_base", state.uploadedFiles.base);

    try {
      const resp = await fetch("/api/base-datos", {
        method: "POST",
        body: formData,
      });
      const data = await resp.json();
      if (!resp.ok) {
        throw new Error(data.error || "No se pudo leer el archivo de base de datos.");
      }
      aplicarCatalogos(data.catalogos);
      hideAlert();
      actualizarEstadoGeneral();
    } catch (err) {
      limpiarCatalogosUI();
      showAlert(err.message, "error");
    }
  }

  async function cargarEncabezadoMeaSubido() {
    if (!state.uploadedFiles.mea) return;
    const formData = new FormData();
    formData.append("archivo_mea", state.uploadedFiles.mea);

    try {
      const resp = await fetch("/api/mea-encabezado", {
        method: "POST",
        body: formData,
      });
      const data = await resp.json();
      if (!resp.ok) {
        throw new Error(data.error || "No se pudo leer el encabezado del archivo .mea.");
      }
      renderEncabezadoMea(data.encabezado);
      hideAlert();
      actualizarEstadoGeneral();
    } catch (err) {
      els.meaHeaderCard.classList.add("hidden");
      showAlert(err.message, "error");
    }
  }

  function actualizarEstadoGeneral() {
    const f = state.uploadedFiles;
    if (f.mea && f.dat && f.base) {
      setStatus("Archivos listos para ejecutar", "ready");
    } else {
      const faltantes = [
        !f.mea ? ".mea" : null,
        !f.dat ? ".dat" : null,
        !f.base ? ".txt" : null,
      ].filter(Boolean);
      setStatus(`Falta seleccionar: ${faltantes.join(", ")}`, "ready");
    }
  }

  function asignarArchivoLocal(tipo, file) {
    const extEsperada = tipo === "base" ? ".txt" : `.${tipo}`;
    if (!file || !file.name.toLowerCase().endsWith(extEsperada)) {
      showAlert(
        `Extensión incorrecta para el archivo seleccionado. Se esperaba ${extEsperada}.`,
        "error"
      );
      return;
    }

    hideAlert();
    state.uploadedFiles[tipo] = file;
    actualizarEstadoArchivo(tipo);
    actualizarEstadoGeneral();

    if (tipo === "base") {
      cargarBaseDatosSubida();
    } else if (tipo === "mea") {
      cargarEncabezadoMeaSubido();
    }
  }

  function limpiarArchivoLocal(tipo) {
    state.uploadedFiles[tipo] = null;
    if (tipo === "mea") {
      els.inputMea.value = "";
      state.encabezadoMea = null;
      els.meaHeaderCard.classList.add("hidden");
    }
    if (tipo === "dat") {
      els.inputDat.value = "";
    }
    if (tipo === "base") {
      els.inputBase.value = "";
      limpiarCatalogosUI();
    }
    actualizarEstadoArchivo(tipo);
    actualizarEstadoGeneral();
  }

  function configurarDropzone(box) {
    const tipo = box.dataset.dropzone;
    box.addEventListener("dragover", (e) => {
      e.preventDefault();
      box.classList.add("drag-over");
    });
    box.addEventListener("dragleave", () => {
      box.classList.remove("drag-over");
    });
    box.addEventListener("drop", (e) => {
      e.preventDefault();
      box.classList.remove("drag-over");
      if (e.dataTransfer && e.dataTransfer.files.length > 0) {
        asignarArchivoLocal(tipo, e.dataTransfer.files[0]);
      }
    });
  }

  function aplicarDefaultsUI(data) {
    const { defaults, opciones } = data;

    poblarSelect(els.selectRango, opciones.rangos, defaults.tipo_rango);
    poblarSelect(els.selectColRs, opciones.columnas, defaults.columna_rs);
    poblarSelect(els.selectColRx, opciones.columnas, defaults.columna_rx);
    poblarSelect(els.selectDmmRs, opciones.dmms, defaults.dmm_rs);
    poblarSelect(els.selectDmmRx, opciones.dmms, defaults.dmm_rx);

    els.inputMuestras.value = defaults.n_muestras;
    els.checkGammaInv.checked = Boolean(defaults.gamma_inv);
    els.checkExtensor.checked = Boolean(defaults.usar_extensor);

    state.uploadedFiles = { mea: null, dat: null, base: null };
    state.encabezadoMea = null;
    els.inputMea.value = "";
    els.inputDat.value = "";
    els.inputBase.value = "";
    els.meaHeaderCard.classList.add("hidden");

    actualizarEstadoArchivo("mea");
    actualizarEstadoArchivo("dat");
    actualizarEstadoArchivo("base");
    limpiarCatalogosUI();
    actualizarEstadoGeneral();
  }

  function obtenerNombreArchivoSubido(tipo) {
    const file = state.uploadedFiles[tipo];
    return file ? `${file.name} (${(file.size / 1024).toFixed(1)} KB)` : "No seleccionado";
  }

  function mostrarPanelRutas() {
    const rangoTxt =
      els.selectRango.options[els.selectRango.selectedIndex]?.textContent || "";
    const colRsTxt =
      els.selectColRs.options[els.selectColRs.selectedIndex]?.textContent || "";
    const colRxTxt =
      els.selectColRx.options[els.selectColRx.selectedIndex]?.textContent || "";

    const items = [
      ["Archivo .mea", obtenerNombreArchivoSubido("mea")],
      ["Archivo .dat", obtenerNombreArchivoSubido("dat")],
      ["Base de datos .txt", obtenerNombreArchivoSubido("base")],
      ["Patrón (Rs)", els.selectPatron.value || "Sin seleccionar"],
      ["Modo de análisis", rangoTxt],
      ["Muestras por medición", els.inputMuestras.value],
      [
        "Sensor Rs",
        `${els.selectSensorRs.value || "Sin seleccionar"} · ${colRsTxt} · ${els.selectDmmRs.value}`,
      ],
      [
        "Sensor Rx",
        `${els.selectSensorRx.value || "Sin seleccionar"} · ${colRxTxt} · ${els.selectDmmRx.value}`,
      ],
      [
        "Conexión en puente",
        els.checkGammaInv.checked
          ? "Rx conectado a Rs (gamma invertido)"
          : "Normal (Patrón en Rs, Mesurando en Rx)",
      ],
      [
        "Extensor 6011D/300",
        els.checkExtensor.checked ? "Habilitado (Sí)" : "Deshabilitado (No)",
      ],
    ];

    els.rutasContenido.innerHTML = items
      .map(
        ([k, v]) => `
        <div class="ruta-item">
          <div class="k">${escapeHtml(k)}</div>
          <div class="v">${escapeHtml(v)}</div>
        </div>`
      )
      .join("");
    els.rutasPanel.classList.remove("hidden");
  }

  function renderDetalleMedicion(indice) {
    const res = state.ultimoResultado;
    if (!res || !res.mediciones.length) return;
    const med = res.mediciones[indice] || res.mediciones[0];

    const bloques = [
      ["Medición #", med.medicion],
      ["Resistencia Media [Ω]", med.resistencia_media.toFixed(11)],
      ["Desvío Estándar", med.desvio_estandar],
      ["Ratio Gamma (Rx/Rs)", med.gamma.toFixed(11)],
      ["Temp. Patrón [°C]", med.temp_rs],
      ["Temp. Mesurando [°C]", med.temp_rx],
      ["Humedad", med.humedad],
      ["Inicio", `${med.fecha_inicio} ${med.hora_inicio}`],
      ["Finalización", `${med.fecha_fin} ${med.hora_fin}`],
    ];

    els.medicionDetalleCard.innerHTML = bloques
      .map(
        ([k, v]) => `
        <div class="spotlight-item">
          <div class="k">${escapeHtml(k)}</div>
          <div class="v">${escapeHtml(v)}</div>
        </div>`
      )
      .join("");

    Array.from(els.tbodyMediciones.querySelectorAll("tr")).forEach((tr, i) => {
      tr.classList.toggle("row-selected", i === indice);
    });
  }

  function renderResultados(data) {
    state.ultimoResultado = data;
    if (data.encabezado_mea && Array.isArray(data.encabezado_mea.campos)) {
      renderEncabezadoMea(data.encabezado_mea);
    }

    const r = data.resumen;
    const incR = data.incertidumbre_resistencia;
    const incTRs = data.incertidumbre_temp_rs;
    const incTRx = data.incertidumbre_temp_rx;

    els.resValorFinal.textContent = `Rx = ${r.rx_redondeado} Ω ± ${r.uc_rx_formateada} Ω (${r.uc_rx_ppm} µΩ/Ω)`;
    els.resSinRedondear.textContent = `Rx sin redondear: ${r.rx_sin_redondear.toFixed(11)} Ω`;

    const metaTiles = [
      ["Resistor Incógnita (Rx)", `${r.rx_model} (Nominal: ${r.rx_nominal} Ω)`],
      ["Resistor Patrón (Rs)", `${r.nombre_patron} (R0 = ${r.patron_r0} Ω)`],
      ["Corriente de medición", `${r.corriente} A`],
      ["Mediciones válidas", `${r.cantidad_mediciones} (de ${r.total_bloques_archivo} bloques)`],
      ["Inicio → Fin", `${r.fecha_inicio} → ${r.fecha_fin}`],
      ["Temp. promedio Patrón (TRp)", `${r.temp_avg_rs} °C ± ${r.u_exp_temp_rs} °C`],
      ["Temp. promedio Mesurando (TRx)", `${r.temp_avg_rx} °C ± ${r.u_exp_temp_rx} °C`],
      ["Humedad ambiente (%)", `${r.humedad_str} ± 10 %`],
    ];

    els.resMetaGrid.innerHTML = metaTiles
      .map(
        ([k, v]) => `
        <div class="meta-tile">
          <div class="meta-tile-label">${escapeHtml(k)}</div>
          <div class="meta-tile-val">${escapeHtml(v)}</div>
        </div>`
      )
      .join("");

    els.tbodyUncR.innerHTML = `
      <tr>
        <td>u1: Ratio γ (Tipo A + Tipo B MI6010)</td>
        <td class="num">${incR.u1.toExponential(6)}</td>
        <td class="num">${escapeHtml(incR.u1_ppm)}</td>
      </tr>
      <tr>
        <td>u2: Calibración patrón Rs</td>
        <td class="num">${incR.u2.toExponential(6)}</td>
        <td class="num">${escapeHtml(incR.u2_ppm)}</td>
      </tr>
      <tr>
        <td>u3: Deriva del patrón (Drift)</td>
        <td class="num">${incR.u3.toExponential(6)}</td>
        <td class="num">${escapeHtml(incR.u3_ppm)}</td>
      </tr>
      <tr class="row-total">
        <td>Uc(Rx) Expandida (k=2)</td>
        <td class="num">${incR.uc_rx.toExponential(6)}</td>
        <td class="num">${escapeHtml(incR.uc_rx_ppm)}</td>
      </tr>
    `;

    const filasTemp = [];
    [
      ["Patrón (Rs)", incTRs],
      ["Mesurando (Rx)", incTRx],
    ].forEach(([etiqueta, info]) => {
      Object.entries(info.contribuciones || {}).forEach(([fuente, val]) => {
        filasTemp.push(`
          <tr>
            <td>${escapeHtml(etiqueta)}</td>
            <td>${escapeHtml(fuente)}</td>
            <td class="num">${Number(val).toFixed(5)}</td>
          </tr>`);
      });
      filasTemp.push(`
        <tr class="row-total">
          <td>${escapeHtml(etiqueta)} Total</td>
          <td>u_c / U(k=2) (T = ${Number(info.temp_c).toFixed(4)} °C)</td>
          <td class="num">${Number(info.u_c).toFixed(5)} / ${Number(info.U_expandida).toFixed(5)}</td>
        </tr>`);
    });
    els.tbodyUncT.innerHTML = filasTemp.join("");

    els.medicionesCountLabel.textContent = `${data.mediciones.length} mediciones procesadas`;
    poblarSelect(
      els.selectMedicion,
      data.mediciones.map((m, idx) => ({
        value: idx,
        label: `Medición ${m.medicion} (${m.fecha_inicio} ${m.hora_inicio})`,
      })),
      0
    );

    els.tbodyMediciones.innerHTML = data.mediciones
      .map(
        (m, idx) => `
        <tr data-med-idx="${idx}">
          <td class="num">${escapeHtml(m.medicion)}</td>
          <td class="num">${m.resistencia_media.toFixed(11)}</td>
          <td class="num">${escapeHtml(m.desvio_estandar)}</td>
          <td class="num">${escapeHtml(m.temp_rs)}</td>
          <td class="num">${escapeHtml(m.temp_rx)}</td>
          <td>${escapeHtml(m.fecha_inicio)} ${escapeHtml(m.hora_inicio)}</td>
          <td>${escapeHtml(m.fecha_fin)} ${escapeHtml(m.hora_fin)}</td>
        </tr>`
      )
      .join("");

    renderDetalleMedicion(0);

    if (data.configuracion.tipo_rango === 1 && data.promedios_dia.length) {
      els.resumenAgrupadoTitulo.textContent = "Promedios por Día (Modo Rango Medio)";
      els.theadAgrupado.innerHTML = `
        <tr>
          <th>Fecha de inicio</th>
          <th class="num">Resistencia promedio por día [Ω]</th>
          <th class="num">Desvío Estándar Muestral</th>
        </tr>`;
      els.tbodyAgrupado.innerHTML = data.promedios_dia
        .map(
          (d) => `
          <tr>
            <td>${escapeHtml(d.fecha_inicio)}</td>
            <td class="num">${d.resistencia_promedio.toFixed(11)}</td>
            <td class="num">${d.desvio_estandar.toExponential(11)}</td>
          </tr>`
        )
        .join("");
      els.resumenAgrupadoCard.classList.remove("hidden");
    } else if (data.configuracion.tipo_rango === 0 && data.promedios_set.length) {
      els.resumenAgrupadoTitulo.textContent = "Promedios por Set (Modo Rango Bajo)";
      els.theadAgrupado.innerHTML = `
        <tr>
          <th>Set</th>
          <th class="num">Resistencia promedio por set [Ω]</th>
          <th class="num">Incertidumbre expandida [Ω]</th>
          <th class="num">Incertidumbre [µΩ/Ω]</th>
        </tr>`;
      els.tbodyAgrupado.innerHTML = data.promedios_set
        .map(
          (s) => `
          <tr>
            <td>Set ${escapeHtml(s.set)}</td>
            <td class="num">${s.resistencia_promedio.toFixed(11)}</td>
            <td class="num">${s.incertidumbre_abs.toExponential(6)}</td>
            <td class="num">${Number(s.incertidumbre_ppm).toFixed(3)}</td>
          </tr>`
        )
        .join("");
      els.resumenAgrupadoCard.classList.remove("hidden");
    } else {
      els.resumenAgrupadoCard.classList.add("hidden");
    }

    els.graficosGrid.innerHTML = data.graficos
      .map(
        (g, idx) => `
        <article class="chart-card">
          <div class="chart-card-head">
            <h3>${escapeHtml(g.titulo)}</h3>
            <div class="chart-actions">
              <button type="button" class="btn btn-secondary btn-zoom" data-chart-idx="${idx}">Ampliar</button>
              <a class="btn btn-secondary" href="${g.data_url}" download="${escapeHtml(g.filename)}">Descargar PNG</a>
            </div>
          </div>
          <img src="${g.data_url}" alt="${escapeHtml(g.titulo)}" data-chart-idx="${idx}">
        </article>`
      )
      .join("");

    els.resultsSection.classList.remove("hidden");
    els.resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function valorInformePdf(valor) {
    if (valor === null || valor === undefined || valor === "") return "—";
    if (typeof valor === "boolean") return valor ? "Sí" : "No";
    return String(valor);
  }

  function tablaInformePdf(encabezados, filas) {
    return `
      <div class="pdf-table-wrap">
        <table>
          <thead><tr>${encabezados.map((h) => `<th>${escapeHtml(h)}</th>`).join("")}</tr></thead>
          <tbody>${filas
            .map(
              (fila) =>
                `<tr>${fila.map((celda) => `<td>${escapeHtml(valorInformePdf(celda))}</td>`).join("")}</tr>`
            )
            .join("")}</tbody>
        </table>
      </div>`;
  }

  function tablaClavesInformePdf(datos) {
    return tablaInformePdf(
      ["Dato", "Valor"],
      Object.entries(datos).map(([clave, valor]) => [clave, valorInformePdf(valor)])
    );
  }

  function construirInformePdf(data) {
    const r = data.resumen;
    const incR = data.incertidumbre_resistencia;
    const incTRs = data.incertidumbre_temp_rs;
    const incTRx = data.incertidumbre_temp_rx;
    const config = data.configuracion;
    const titulos = {
      equipos: "Instrumentos y números de serie",
      ensayo: "Condiciones ambientales y configuración del puente",
      rs: "Patrón (Rs) registrado en .mea",
      rx: "Mesurando (Rx) registrado en .mea",
    };

    const resultadosGenerales = [
      ["Resultado final (k = 2)", `Rx = ${r.rx_redondeado} Ω ± ${r.uc_rx_formateada} Ω (${r.uc_rx_ppm} µΩ/Ω)`],
      ["Rx sin redondear [Ω]", Number(r.rx_sin_redondear).toFixed(11)],
      ["Resistor incógnita (Rx)", `${r.rx_model} (nominal: ${r.rx_nominal} Ω)`],
      ["Resistor patrón (Rs)", `${r.nombre_patron} (R0 = ${r.patron_r0} Ω)`],
      ["Corriente de medición", `${r.corriente} A`],
      ["Mediciones válidas", `${r.cantidad_mediciones} de ${r.total_bloques_archivo} bloques`],
      ["Inicio del ensayo", r.fecha_inicio],
      ["Fin del ensayo", r.fecha_fin],
      ["Temperatura promedio del patrón", `${r.temp_avg_rs} °C ± ${r.u_exp_temp_rs} °C (k = 2)`],
      ["Temperatura promedio del mesurando", `${r.temp_avg_rx} °C ± ${r.u_exp_temp_rx} °C (k = 2)`],
      ["Humedad ambiente", `${r.humedad_str} ± 10 %`],
    ];
    const incertidumbreResistencia = [
      ["u1: Ratio γ (Tipo A + Tipo B MI6010)", incR.u1, incR.u1_ppm],
      ["u2: Calibración patrón Rs", incR.u2, incR.u2_ppm],
      ["u3: Deriva del patrón (Drift)", incR.u3, incR.u3_ppm],
      ["Uc(Rx) expandida (k = 2)", incR.uc_rx, incR.uc_rx_ppm],
    ].map(([componente, ohm, ppm]) => [componente, Number(ohm).toExponential(6), ppm]);
    const filasTemperatura = [];
    [
      ["Patrón (Rs)", incTRs],
      ["Mesurando (Rx)", incTRx],
    ].forEach(([etiqueta, info]) => {
      Object.entries(info.contribuciones || {}).forEach(([fuente, valor]) => {
        filasTemperatura.push([etiqueta, fuente, Number(valor).toFixed(5)]);
      });
      filasTemperatura.push([
        etiqueta,
        `Total u_c / U (k = 2), T = ${Number(info.temp_c).toFixed(4)} °C`,
        `${Number(info.u_c).toFixed(5)} / ${Number(info.U_expandida).toFixed(5)} °C`,
      ]);
    });

    const filasMediciones = (data.mediciones || []).map((m) => [
      m.medicion,
      Number(m.resistencia_media).toFixed(11),
      m.desvio_estandar,
      m.temp_rs,
      m.temp_rx,
      Number(m.gamma).toExponential(11),
      Number(m.u_std_gamma).toExponential(6),
      m.humedad,
      `${m.fecha_inicio} ${m.hora_inicio}`,
      `${m.fecha_fin} ${m.hora_fin}`,
    ]);

    let resumenAgrupado = "";
    if (config.tipo_rango === 1 && data.promedios_dia.length) {
      resumenAgrupado = `
        <h3>Promedios por día (Rango Medio)</h3>
        ${tablaInformePdf(
          ["Fecha de inicio", "Resistencia promedio [Ω]", "Desvío estándar muestral [Ω]"],
          data.promedios_dia.map((d) => [
            d.fecha_inicio,
            Number(d.resistencia_promedio).toFixed(11),
            Number(d.desvio_estandar).toExponential(11),
          ])
        )}`;
    } else if (config.tipo_rango === 0 && data.promedios_set.length) {
      resumenAgrupado = `
        <h3>Promedios por set (Rango Bajo)</h3>
        ${tablaInformePdf(
          ["Set", "Resistencia promedio [Ω]", "Incertidumbre expandida [Ω]", "Incertidumbre [µΩ/Ω]"],
          data.promedios_set.map((s) => [
            `Set ${s.set}`,
            Number(s.resistencia_promedio).toFixed(11),
            Number(s.incertidumbre_abs).toExponential(6),
            Number(s.incertidumbre_ppm).toFixed(3),
          ])
        )}`;
    }

    const configuracionInstrumental = {
      "Archivo de mediciones": config.archivo_mea,
      "Archivo de temperaturas": config.archivo_dat,
      "Base de datos": config.archivo_base,
      "Modo de rango": config.tipo_rango === 1 ? "Rango Medio" : "Rango Bajo",
      "Muestras para estadística": config.n_muestras,
      "Rx conectado como Rs (γ invertido)": config.gamma_inv,
      "Extensor 6011D/300 utilizado": config.usar_extensor,
      "Sensor Rs": config.sensor_rs,
      "Columna .dat para Rs": config.columna_rs,
      "Multímetro Rs": config.dmm_rs,
      "Sensor Rx": config.sensor_rx,
      "Columna .dat para Rx": config.columna_rx,
      "Multímetro Rx": config.dmm_rx,
    };

    const encabezado = data.encabezado_mea || {};
    const camposEncabezado = encabezado.campos || [];
    const gruposEncabezado = ["equipos", "ensayo", "rs", "rx"]
      .map((grupo) => {
        const campos = camposEncabezado.filter((campo) => campo.grupo === grupo);
        if (!campos.length) return "";
        return `<h3>${escapeHtml(titulos[grupo])}</h3>${tablaInformePdf(
          ["Campo", "Valor"],
          campos.map((campo) => [campo.etiqueta, campo.valor === "" ? "No informado" : campo.valor])
        )}`;
      })
      .join("");

    const instrumental = data.instrumental || {};
    const detalleEquipo = [
      ["Patrón seleccionado", instrumental.patron],
      ["Sensor Rs seleccionado", instrumental.sensor_rs],
      ["Sensor Rx seleccionado", instrumental.sensor_rx],
    ]
      .map(([titulo, equipo]) =>
        equipo
          ? `<h3>${escapeHtml(titulo)}</h3>${tablaClavesInformePdf(equipo)}`
          : ""
      )
      .join("");

    const graficos = (data.graficos || [])
      .map(
        (grafico) => `
          <figure class="pdf-chart">
            <figcaption>${escapeHtml(grafico.titulo)}</figcaption>
            <img src="${escapeHtml(grafico.data_url)}" alt="${escapeHtml(grafico.titulo)}">
          </figure>`
      )
      .join("");

    const encabezadoInforme = `
      <header class="pdf-report-header">
        <h1>Informe de análisis de resistencia eléctrica</h1>
        <p>INTI · Generado el ${escapeHtml(new Date().toLocaleString("es-AR"))}</p>
        ${encabezado.software ? `<p>${escapeHtml(encabezado.software)}${encabezado.reporte ? ` · ${escapeHtml(encabezado.reporte)}` : ""}</p>` : ""}
      </header>`;

    return `
      ${encabezadoInforme}
      <section class="pdf-section">
        <h2>1. Resultados generales</h2>
        ${tablaInformePdf(["Resultado", "Valor"], resultadosGenerales)}
        <h3>Presupuesto de incertidumbre de resistencia (Rx)</h3>
        ${tablaInformePdf(["Componente", "Estándar u [Ω]", "Contribución [µΩ/Ω]"], incertidumbreResistencia)}
        <h3>Presupuesto de incertidumbre de temperatura</h3>
        ${tablaInformePdf(["Sonda", "Fuente / resultado", "u [°C]"], filasTemperatura)}
      </section>
      <section class="pdf-section">
        <h2>2. Tabla de mediciones</h2>
        <p>${data.mediciones.length} mediciones procesadas. Se incluyen resistencia, temperaturas, gamma, incertidumbre de gamma, humedad y marcas temporales.</p>
        ${tablaInformePdf(
          ["Medición", "R media [Ω]", "Desvío estándar [Ω]", "T patrón [°C]", "T mesurando [°C]", "γ", "u(γ)", "Humedad", "Inicio", "Finalización"],
          filasMediciones
        )}
        ${resumenAgrupado}
      </section>
      <section class="pdf-section">
        <h2>3. Gráficos del ensayo</h2>
        ${graficos || "<p>No se generaron gráficos para este análisis.</p>"}
      </section>
      <section class="pdf-section">
        <h2>4. Instrumental y datos de configuración</h2>
        <h3>Configuración utilizada en el análisis</h3>
        ${tablaClavesInformePdf(configuracionInstrumental)}
        ${detalleEquipo}
        <h3>Información técnica completa del archivo .mea</h3>
        ${camposEncabezado
          ? gruposEncabezado || "<p>El archivo no contiene campos técnicos de encabezado.</p>"
          : "<p>No hay información de encabezado .mea disponible.</p>"}
      </section>`;
  }

  function nombreArchivoInforme(resumen) {
    const rx = `${valorInformePdf(resumen.rx_model).trim()} / ${valorInformePdf(resumen.rx_id).trim()}`.trim();
    const rs = `${valorInformePdf(resumen.rs_model).trim()} / ${valorInformePdf(resumen.rs_id).trim()}`.trim();
    const corriente = valorInformePdf(resumen.corriente).trim();
    const fechaHoraInicial = valorInformePdf(resumen.fecha_inicio)
      .replace(/[<>:"/\\|?*\u0000-\u001F]/g, "-")
      .replace(/\s+/g, " ")
      .trim();

    return `${rx} vs ${rs} a ${corriente} A - ${fechaHoraInicial}`;
  }

  function guardarInformePdf() {
    if (!state.ultimoResultado) {
      showAlert("Ejecute primero el análisis para generar el informe PDF.", "error");
      return;
    }

    const tituloOriginal = document.title;
    document.title = nombreArchivoInforme(state.ultimoResultado.resumen);
    const informe = document.createElement("div");
    informe.id = "pdf-report";
    informe.className = "hidden";
    informe.innerHTML = construirInformePdf(state.ultimoResultado);
    document.body.appendChild(informe);

    const limpiarInforme = () => {
      informe.remove();
      document.title = tituloOriginal;
      window.removeEventListener("afterprint", limpiarInforme);
    };
    window.addEventListener("afterprint", limpiarInforme, { once: true });

    try {
      window.print();
    } catch (error) {
      limpiarInforme();
      showAlert(`No se pudo abrir la impresión del informe: ${error.message}`, "error");
    }
  }

  function abrirModalGrafico(idx) {
    const g = state.ultimoResultado?.graficos?.[idx];
    if (!g) return;
    els.modalTitle.textContent = g.titulo;
    els.modalImg.src = g.data_url;
    els.chartModal.classList.remove("hidden");
  }

  function cerrarModalGrafico() {
    els.chartModal.classList.add("hidden");
    els.modalImg.src = "";
  }

  async function ejecutarAnalisis(event) {
    event.preventDefault();
    hideAlert();

    if (!state.uploadedFiles.mea || !state.uploadedFiles.dat || !state.uploadedFiles.base) {
      showAlert("Debe seleccionar los tres archivos (.mea, .dat y Base .txt) antes de ejecutar.", "error");
      return;
    }

    if (!els.selectPatron.value || !els.selectSensorRs.value || !els.selectSensorRx.value) {
      showAlert("Debe seleccionar el patrón y los sensores de temperatura desde los desplegables.", "error");
      return;
    }

    const nMuestras = parseInt(els.inputMuestras.value, 10);
    if (!Number.isInteger(nMuestras) || nMuestras < 1) {
      showAlert("Ingrese una cantidad válida de muestras (entero mayor o igual a 1).", "error");
      return;
    }

    const formData = new FormData();
    formData.append("archivo_mea", state.uploadedFiles.mea);
    formData.append("archivo_dat", state.uploadedFiles.dat);
    formData.append("archivo_base", state.uploadedFiles.base);

    formData.append("nombre_patron", els.selectPatron.value);
    formData.append("sensor_rs", els.selectSensorRs.value);
    formData.append("columna_rs", els.selectColRs.value);
    formData.append("dmm_rs", els.selectDmmRs.value);
    formData.append("sensor_rx", els.selectSensorRx.value);
    formData.append("columna_rx", els.selectColRx.value);
    formData.append("dmm_rx", els.selectDmmRx.value);
    formData.append("tipo_rango", els.selectRango.value);
    formData.append("n_muestras", String(nMuestras));
    formData.append("gamma_inv", els.checkGammaInv.checked ? "true" : "false");
    formData.append("usar_extensor", els.checkExtensor.checked ? "true" : "false");

    els.btnEjecutar.disabled = true;
    els.runSpinner.classList.remove("hidden");
    els.runLabel.textContent = "Procesando mediciones...";
    setStatus("Ejecutando análisis...", "running");

    try {
      const resp = await fetch("/api/analizar", {
        method: "POST",
        body: formData,
      });
      const data = await resp.json();
      if (!resp.ok) {
        throw new Error(data.error || "Error al ejecutar el análisis.");
      }
      renderResultados(data);
      setStatus("Análisis completado", "ok");
    } catch (err) {
      showAlert(err.message, "error");
      setStatus("Error en análisis", "error");
    } finally {
      els.btnEjecutar.disabled = false;
      els.runSpinner.classList.add("hidden");
      els.runLabel.textContent = "Confirmar y Ejecutar Análisis";
    }
  }

  async function inicializar() {
    try {
      const resp = await fetch("/api/defaults");
      const data = await resp.json();
      if (!resp.ok) {
        throw new Error(data.error || "Error cargando configuración inicial.");
      }
      state.defaultsData = data;
      aplicarDefaultsUI(data);
    } catch (err) {
      showAlert(err.message, "error");
      setStatus("Sin conexión con backend", "error");
    }
  }

  // Event listeners
  els.alertClose.addEventListener("click", hideAlert);

  els.inputMea.addEventListener("change", (e) => {
    if (e.target.files.length) asignarArchivoLocal("mea", e.target.files[0]);
  });
  els.inputDat.addEventListener("change", (e) => {
    if (e.target.files.length) asignarArchivoLocal("dat", e.target.files[0]);
  });
  els.inputBase.addEventListener("change", (e) => {
    if (e.target.files.length) asignarArchivoLocal("base", e.target.files[0]);
  });

  els.clearMea.addEventListener("click", () => limpiarArchivoLocal("mea"));
  els.clearDat.addEventListener("click", () => limpiarArchivoLocal("dat"));
  els.clearBase.addEventListener("click", () => limpiarArchivoLocal("base"));

  document.querySelectorAll("[data-dropzone]").forEach(configurarDropzone);

  els.checkMeaVacios.addEventListener("change", () => {
    if (state.encabezadoMea) renderEncabezadoMea(state.encabezadoMea);
  });

  els.selectPatron.addEventListener("change", actualizarMetadatosSeleccion);
  els.selectSensorRs.addEventListener("change", actualizarMetadatosSeleccion);
  els.selectSensorRx.addEventListener("change", actualizarMetadatosSeleccion);

  els.btnConsultarRutas.addEventListener("click", mostrarPanelRutas);
  els.btnCerrarRutas.addEventListener("click", () => els.rutasPanel.classList.add("hidden"));

  els.btnReset.addEventListener("click", () => {
    if (state.defaultsData) {
      aplicarDefaultsUI(state.defaultsData);
      hideAlert();
      els.rutasPanel.classList.add("hidden");
    }
  });

  els.form.addEventListener("submit", ejecutarAnalisis);
  els.btnExportPdf.addEventListener("click", guardarInformePdf);

  els.selectMedicion.addEventListener("change", (e) => {
    renderDetalleMedicion(parseInt(e.target.value, 10) || 0);
  });

  els.tbodyMediciones.addEventListener("click", (e) => {
    const tr = e.target.closest("tr[data-med-idx]");
    if (!tr) return;
    const idx = parseInt(tr.dataset.medIdx, 10);
    els.selectMedicion.value = String(idx);
    renderDetalleMedicion(idx);
  });

  els.graficosGrid.addEventListener("click", (e) => {
    const target = e.target.closest("[data-chart-idx]");
    if (!target) return;
    abrirModalGrafico(parseInt(target.dataset.chartIdx, 10));
  });

  els.modalBackdrop.addEventListener("click", cerrarModalGrafico);
  els.modalClose.addEventListener("click", cerrarModalGrafico);
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !els.chartModal.classList.contains("hidden")) {
      cerrarModalGrafico();
    }
  });

  inicializar();
})();
