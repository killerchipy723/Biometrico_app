import pandas as pd
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
import os
import subprocess
import platform
import re


def procesar_biometrico(txt_path, fecha_inicio, fecha_fin):
    # 1. Crear carpeta 'reportes' automáticamente si no existe
    output_dir = "reportes"
    os.makedirs(output_dir, exist_ok=True)

    # Nombre automático basado en el rango de fechas
    f_str_ini = pd.to_datetime(fecha_inicio).strftime('%d-%m-%Y')
    f_str_fin = pd.to_datetime(fecha_fin).strftime('%d-%m-%Y')
    output_excel = os.path.join(output_dir, f"repo_{f_str_ini}_al_{f_str_fin}.xlsx")

    # 2. Detección DINÁMICA de la fila donde empiezan los datos reales
    skip_rows = 0
    with open(txt_path, 'r', encoding='utf-8', errors='ignore') as f:
        for i, line in enumerate(f):
            line_str = line.strip().lower()
            if 'no' in line_str and 'mchn' in line_str:
                skip_rows = i + 1
                break
            elif re.match(r'^\d+', line_str):
                skip_rows = i
                break

    # 3. Lectura del archivo del biométrico
    try:
        df = pd.read_csv(
            txt_path, skiprows=skip_rows, header=None,
            sep=r'\s{2,}|\t', engine='python', encoding='utf-8'
        )
    except Exception:
        df = pd.read_csv(
            txt_path, skiprows=skip_rows, header=None,
            sep=r'\s{2,}|\t', engine='python', encoding='latin1'
        )

    if df.empty:
        raise ValueError("El archivo seleccionado está vacío o no contiene registros válidos.")

    # Asignación segura de columnas por posición
    if df.shape[1] >= 8:
        df = df.iloc[:, :8]
        df.columns = ['no', 'mchn', 'legajo', 'nombre', 'mode', 'iomd', 'fecha_txt', 'hora_txt']
    else:
        df.columns = [f'col_{i}' for i in range(df.shape[1])]
        df['legajo'] = df.iloc[:, 2] if df.shape[1] > 2 else df.iloc[:, 0]
        df['nombre'] = df.iloc[:, 3] if df.shape[1] > 3 else df.iloc[:, 1]
        df['fecha_txt'] = df.iloc[:, 6] if df.shape[1] > 6 else df.iloc[:, -2]
        df['hora_txt'] = df.iloc[:, 7] if df.shape[1] > 7 else df.iloc[:, -1]

    # Limpieza y estructuración de datos
    df_clean = pd.DataFrame()
    df_clean['legajo'] = df['legajo'].astype(str).str.strip()
    df_clean['nombre'] = df['nombre'].astype(str).str.strip()

    combinado = df['fecha_txt'].astype(str).str.strip() + " " + df['hora_txt'].astype(str).str.strip()
    dt_series = pd.to_datetime(combinado, errors='coerce')

    df_clean['fecha'] = dt_series.dt.date
    df_clean['hora'] = dt_series.dt.strftime('%H:%M')
    df_clean = df_clean.dropna(subset=['fecha'])

    # Filtro por rango de fechas
    df_clean['fecha_dt'] = pd.to_datetime(df_clean['fecha'])
    mask = (df_clean['fecha_dt'] >= pd.to_datetime(fecha_inicio)) & (
        df_clean['fecha_dt'] <= pd.to_datetime(fecha_fin)
    )
    df_clean = df_clean.loc[mask]

    if df_clean.empty:
        raise ValueError(f"No se encontraron registros entre {f_str_ini} y {f_str_fin}.")

    # Ordenar y agrupar (Entrada min / Salida max)
    df_clean = df_clean.sort_values(['legajo', 'nombre', 'fecha', 'hora'])
    resumen = df_clean.groupby(['legajo', 'nombre', 'fecha'])['hora'].agg(['min', 'max']).reset_index()
    resumen['horario'] = resumen['min'] + "\n" + resumen['max'].where(resumen['max'] != resumen['min'], "")

    # Tabla pivote: filas = (legajo, nombre), columnas = fechas
    pivot = resumen.pivot(index=['legajo', 'nombre'], columns='fecha', values='horario').fillna("")
    pivot = pivot.sort_index(axis=1)

    num_cols = max(1, len(pivot.columns))
    ultima_letra = get_column_letter(num_cols)

    # 4. Generación del Excel con OpenPyXL
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Asistencias"

    # Configurar A4 apaisado, márgenes estrechos para ganar ancho y ajuste a 1 página de ancho
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0

    ws.page_margins.left = 0.25
    ws.page_margins.right = 0.25
    ws.page_margins.top = 0.25
    ws.page_margins.bottom = 0.25

    # Estilos y fuentes ampliadas
    title_font = Font(size=16, bold=True, color="1F4E78")
    subtitle_font = Font(size=12, bold=True, italic=True, color="333333")

    emp_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    emp_font = Font(size=14, bold=True, color="1F4E78")

    day_header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    day_header_font = Font(size=11, bold=True, color="FFFFFF")

    horario_font = Font(size=11, bold=False, color="000000")

    border_thin = Border(
        left=Side(style='thin', color='BFBFBF'),
        right=Side(style='thin', color='BFBFBF'),
        top=Side(style='thin', color='BFBFBF'),
        bottom=Side(style='thin', color='BFBFBF')
    )
    emp_border = Border(
        left=Side(style='medium', color='1F4E78'),
        right=Side(style='medium', color='1F4E78'),
        top=Side(style='medium', color='1F4E78'),
        bottom=Side(style='thin', color='1F4E78')
    )

    # Encabezado institucional general
    ws.merge_cells(f'A1:{ultima_letra}1')
    ws['A1'] = "MUNICIPALIDAD DE RÍO PIEDRAS"
    ws['A1'].font = title_font
    ws['A1'].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 30

    ws.merge_cells(f'A2:{ultima_letra}2')
    ws['A2'] = f"REGISTRO DE ASISTENCIAS - Período: {f_str_ini} al {f_str_fin}"
    ws['A2'].font = subtitle_font
    ws['A2'].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[2].height = 24

    dias_es = {0: 'lun', 1: 'mar', 2: 'mié', 3: 'jue', 4: 'vie', 5: 'sáb', 6: 'dom'}
    fechas_cols = list(pivot.columns)
    etiquetas_dias = [
        f"{dias_es[pd.to_datetime(d).weekday()]} {pd.to_datetime(d).strftime('%d/%m')}"
        for d in fechas_cols
    ]

    current_row = 4

    for (legajo, nombre), row in pivot.iterrows():
        # Espacio entre bloques de empleados
        ws.row_dimensions[current_row].height = 10
        current_row += 1

        # Fila de identificación del empleado (Legajo + Apellido y Nombre) con fuente grande
        legajo_fmt = str(legajo).zfill(5) if str(legajo).isdigit() else str(legajo)
        if num_cols > 1:
            ws.merge_cells(start_row=current_row, start_column=1, end_row=current_row, end_column=num_cols)

        celda_emp = ws.cell(row=current_row, column=1)
        celda_emp.value = f"Legajo: {legajo_fmt}    |    Apellido y Nombre: {nombre}"
        celda_emp.font = emp_font
        celda_emp.alignment = Alignment(horizontal="left", vertical="center", indent=1)

        for col_num in range(1, num_cols + 1):
            c = ws.cell(row=current_row, column=col_num)
            c.fill = emp_fill
            c.border = emp_border

        ws.row_dimensions[current_row].height = 30
        current_row += 1

        # Fila de días (columnas A..ultima_letra)
        for col_idx, etiqueta in enumerate(etiquetas_dias, start=1):
            celda_dia = ws.cell(row=current_row, column=col_idx, value=etiqueta)
            celda_dia.fill = day_header_fill
            celda_dia.font = day_header_font
            celda_dia.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            celda_dia.border = border_thin

        ws.row_dimensions[current_row].height = 24
        current_row += 1

        # Fila de horarios (entrada arriba / salida abajo)
        for col_idx, valor_horario in enumerate(row.values, start=1):
            celda_hor = ws.cell(row=current_row, column=col_idx, value=valor_horario)
            celda_hor.font = horario_font
            celda_hor.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            celda_hor.border = border_thin

        ws.row_dimensions[current_row].height = 36
        current_row += 1

    # 5. Aprovechamiento del ancho de página en A4 apaisado
    ancho_dia = max(13, min(24, round(130 / max(1, num_cols), 1)))
    for col_num in range(1, num_cols + 1):
        col_letter = get_column_letter(col_num)
        ws.column_dimensions[col_letter].width = ancho_dia

    # 6. Protección de la hoja
    ws.protection.sheet = True
    ws.protection.enable()

    wb.save(output_excel)

    # 7. Abrir automáticamente el archivo generado
    try:
        if platform.system() == 'Windows':
            os.startfile(output_excel)
        elif platform.system() == 'Darwin':
            subprocess.call(('open', output_excel))
        else:
            subprocess.call(('xdg-open', output_excel))
    except Exception as e:
        print(f"No se pudo abrir el archivo automáticamente: {e}")

    return output_excel