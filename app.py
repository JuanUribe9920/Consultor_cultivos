import pandas as pd
import os
import unicodedata

def quitar_tildes(texto):
    """Función auxiliar para quitar tildes y facilitar la búsqueda"""
    if pd.isna(texto):
        return texto
    texto = str(texto)
    return ''.join(c for c in unicodedata.normalize('NFD', texto)
                  if unicodedata.category(c) != 'Mn').lower().strip()

def main():
    # Nombre exacto del archivo de Excel
    nombre_archivo = "20250617_BaseAgricola20192024 (1).xlsx"
    
    print(f"Cargando el archivo de Excel '{nombre_archivo}'... Por favor espera.")
    try:
        # Cargar el archivo Excel
        # Nota: requiere tener instalada la librería 'openpyxl'
        df = pd.read_excel(nombre_archivo)
    except FileNotFoundError:
        print(f"Error: No se encontró el archivo '{nombre_archivo}'.")
        print("Asegúrate de que el script y el archivo Excel estén en la misma carpeta.")
        return
    except ImportError:
        print("Error: Falta la librería 'openpyxl'.")
        print("Instálala ejecutando: pip install openpyxl")
        return
    except Exception as e:
        print(f"Ocurrió un error al leer el archivo: {e}")
        return

    print("\n¡Base de datos cargada con éxito!")
    
    # Limpiar columnas numéricas por si hay errores de formato (convertir a float)
    cols_numericas = ['Área sembrada (ha)', 'Área cosechada (ha)', 'Producción (t)']
    
    # Verificamos que las columnas existan antes de procesar
    for col in cols_numericas:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
        else:
            print(f"Advertencia: La columna '{col}' no se encuentra en el archivo.")

    # Crear columnas auxiliares sin tildes para búsqueda flexible
    if 'Departamento' in df.columns and 'Cultivo' in df.columns:
        df['Busqueda_Depto'] = df['Departamento'].apply(quitar_tildes)
        df['Busqueda_Cultivo'] = df['Cultivo'].apply(quitar_tildes)
    else:
        print("Error: No se encontraron las columnas 'Departamento' o 'Cultivo'.")
        return

    while True:
        print("\n" + "="*50)
        # 1. Solicitar Departamento
        depto_input = input("Ingresa el nombre del Departamento (ej. Antioquia) o 'salir' para terminar: ")
        if depto_input.lower() == 'salir':
            break
            
        depto_busqueda = quitar_tildes(depto_input)
        
        # Verificar si el departamento existe
        if depto_busqueda not in df['Busqueda_Depto'].values:
            print("❌ Departamento no encontrado. Intenta de nuevo.")
            continue
            
        # 2. Solicitar Cultivo
        cultivo_input = input("Ingresa el nombre del Cultivo (ej. Aguacate): ")
        cultivo_busqueda = quitar_tildes(cultivo_input)
        
        # Filtrar la base de datos
        filtro = (df['Busqueda_Depto'] == depto_busqueda) & (df['Busqueda_Cultivo'] == cultivo_busqueda)
        df_filtrado = df[filtro]
        
        # Verificar si hay datos
        if df_filtrado.empty:
            print(f"\n❌ No se encontraron registros de '{cultivo_input}' en '{depto_input}'.")
            continue
            
        # 3. Procesar y agrupar los datos por Año
        resumen = df_filtrado.groupby('Año')[cols_numericas].sum().reset_index()
        
        # Calcular el rendimiento promedio real
        resumen['Rendimiento (t/ha)'] = resumen.apply(
            lambda row: round(row['Producción (t)'] / row['Área cosechada (ha)'], 2) 
            if row['Área cosechada (ha)'] > 0 else 0, 
            axis=1
        )
        
        # Formatear números para visualización
        resumen_formateado = resumen.copy()
        for col in cols_numericas:
            resumen_formateado[col] = resumen_formateado[col].apply(lambda x: f"{x:,.2f}")
            
        # 4. Mostrar resultados
        nombre_depto_real = df_filtrado['Departamento'].iloc[0]
        nombre_cultivo_real = df_filtrado['Cultivo'].iloc[0]
        
        print("\n" + "*"*60)
        print(f"📊 RESULTADOS PARA: {nombre_cultivo_real.upper()} EN {nombre_depto_real.upper()}")
        print("*"*60)
        print(resumen_formateado.to_string(index=False))
        print("*"*60)

if __name__ == "__main__":
    main()