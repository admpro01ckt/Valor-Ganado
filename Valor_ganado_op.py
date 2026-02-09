import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from io import BytesIO

# --- 1. CONFIGURACIÓN DE PÁGINA ---
st.set_page_config(page_title="Tablero EVM - Pro", layout="wide")

# --- 2. PALETA DE COLORES PASTEL ---
C_SPI_BARRA = '#A0C4FF'   # Azul Pastel
C_CPI_LINEA = '#FFADAD'   # Rojo Suave
C_META = '#555555'        # Gris Oscuro
C_BAC = '#BDB2FF'         # Morado Pastel
C_EAC_BAD = '#FFD6A5'     # Naranja (Sobrecosto)
C_EAC_GOOD = '#CAFFBF'    # Verde (Ahorro)
C_TCPI = '#FDFFB6'        # Amarillo Pastel
C_AZUL_FUERTE = '#1f77b4' 
C_NARANJA_FUERTE = '#ff7f0e'

# --- 3. ESTILOS CSS (IMPRESIÓN Y DISEÑO) ---
st.markdown("""
<style>
    /* Ocultar interfaz de Streamlit al imprimir */
    @media print {
        .stApp > header {display: none !important;}
        section[data-testid="stSidebar"] {display: none !important;}
        .stButton, .stDownloadButton {display: none !important;}
        .block-container {
            padding-top: 0rem !important;
            padding-left: 1rem !important;
            padding-right: 1rem !important;
            max-width: 100% !important;
        }
        /* Forzar fondo de gráficos al imprimir */
        .plot-container {
            break-inside: avoid;
        }
    }
    
    /* CLASE MAESTRA PARA EVITAR CORTES EN PDF */
    .print-container {
        border: 1px solid #f0f0f0;
        padding: 15px;
        margin-bottom: 20px;
        border-radius: 10px;
        background-color: white;
        break-inside: avoid !important;      /* Evita partir el bloque */
        page-break-inside: avoid !important; /* Refuerzo para navegadores viejos */
        display: block;
    }
    
    /* Estilos de Tarjetas de Métricas */
    .metric-card-good {
        background-color: #D4EDDA; color: #155724; padding: 12px; border-radius: 5px; 
        border-left: 6px solid #28a745; margin-bottom: 10px; font-size: 14px; line-height: 1.4;
    }
    .metric-card-bad {
        background-color: #F8D7DA; color: #721c24; padding: 12px; border-radius: 5px; 
        border-left: 6px solid #dc3545; margin-bottom: 10px; font-size: 14px; line-height: 1.4;
    }
    .metric-value {font-size: 28px; font-weight: bold; margin-bottom: 5px;}
    .metric-label {font-size: 14px; color: #666; font-weight: 600; text-transform: uppercase;}
    
    /* Cajas de Análisis de Dashboards */
    .analysis-box {
        background-color: #f8f9fa;
        padding: 15px;
        border-radius: 8px;
        font-size: 15px;
        margin-top: 15px;
        border: 1px solid #e9ecef;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        line-height: 1.5;
    }
</style>
""", unsafe_allow_html=True)

# --- 4. BARRA LATERAL ---
with st.sidebar:
    st.header("⚙️ Configuración")
    bac = st.number_input("Presupuesto Total (BAC)", value=1899371.49, format="%.2f")
    planned_duration = st.number_input("Duración Planeada (Semanas)", value=7, step=1)
    st.markdown("---")
    st.info("🖨️ **Para Imprimir:** Activa 'Vista PDF', Ctrl+P y elige **'Horizontal'**. Los gráficos no se cortarán.")

# --- 5. CABECERA ---
col_h1, col_h2 = st.columns([5, 1])
with col_h1:
    st.title("🏗️ Tablero Maestro: Control de Proyectos (EVM)")
with col_h2:
    print_mode = st.checkbox("🖨️ Vista PDF")

if print_mode:
    st.markdown("""<style>section[data-testid="stSidebar"] {display: none !important;} div.block-container {padding-top: 1rem;}</style>""", unsafe_allow_html=True)

# --- 6. PROCESAMIENTO ---
if not print_mode:
    st.subheader("1. Ingesta de Datos Semanales")

default_data = {
    "Semana": [1, 2, 3],
    "PV (Planificado)": [200000.000, 300000.000, 314725.000],
    "EV (Ejecutado)": [180000.000, 290000.000, 304667.740],
    "AC (Costo Real)": [190000.000, 310000.000, 473382.210]
}

df_input = pd.DataFrame(default_data)
edited_df = st.data_editor(df_input, num_rows="dynamic", use_container_width=True)

if not edited_df.empty:
    df_c = edited_df.sort_values("Semana").copy()
    df_c["PV_Cum"] = df_c["PV (Planificado)"].cumsum()
    df_c["EV_Cum"] = df_c["EV (Ejecutado)"].cumsum()
    df_c["AC_Cum"] = df_c["AC (Costo Real)"].cumsum()
    
    # Históricos
    df_c["CPI"] = df_c.apply(lambda x: x["EV_Cum"] / x["AC_Cum"] if x["AC_Cum"] != 0 else 0, axis=1)
    df_c["SPI"] = df_c.apply(lambda x: x["EV_Cum"] / x["PV_Cum"] if x["PV_Cum"] != 0 else 0, axis=1)
    df_c["TCPI_Hist"] = df_c.apply(lambda x: (bac - x["EV_Cum"]) / (bac - x["AC_Cum"]) if (bac - x["AC_Cum"]) != 0 else 0, axis=1)

    # Datos Actuales
    last = df_c.iloc[-1]
    curr_w = last["Semana"]
    pv, ev, ac = last["PV_Cum"], last["EV_Cum"], last["AC_Cum"]
    cpi, spi = last["CPI"], last["SPI"]

    # Métricas
    cv = ev - ac
    sv = ev - pv
    eac = bac / cpi if cpi != 0 else bac
    vac = bac - eac
    tcpi = (bac - ev) / (bac - ac) if (bac - ac) != 0 else 0
    
    avg_planned = bac / planned_duration
    earned_schedule = ev / avg_planned if avg_planned != 0 else 0
    time_variance_weeks = earned_schedule - curr_w
    time_variance_days = time_variance_weeks * 7
    projected_duration = planned_duration / spi if spi != 0 else planned_duration

    # --- 7. TARJETAS MÉTRICAS (INTERPRETACIONES DETALLADAS) ---
    st.markdown("---")
    st.header(f"📊 Reporte de Salud - Semana {int(curr_w)}")

    def render_kpi(label, value, prefix="", suffix="", is_good=True, interpretation=""):
        style_class = "metric-card-good" if is_good else "metric-card-bad"
        st.markdown(f"""
        <div style="margin-bottom: 5px;"><div class="metric-label">{label}</div><div class="metric-value">{prefix}{value}{suffix}</div></div>
        <div class="{style_class}"><b>Interpretación:</b> {interpretation}</div>
        """, unsafe_allow_html=True)

    # Fila 1: Costos
    c1, c2, c3, c4 = st.columns(4)
    with c1: # CV
        is_good = cv >= 0
        interp = f"Eficiencia positiva. Hemos gastado ${abs(cv):,.0f} MENOS de lo presupuestado para el trabajo realizado." if is_good else f"Sobrepaso de costos. Hemos gastado **${abs(cv):,.0f} más** de lo que realmente hemos producido en obra."
        render_kpi("CV (Variación Costo)", f"{cv:,.2f}", "$", "", is_good, interp)
    with c2: # CPI
        is_good = cpi >= 1
        interp = f"Alta productividad. Por cada $1 invertido, el proyecto está generando ${cpi:.2f} de valor real." if is_good else f"Ineficiencia financiera. Por cada **$1 gastado**, realmente solo estamos recibiendo **${cpi:.2f}** de valor en obra."
        render_kpi("CPI (Desempeño Costo)", f"{cpi:.3f}", "", "", is_good, interp)
    with c3: # EAC
        is_good = eac <= bac
        diff = abs(bac - eac)
        interp = f"Control exitoso. Se proyecta finalizar el proyecto con un ahorro total de ${diff:,.0f}." if is_good else f"Alerta presupuestal. Al ritmo actual de gasto, el proyecto costará **${diff:,.0f} EXTRA** por encima del contrato original."
        render_kpi("EAC (Estimado al Cierre)", f"{eac:,.0f}", "$", "", is_good, interp)
    with c4: # VAC
        is_good = vac >= 0
        interp = "Pronóstico favorable: El proyecto terminará con dinero a favor en caja (Superávit)." if is_good else "Pronóstico negativo: El proyecto terminará con números rojos (Déficit) si no se corrige el rumbo."
        render_kpi("VAC (Variación al Cierre)", f"{vac:,.0f}", "$", "", is_good, interp)

    # Fila 2: Tiempo
    t1, t2, t3, t4 = st.columns(4)
    with t1: # SV
        is_good = sv >= 0
        interp = f"Adelanto volumétrico. Hemos ejecutado ${abs(sv):,.0f} más de obra de lo que indicaba el cronograma." if is_good else f"Retraso volumétrico. Nos falta ejecutar **${abs(sv):,.0f}** de obra que, según el plan, ya debería estar hecha."
        render_kpi("SV (Variación Cronograma)", f"{sv:,.2f}", "$", "", is_good, interp)
    with t2: # SPI
        is_good = spi >= 1
        interp = f"Velocidad óptima. El equipo trabaja al {spi*100:.1f}% de la velocidad requerida." if is_good else f"Ritmo lento. El equipo está trabajando al **{spi*100:.1f}%** de la velocidad necesaria para cumplir el plan."
        render_kpi("SPI (Desempeño Cronograma)", f"{spi:.3f}", "", "", is_good, interp)
    with t3: # ES
        is_good = time_variance_weeks >= 0
        interp = f"El volumen físico ejecutado corresponde a lo que debíamos tener en la semana {earned_schedule:.2f}."
        render_kpi("Programación Ganada", f"{earned_schedule:.2f}", "", " Sem", is_good, interp)
    with t4: # Time Variance
        is_good = time_variance_days >= 0
        status = "ADELANTO" if is_good else "RETRASO"
        interp = f"En términos de tiempo calendario, tenemos un **{status} real de {abs(time_variance_days):.1f} días** respecto a la fecha de hoy."
        render_kpi("Desviación Tiempo", f"{time_variance_days:.1f}", "", " Días", is_good, interp)

    # Fila 3: Futuro
    e1, e2 = st.columns(2)
    with e1:
        is_good = tcpi <= 1
        interp = f"Meta alcanzable. Con el saldo restante, solo necesitamos una eficiencia del {tcpi:.2f} para cumplir." if is_good else f"Misión Crítica. Para no perder dinero, el equipo debe trabajar al **{tcpi:.2f} ({(tcpi-1)*100:.0f}% extra)** de eficiencia de aquí al final."
        render_kpi("TCPI (Eficiencia Necesaria)", f"{tcpi:.3f}", "", "", is_good, interp)
    with e2:
         render_kpi("Duración Proyectada", f"{projected_duration:.1f}", "", " Semanas", projected_duration<=planned_duration, f"Original: {planned_duration} semanas. Se estima entregar en la semana {projected_duration:.1f}.")


    # --- 8. DASHBOARDS GRÁFICOS (ANTI-CORTE PDF) ---
    st.markdown("---")
    st.header("📉 Dashboards de Control")

    # Contenedor 1 y 2
    c_dash1, c_dash2 = st.columns(2)

    with c_dash1:
        st.markdown('<div class="print-container">', unsafe_allow_html=True) # INICIO BLOQUE INDIVISIBLE
        st.subheader("💰 1. Presupuesto vs Proyección")
        
        # BARRAS HORIZONTALES (Chart solicitado)
        fig_bac = go.Figure()
        color_eac = C_EAC_GOOD if eac <= bac else C_EAC_BAD
        fig_bac.add_trace(go.Bar(
            y=['Proyectado (EAC)', 'Planificado (BAC)'], x=[eac, bac], orientation='h',
            marker_color=[color_eac, C_BAC], text=[f"${eac:,.0f}", f"${bac:,.0f}"],
            textposition='auto', insidetextanchor='middle', textfont=dict(size=16, color='black')
        ))
        fig_bac.update_layout(height=350, margin=dict(t=30, b=20, l=0, r=0))
        st.plotly_chart(fig_bac, use_container_width=True)
        
        # INTERPRETACIÓN DETALLADA
        diff_val = bac - eac
        color_txt = "red" if diff_val < 0 else "green"
        txt_status = "PÉRDIDA proyectada" if diff_val < 0 else "AHORRO proyectado"
        st.markdown(f"""<div class="analysis-box"><b>Análisis Financiero:</b> El presupuesto contractual firmado es de <b>${bac:,.2f}</b>. 
        Sin embargo, basándonos en el gasto actual, proyectamos un cierre en <b>${eac:,.2f}</b>. 
        Esto representa una <span style="color:{color_txt};font-weight:bold;">{txt_status} de ${abs(diff_val):,.2f}</span> al finalizar la obra.</div>""", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True) # FIN BLOQUE

    with c_dash2:
        st.markdown('<div class="print-container">', unsafe_allow_html=True) # INICIO BLOQUE INDIVISIBLE
        st.subheader("⚡ 2. Reto de Eficiencia (Evolución)")
        
        # LINEAS (Chart solicitado)
        fig_eff = go.Figure()
        fig_eff.add_trace(go.Scatter(x=df_c["Semana"], y=df_c["CPI"], name='Eficiencia Actual (CPI)', line=dict(color=C_AZUL_FUERTE, width=4), mode='lines+markers+text', text=df_c["CPI"].apply(lambda x: f"{x:.2f}"), textposition='top center'))
        fig_eff.add_trace(go.Scatter(x=df_c["Semana"], y=df_c["TCPI_Hist"], name='Eficiencia Necesaria (TCPI)', line=dict(color=C_NARANJA_FUERTE, width=4), mode='lines+markers+text', text=df_c["TCPI_Hist"].apply(lambda x: f"{x:.2f}"), textposition='bottom center'))
        fig_eff.update_layout(height=350, margin=dict(t=30, b=20, l=0, r=0), legend=dict(orientation="h", y=1.1))
        st.plotly_chart(fig_eff, use_container_width=True)

        # INTERPRETACIÓN DETALLADA
        gap_eff = cpi - tcpi
        color_eff = "green" if gap_eff >= 0 else "red"
        txt_gap = "SUPERIOR" if gap_eff >= 0 else "INFERIOR"
        txt_adv = "el proyecto es viable manteniendo el ritmo actual" if gap_eff >= 0 else "el proyecto se está volviendo inalcanzable; se requiere una mejora drástica inmediata"
        st.markdown(f"""<div class="analysis-box"><b>Análisis de Rendimiento:</b> La línea azul muestra tu eficiencia real ({cpi:.2f}), la cual es <span style="color:{color_eff};font-weight:bold;">{txt_gap}</span> 
        a la línea naranja ({tcpi:.2f}) que marca lo necesario para salvar el presupuesto. Esto indica que {txt_adv}.</div>""", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True) # FIN BLOQUE

    # Contenedor 3 y 4
    c_dash3, c_dash4 = st.columns(2)

    with c_dash3:
        st.markdown('<div class="print-container">', unsafe_allow_html=True)
        st.subheader("📈 3. Curva S (Evolución)")
        fig_s = go.Figure()
        fig_s.add_trace(go.Scatter(x=df_c["Semana"], y=df_c["PV_Cum"], name='PV (Planificado)', line=dict(color='gray', dash='dot')))
        fig_s.add_trace(go.Scatter(x=df_c["Semana"], y=df_c["EV_Cum"], name='EV (Ganado)', line=dict(color=C_EAC_GOOD, width=4)))
        fig_s.add_trace(go.Scatter(x=df_c["Semana"], y=df_c["AC_Cum"], name='AC (Costo Real)', line=dict(color=C_CPI_LINEA, width=4)))
        fig_s.update_layout(hovermode="x unified", height=350, margin=dict(t=30, b=20, l=0, r=0), legend=dict(orientation="h", y=1.1))
        st.plotly_chart(fig_s, use_container_width=True)
        
        # INTERPRETACIÓN DETALLADA
        var_costo = ev - ac
        var_cron = ev - pv
        c_txt_costo = "green" if var_costo >= 0 else "red"
        c_txt_cron = "green" if var_cron >= 0 else "red"
        txt_costo_s = "AHORRO" if var_costo >= 0 else "SOBRECOSTO"
        txt_cron_s = "ADELANTO" if var_cron >= 0 else "RETRASO"
        st.markdown(f"""<div class="analysis-box"><b>Análisis de Curva S:</b> 
        Financieramente (EV vs AC), existe un <span style="color:{c_txt_costo};font-weight:bold;">{txt_costo_s} acumulado de ${abs(var_costo):,.2f}</span>. 
        En cronograma (EV vs PV), la obra tiene un <span style="color:{c_txt_cron};font-weight:bold;">{txt_cron_s} valorizado en ${abs(var_cron):,.2f}</span>.</div>""", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with c_dash4:
        st.markdown('<div class="print-container">', unsafe_allow_html=True)
        st.subheader("🎯 4. Tendencia de Desempeño")
        fig_combo = go.Figure()
        fig_combo.add_trace(go.Bar(x=df_c["Semana"], y=df_c["SPI"], name='SPI', marker_color=C_SPI_BARRA, text=df_c["SPI"].apply(lambda x: f"{x:.2f}"), textposition='auto', insidetextanchor='middle'))
        fig_combo.add_trace(go.Scatter(x=df_c["Semana"], y=df_c["CPI"], name='CPI', mode='lines+markers+text', line=dict(color=C_CPI_LINEA, width=4), marker=dict(size=10), text=df_c["CPI"].apply(lambda x: f"{x:.2f}"), textposition='top center'))
        fig_combo.add_trace(go.Scatter(x=df_c["Semana"], y=[1]*len(df_c), name='Meta', mode='lines', line=dict(color=C_META, width=2, dash='dash')))
        fig_combo.update_layout(height=350, margin=dict(t=30, b=20, l=0, r=0), legend=dict(orientation="h", y=1.1))
        st.plotly_chart(fig_combo, use_container_width=True)

        # INTERPRETACIÓN DETALLADA
        spi_trend = "MEJORANDO" if len(df_c) > 1 and df_c.iloc[-1]["SPI"] > df_c.iloc[-2]["SPI"] else "EMPEORANDO"
        c_spi = "green" if spi >= 1 else "red"
        st.markdown(f"""<div class="analysis-box"><b>Análisis de Tendencia:</b> 
        La velocidad del equipo (Barras Azules) está <span style="font-weight:bold;">{spi_trend}</span> semana a semana. 
        Actualmente trabajas al <span style="color:{c_spi};font-weight:bold;">{spi*100:.1f}%</span> de la velocidad planificada, mientras que la línea roja indica si estás gastando bien o mal.</div>""", unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # --- 9. EXPORTAR ---
    st.markdown("---")
    output = BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df_c.to_excel(writer, index=False, sheet_name='Datos_EVM')
    if not print_mode:
        st.download_button("📥 Descargar Excel", output.getvalue(), f'Reporte_EVM_Semana_{int(curr_w)}.xlsx')

else:
    st.info("👋 Ingresa datos para ver el tablero.")