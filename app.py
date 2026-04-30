import streamlit as st
import pandas as pd
import unicodedata
import plotly.express as px

# Configuración de la página
st.set_page_config(page_title="Análisis Agrícola 2019-2024", layout="wide")

def quitar_tildes(texto):
    """Función auxiliar para quitar tildes y facilitar la búsqueda"""
    if pd.isna(texto):
        return texto
    texto = str(texto)
    return ''.join(c for c in unicodedata.normalize('NFD', texto)
                  if unicodedata.category(c) != 'Mn').lower().strip()

@st.cache_data
def cargar_datos(file):
    """Carga y limpia la base de datos"""
    df = pd.read_excel(file)
    
    # Limpiar columnas numéricas
    cols_numericas = ['Área sembrada (ha)', 'Área cosechada (ha)', 'Producción (t)']
    for col in cols_numericas:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
            
    # Crear columnas auxiliares para búsqueda interna
    if 'Departamento' in df.columns and 'Cultivo' in df.columns:
        df['Busqueda_Depto'] = df['Departamento'].apply(quitar_tildes)
        df['Busqueda_Cultivo'] = df['Cultivo'].apply(quitar_tildes)
        
    return df

def main():
    st.title("📊 Sistema de Consulta Agrícola")
    st.markdown("""
    Esta aplicación permite analizar el comportamiento de diferentes cultivos por departamento 
    basado en la base de datos agrícola 2019-2024.
    """)

    # --- CARGA DE ARCHIVO ---
    st.sidebar.header("Configuración")
    archivo_subido = st.sidebar.file_uploader("Carga tu archivo Excel", type=["xlsx"])
    
    # Intento de cargar archivo por defecto si no hay uno subido
    nombre_archivo_defecto = "20250617_BaseAgricola20192024 (1).xlsx"
    
    df = None
    if archivo_subido is not None:
        df = cargar_datos(archivo_subido)
    else:
        try:
            df = cargar_datos(nombre_archivo_defecto)
            st.info(f"Usando archivo local: {nombre_archivo_defecto}")
        except:
            st.warning("⚠️ Por favor, sube el archivo Excel para comenzar.")
            return

    if df is not None:
        # --- FILTROS ---
        st.sidebar.subheader("Filtros de búsqueda")
        
        # Obtener listas únicas para los selectores
        departamentos = sorted(df['Departamento'].unique())
        depto_seleccionado = st.sidebar.selectbox("Selecciona el Departamento", departamentos)
        
        # Filtrar cultivos disponibles para ese departamento
        cultivos_disponibles = sorted(df[df['Departamento'] == depto_seleccionado]['Cultivo'].unique())
        cultivo_seleccionado = st.sidebar.selectbox("Selecciona el Cultivo", cultivos_disponibles)

        # --- PROCESAMIENTO ---
        df_filtrado = df[(df['Departamento'] == depto_seleccionado) & 
                         (df['Cultivo'] == cultivo_seleccionado)]

        if not df_filtrado.empty:
            cols_numericas = ['Área sembrada (ha)', 'Área cosechada (ha)', 'Producción (t)']
            resumen = df_filtrado.groupby('Año')[cols_numericas].sum().reset_index()
            
            # Calcular rendimiento
            resumen['Rendimiento (t/ha)'] = resumen.apply(
                lambda row: round(row['Producción (t)'] / row['Área cosechada (ha)'], 2) 
                if row['Área cosechada (ha)'] > 0 else 0, 
                axis=1
            )

            # --- VISUALIZACIÓN ---
            st.header(f"Resultados para {cultivo_seleccionado.upper()} en {depto_seleccionado.upper()}")
            
            # Métricas principales (último año disponible)
            ultimo_anio = resumen['Año'].max()
            datos_recientes = resumen[resumen['Año'] == ultimo_anio].iloc[0]
            
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Producción Total (t)", f"{datos_recientes['Producción (t)']:,.2f}")
            col2.metric("Área Cosechada (ha)", f"{datos_recientes['Área cosechada (ha)']:,.2f}")
            col3.metric("Rendimiento (t/ha)", f"{datos_recientes['Rendimiento (t/ha)']:,.2f}")
            col4.metric("Año referencia", int(ultimo_anio))

            # Tabla de datos
            with st.expander("Ver tabla de datos detallada"):
                resumen_show = resumen.copy()
                for col in cols_numericas + ['Rendimiento (t/ha)']:
                    resumen_show[col] = resumen_show[col].apply(lambda x: f"{x:,.2f}")
                st.dataframe(resumen_show, use_container_width=True)

            # Gráficos
            tab1, tab2 = st.tabs(["Tendencia de Producción", "Áreas Sembrada vs Cosechada"])
            
            with tab1:
                fig_prod = px.line(resumen, x='Año', y='Producción (t)', 
                                   title=f'Evolución de la Producción de {cultivo_seleccionado}',
                                   markers=True, line_shape='linear')
                st.plotly_chart(fig_prod, use_container_width=True)
                
            with tab2:
                fig_areas = px.bar(resumen, x='Año', y=['Área sembrada (ha)', 'Área cosechada (ha)'],
                                  barmode='group',
                                  title='Comparativa de Áreas')
                st.plotly_chart(fig_areas, use_container_width=True)

        else:
            st.error("No se encontraron registros para la combinación seleccionada.")

if __name__ == "__main__":
    main()
