from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime
import os
from config import OUTPUT_DIR

def create_report(incidencias: list, nit: str, factura: str) -> str:
    """Genera reporte Excel de incidencias con formato profesional"""
    try:
        wb = Workbook()
        
        # Hoja de Resumen
        ws_summary = wb.active
        ws_summary.title = "Resumen"
        
        # Hoja de Detalle
        ws_detail = wb.create_sheet("Detalle Incidencias")
        
        # Colores
        fill_critical = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
        fill_warning  = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
        fill_ok       = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
        fill_header   = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        fill_title    = PatternFill(start_color="1F3864", end_color="1F3864", fill_type="solid")
        
        font_bold   = Font(bold=True)
        font_header = Font(bold=True, color="FFFFFF", size=11)
        font_title  = Font(bold=True, color="FFFFFF", size=14)
        
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # ============ HOJA RESUMEN ============
        ws_summary.merge_cells('A1:E1')
        cell = ws_summary['A1']
        cell.value = "REPORTE DE INCIDENCIAS - VALIDADOR SIA/ADRES"
        cell.font = font_title
        cell.fill = fill_title
        cell.alignment = Alignment(horizontal='center', vertical='center')
        ws_summary.row_dimensions[1].height = 30
        
        ws_summary.merge_cells('A2:E2')
        cell = ws_summary['A2']
        cell.value = f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        cell.alignment = Alignment(horizontal='center')
        
        ws_summary.merge_cells('A3:E3')
        cell = ws_summary['A3']
        cell.value = f"NIT: {nit or 'N/A'} | Factura: {factura or 'N/A'}"
        cell.alignment = Alignment(horizontal='center')
        cell.font = Font(bold=True)
        
        # Estadísticas
        total = len(incidencias)
        criticos    = sum(1 for i in incidencias if i.get('severidad') == 'CRÍTICO')
        advertencias = sum(1 for i in incidencias if i.get('severidad') == 'ADVERTENCIA')
        ok_count    = total - criticos - advertencias
        
        # Contar facturas únicas afectadas
        facturas_afectadas = len(set(i.get('num_factura', '') for i in incidencias if i.get('num_factura')))
        
        stats = [
            ("Total Incidencias:", total, None),
            ("Críticos:", criticos, fill_critical),
            ("Advertencias:", advertencias, fill_warning),
            ("Correctos (OK):", ok_count, fill_ok),
            ("Facturas Afectadas:", facturas_afectadas, None),
        ]
        
        for row_offset, (label, value, fill) in enumerate(stats, start=5):
            label_cell = ws_summary.cell(row=row_offset, column=1, value=label)
            label_cell.font = font_bold
            value_cell = ws_summary.cell(row=row_offset, column=2, value=value)
            if fill:
                value_cell.fill = fill
                label_cell.fill = fill
            for col in [1, 2]:
                ws_summary.cell(row=row_offset, column=col).border = thin_border
        
        # Estado final
        ws_summary.merge_cells('A11:E11')
        cell = ws_summary['A11']
        if criticos > 0:
            cell.value = f"⛔ ESTADO: RECHAZADO — {criticos} error(es) crítico(s) en {facturas_afectadas} factura(s)"
            cell.fill = fill_critical
        else:
            cell.value = "✅ ESTADO: APROBADO — Sin errores críticos"
            cell.fill = fill_ok
        cell.font = Font(bold=True, size=12)
        cell.alignment = Alignment(horizontal='center', vertical='center')
        ws_summary.row_dimensions[11].height = 22
        
        ws_summary.column_dimensions['A'].width = 30
        ws_summary.column_dimensions['B'].width = 20
        
        # ============ HOJA DETALLE ============
        # Columna Factura ahora incluida como PRIMERA columna
        headers = ['Factura', 'Archivo', 'Campo', 'Severidad', 'Detalle', 'Norma', 'Sugerencia']
        col_widths = [20, 20, 25, 15, 65, 35, 40]
        
        for col, (header, width) in enumerate(zip(headers, col_widths), 1):
            cell = ws_detail.cell(row=1, column=col, value=header)
            cell.fill = fill_header
            cell.font = font_header
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = thin_border
            ws_detail.column_dimensions[get_column_letter(col)].width = width
        
        ws_detail.row_dimensions[1].height = 20
        
        # Datos
        for row_num, inc in enumerate(incidencias, 2):
            severidad = inc.get('severidad', '')
            num_fac   = inc.get('num_factura') or ''
            
            values = [
                num_fac,
                inc.get('archivo', ''),
                inc.get('campo', ''),
                severidad,
                inc.get('detalle', ''),
                inc.get('norma', ''),
                inc.get('sugerencia', ''),
            ]
            
            # Color por severidad
            if severidad == 'CRÍTICO':
                row_fill = fill_critical
            elif severidad == 'ADVERTENCIA':
                row_fill = fill_warning
            else:
                row_fill = fill_ok
            
            for col, val in enumerate(values, 1):
                cell = ws_detail.cell(row=row_num, column=col, value=val)
                cell.border = thin_border
                # Solo colorear las columnas de severidad y factura, resto fondo neutro
                if col in [1, 4]:  # Factura y Severidad
                    cell.fill = row_fill
                if col == 4:
                    cell.alignment = Alignment(horizontal='center')
        
        # Congelar primera fila
        ws_detail.freeze_panes = 'A2'
        
        # Auto-filter
        ws_detail.auto_filter.ref = f"A1:G{len(incidencias) + 1}"
        
        # Guardar archivo
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        filename = f"Reporte_{nit or 'SIN_NIT'}_{factura or 'SIN_FACTURA'}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        filepath = os.path.join(OUTPUT_DIR, filename)
        
        wb.save(filepath)
        return filepath
    
    except Exception as e:
        raise Exception(f"Error al generar Excel: {str(e)}")