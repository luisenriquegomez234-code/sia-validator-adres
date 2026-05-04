from typing import List, Dict
from models.schemas import Incidencia
from models.constants import Severity
from utils.catalog_loader import load_cups_catalog, load_cum_catalog, load_aseguradoras_catalog

def cross_validate(fur_data: List[Dict], ser_data: List[Dict], rips_data: Dict, 
                   xml_path: str, cuv_data: Dict, nit: str, factura: str) -> List[Incidencia]:
    incidencias = []
    
    # Cargar catálogos una sola vez
    cups_validos = load_cups_catalog()
    cum_validos = load_cum_catalog()
    aseguradoras_validas = load_aseguradoras_catalog()
    
    # 1. Validación vs Catálogos Oficiales y Reglas Condicionales
    for i, svc in enumerate(ser_data):
        tipo_svc = str(svc.get('Tipo_de_servicio', '')).strip()
        cups = str(svc.get('Codificacion_CUPS', '')).strip()
        cod_gen = str(svc.get('Codigo_general_del_procedimiento_quirurgico', '')).strip()
        consecutivo = str(svc.get('Consecutivo_procedimiento_quirurgico', '')).strip()
        
        if tipo_svc == '2' and cups and cups not in cups_validos:
            incidencias.append(Incidencia(archivo="SERVICIOS", campo=f"CUPS:{cups} (Fila {i+1})",
                severidad=Severity.CRITICO, detalle="CUPS no encontrado en catálogo oficial",
                norma="Res. 2284/2023 Art. 8", sugerencia="Verificar código en catálogo CUPS"))
                
        # Regla: Codigo_general_del_procedimiento_quirurgico y Consecutivo solo para Tipo_de_servicio = 2
        if tipo_svc != '2':
            if cod_gen:
                incidencias.append(Incidencia(archivo="SERVICIOS", campo=f"Codigo_general_del_procedimiento_quirurgico (Fila {i+1})",
                    severidad=Severity.CRITICO, detalle=f"El campo debe estar vacío para Tipo_de_servicio {tipo_svc}",
                    norma="Reglas de Negocio JSON", sugerencia="Dejar vacío si no es procedimiento (2)"))
            if consecutivo:
                incidencias.append(Incidencia(archivo="SERVICIOS", campo=f"Consecutivo_procedimiento_quirurgico (Fila {i+1})",
                    severidad=Severity.CRITICO, detalle=f"El campo debe estar vacío para Tipo_de_servicio {tipo_svc}",
                    norma="Reglas de Negocio JSON", sugerencia="Dejar vacío si no es procedimiento (2)"))
        else:
            if not cod_gen:
                incidencias.append(Incidencia(archivo="SERVICIOS", campo=f"Codigo_general_del_procedimiento_quirurgico (Fila {i+1})",
                    severidad=Severity.CRITICO, detalle="Campo obligatorio para Tipo_de_servicio 2",
                    norma="Reglas de Negocio JSON", sugerencia="Diligenciar el código general SOAT"))
            if not consecutivo:
                incidencias.append(Incidencia(archivo="SERVICIOS", campo=f"Consecutivo_procedimiento_quirurgico (Fila {i+1})",
                    severidad=Severity.CRITICO, detalle="Campo obligatorio para Tipo_de_servicio 2",
                    norma="Reglas de Negocio JSON", sugerencia="Diligenciar el consecutivo"))
                
    # 2. Cruce vs RIPS (Factura y NIT)
    rips_factura = rips_data.get('numFactura', '')
    rips_nit = rips_data.get('numDocumentoIdObligado', '')
    
    if rips_factura and str(rips_factura).strip() != str(factura).strip():
        incidencias.append(Incidencia(archivo="CRUCE_RIPS", campo="NUM_FACTURA",
            severidad=Severity.CRITICO, detalle=f"Factura RIPS ({rips_factura}) != FUR ({factura})",
            norma="Res. 2275/2023 Art. 12", sugerencia="Unificar número de factura en todos los archivos"))
            
    if rips_nit and str(rips_nit).strip() != str(nit).strip():
        incidencias.append(Incidencia(archivo="CRUCE_RIPS", campo="NIT_PRESTADOR",
            severidad=Severity.CRITICO, detalle=f"NIT RIPS ({rips_nit}) != FUR ({nit})",
            norma="Consistencia de Datos", sugerencia="Unificar NIT en todos los archivos"))
            
    # 2.5 Consistencia interna en FUR y SER
    for i, f_row in enumerate(fur_data):
        if str(f_row.get("NUM_FACTURA", "")).strip() != str(factura).strip():
            incidencias.append(Incidencia(archivo="FURIPS1", campo=f"NUM_FACTURA (Fila {i+1})",
                severidad=Severity.CRITICO, detalle=f"Factura interna no coincide con la radicada",
                norma="Consistencia", sugerencia="Corregir"))
                
    total_reclamado_ser = 0
    for i, s_row in enumerate(ser_data):
        if str(s_row.get("NUM_FACTURA", "")).strip() != str(factura).strip():
            incidencias.append(Incidencia(archivo="FURIPS2", campo=f"NUM_FACTURA (Fila {i+1})",
                severidad=Severity.CRITICO, detalle=f"Factura interna no coincide con la radicada",
                norma="Consistencia", sugerencia="Corregir"))
        try:
            total_reclamado_ser += float(s_row.get("Valor_total_reclamado") or 0)
        except: pass

    # 3. Consistencia Matemática vs Factura Global (RIPS/XML)
    # Buscamos heurísticamente el total de la factura en el RIPS
    rips_total = None
    for k in ["vrTotalFactura", "valorTotal", "total", "netoAPagar"]:
        if k in rips_data:
            try: rips_total = float(rips_data[k])
            except: pass
            break
            
    if rips_total is not None and total_reclamado_ser > rips_total:
        incidencias.append(Incidencia(archivo="CRUCE_FINANCIERO", campo="TOTAL_RECLAMADO",
            severidad=Severity.CRITICO, detalle=f"El total reclamado en FUR Servicios ({total_reclamado_ser}) supera el total de la factura en RIPS ({rips_total})",
            norma="Reglas Financieras", sugerencia="Ajustar valores reclamados"))

    # 4. Validación de Plazo (22 días desde validación DIAN)
    fecha_val_dian = cuv_data.get('fechaValidacion') or rips_data.get('fechaValidacionDIAN')
    if fecha_val_dian:
        from datetime import datetime
        try:
            # Soportar múltiples formatos de fecha
            dt_val = None
            for fmt in ['%Y-%m-%d', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d %H:%M:%S']:
                try: dt_val = datetime.strptime(fecha_val_dian.split('.')[0], fmt)
                except ValueError: pass
            
            if dt_val:
                diff = (datetime.now() - dt_val).days
                if diff > 22:
                    incidencias.append(Incidencia(archivo="PLAZO_RADICACION", campo="FECHA",
                        severidad=Severity.ADVERTENCIA, detalle=f"Transcurridos {diff} días desde la validación DIAN (máx 22 recomendados)",
                        norma="Res. 2275/2023 Art. 15", sugerencia="Revisar justificación de extemporaneidad"))
        except: pass
            
    return incidencias