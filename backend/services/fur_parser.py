import csv
import os
from typing import List, Dict, Tuple
from models.schemas import Incidencia, Severity
from utils.helpers import detect_encoding
from services.dictionary_compiler import FUR_DICT, SER_DICT
from services.validation_engine import _validarCampo
import re

def normalize_desc(d: str) -> str:
    return re.sub(r'\s+', ' ', str(d)).strip().upper()

def enrich_furips2_with_rips(ser_data: List[Dict], rips_data: Dict) -> List[Incidencia]:
    incidencias = []
    
    # Extraer listas de RIPS manejando posibles variaciones de mayúsculas
    procs = rips_data.get("procedimientos", []) or rips_data.get("Procedimientos", [])
    meds = rips_data.get("medicamentos", []) or rips_data.get("Medicamentos", [])
    otros = rips_data.get("otrosServicios", []) or rips_data.get("OtrosServicios", []) or rips_data.get("otros_servicios", [])
    cons = rips_data.get("consultas", []) or rips_data.get("Consultas", [])
    
    # Pre-indexar RIPS para búsqueda rápida por código
    rips_procs_by_code = {str(p.get("codProcedimiento", "")).strip(): p for p in procs}
    rips_procs_by_desc = {normalize_desc(p.get("nomProcedimiento", "")): p for p in procs}
    
    rips_medicamentos = {str(m.get("codTecnologiaSalud", "")).strip(): m for m in meds}
    rips_otros = {str(o.get("codTecnologiaSalud", "")).strip(): o for o in otros}
    rips_consultas = {str(c.get("codConsulta", "")).strip(): c for c in cons}
    
    for row_num, record in enumerate(ser_data, 2):
        tipo_serv = str(record.get("Tipo_de_servicio", "")).strip()
        cod_servicio = str(record.get("Codigo_del_servicio", "")).strip()
        header_desc = normalize_desc(record.get("_Header_Desc", ""))
        
        # 1. Alimentar Codificacion_CUPS desde RIPS (Procedimientos, Consultas)
        if tipo_serv == "2":
            # Para quirúrgicos, SIEMPRE forzamos la descripción al nombre del grupo (del Header)
            raw_header = str(record.get("_Header_Desc", "")).strip()
            if raw_header:
                record["Descripcion_del_servicio_o_elemento_reclamado"] = raw_header
                
            matched_proc = None
            if header_desc and header_desc in rips_procs_by_desc:
                matched_proc = rips_procs_by_desc[header_desc]
            elif cod_servicio in rips_procs_by_code:
                matched_proc = rips_procs_by_code[cod_servicio]
            elif len(procs) >= 1:
                # Fallback 1: coincidencia parcial de texto
                for p in procs:
                    desc_rips = normalize_desc(p.get("nomProcedimiento", ""))
                    if desc_rips in header_desc or header_desc in desc_rips:
                        matched_proc = p
                        break
                # Fallback 2: usar el consecutivo directamente sobre el array de procedimientos
                if not matched_proc:
                    if "Consecutivo_procedimiento_quirurgico" in record:
                        try:
                            idx = int(record["Consecutivo_procedimiento_quirurgico"]) - 1
                            if 0 <= idx < len(procs):
                                matched_proc = procs[idx]
                        except:
                            pass
                # Fallback 3: si solo hay 1 procedimiento en total en el RIPS
                if not matched_proc and len(procs) == 1:
                    matched_proc = procs[0]
                    
            if matched_proc:
                record["Codificacion_CUPS"] = matched_proc.get("codProcedimiento", "")
                
                # REGLA: Intentar extraer descripción del RIPS si existe.
                desc_rips = matched_proc.get("nomProcedimiento", "").strip() or matched_proc.get("nomTecnologiaSalud", "").strip()
                if desc_rips:
                    record["Descripcion_del_servicio_o_elemento_reclamado"] = desc_rips
                
                # Valores financieros opcionales desde RIPS
                if record.get("Valor_unitario_facturado") in ["", "0", "0.0"]:
                    record["Valor_unitario_facturado"] = matched_proc.get("vrServicio", "")
                if record.get("Valor_total_facturado") in ["", "0", "0.0"]:
                    record["Valor_total_facturado"] = matched_proc.get("vrServicio", "")
                    
            elif cod_servicio in rips_consultas:
                record["Codificacion_CUPS"] = rips_consultas[cod_servicio].get("codConsulta", "")
                record["Descripcion_del_servicio_o_elemento_reclamado"] = rips_consultas[cod_servicio].get("nomConsulta", "")
                
        # 2. Alimentar Descripción_del_servicio_o_elemento_reclamado para Medicamentos y Otros Servicios
        if tipo_serv == "1" and cod_servicio in rips_medicamentos:
            m = rips_medicamentos[cod_servicio]
            record["Descripcion_del_servicio_o_elemento_reclamado"] = m.get("nomTecnologiaSalud", "")
            
        elif tipo_serv in ["5", "6", "7", "8"] and cod_servicio in rips_otros:
            o = rips_otros[cod_servicio]
            record["Descripcion_del_servicio_o_elemento_reclamado"] = o.get("nomTecnologiaSalud", "")
            
        # 3. Limpieza y validación cruzada obligatoria
        if tipo_serv in ["1", "5", "6", "7", "8"]:
            record["Codificacion_CUPS"] = ""
            
        # Limpieza de variables temporales
        if "_Header_Desc" in record:
            del record["_Header_Desc"]
            
    return incidencias

def parse_furips1(file_path: str) -> Tuple[List[Dict], List[Incidencia]]:
    """Parsea FURIPS1 (FUR) usando estrictamente el Diccionario ADRES (62 campos)"""
    data_clean = []
    incidencias = []
    filename = os.path.basename(file_path)
    
    if not FUR_DICT:
        return [], [Incidencia(
            archivo=filename, campo="SISTEMA", severidad=Severity.CRITICO,
            detalle="Diccionario FUR_DICT no disponible.",
            norma="SISTEMA", sugerencia="Revisar parse_docs.py"
        )]
    
    try:
        encoding = detect_encoding(file_path)
        with open(file_path, 'r', encoding=encoding, errors='replace') as f:
            first_line = f.readline()
            f.seek(0)
            
            delimiter = ';' if ';' in first_line else ','
            reader = csv.reader(f, delimiter=delimiter)
            
            row_num = 0
            header_skipped = False
            
            for row in reader:
                row_num += 1
                if not row or all(c.strip() == '' for c in row):
                    continue
                
                if not header_skipped:
                    if any('FUR' in str(c).upper() or 'FACTURA' in str(c).upper() or 'NIT' in str(c).upper() for c in row):
                        header_skipped = True
                        continue
                    header_skipped = True
                
                record = {}
                record_valid = True
                
                # Recorrer el diccionario y buscar el valor correspondiente en la columna exacta
                for col_idx in range(62):
                    if col_idx not in FUR_DICT:
                        continue
                        
                    regla = FUR_DICT[col_idx]
                    key_nombre = regla["nombre"]
                    mapeo = regla.get("mapeo", "")
                    
                    valor_raw = ""
                    if mapeo.lower().startswith("columna"):
                        try:
                            # Puede ser "columna 16" o "columna 16 + columna 17"
                            partes = [p.strip() for p in mapeo.lower().split("+")]
                            vals = []
                            for p in partes:
                                txt_idx = int(p.replace("columna", "").strip()) - 1
                                if txt_idx < len(row):
                                    vals.append(str(row[txt_idx]))
                            valor_raw = "".join(vals)
                        except ValueError:
                            pass
                    elif mapeo != "":
                        # Valor fijo en la plantilla (Ej: NIT_PRESTADOR = 812005130)
                        valor_raw = mapeo
                    
                    # Regla de negocio solicitada por el usuario para Zona_de_ocurrencia_evento
                    if key_nombre == "Zona_de_ocurrencia_evento":
                        if valor_raw.strip().upper() == "U":
                            valor_raw = "02"
                        elif valor_raw.strip().upper() == "R":
                            valor_raw = "01"
                            
                    # Validar
                    valor_limpio, inc = _validarCampo(valor_raw, regla, filename, row_num)
                    
                    if inc:
                        incidencias.append(inc)
                        if inc.severidad == Severity.CRITICO:
                            record_valid = False
                            
                    record[key_nombre] = valor_limpio if valor_limpio is not None else ""
                
                # Validaciones cruzadas a nivel de registro de FURIPS1
                tipo_doc = str(record.get("Tipo_documento_identidad_victima", "")).strip().upper()
                poblacion = str(record.get("Tipo_de_poblacion_especial", "")).strip()
                
                if tipo_doc in ["AS", "MS"]:
                    valid_pob = ["01", "02", "10", "14", "16", "17", "22", "25"]
                    if poblacion not in valid_pob:
                        incidencias.append(Incidencia(
                            archivo=filename, campo=f"Tipo_de_poblacion_especial (Fila {row_num})",
                            severidad=Severity.CRITICO,
                            detalle=f"Si el tipo de documento es {tipo_doc}, el tipo de población especial es obligatorio y debe ser uno de: {', '.join(valid_pob)}. Recibido: '{poblacion}'",
                            norma="Resolución ADRES", sugerencia="Corregir valor"
                        ))
                        record_valid = False

                # Validaciones condicionales Bloques V, VI, VII
                nat_evento = str(record.get("Naturaleza_del_evento", "")).strip()
                if nat_evento != "01":
                    # Forzar a vacíos los bloques V, VI, VII
                    campos_v_vi_vii = [
                        "Placa_vehiculo", "Tipo_de_Vehiculo", "Codigo_de_la_aseguradora", "Numero_de_poliza_SOAT",
                        "Fecha_de_inicio_de_vigencia_de_la_poliza", "Fecha_final_de_vigencia_de_la_poliza",
                        "Numero_de_radicado_SIRAS", "Cobro_por_agotamiento_tope_Aseguradora",
                        "Tipo_de_documento_de_identidad_del_propietario", "Numero_de_documento_de_identidad_del_propietario",
                        "Primer_nombre_del_propietario_o_razon_social", "Segundo_nombre_del_propietario",
                        "Primer_apellido_del_propietario", "Segundo_apellido_del_propietario",
                        "Direccion_de_residencia_del_propietario", "Telefono_de_residencia_del_propietario",
                        "Codigo_del_municipio_de_residencia_del_propietario",
                        "Tipo_de_documento_de_identidad_del_conductor", "Numero_de_documento_de_identidad_del_conductor",
                        "Primer_nombre_del_conductor", "Segundo_nombre_del_conductor", "Primer_apellido_del_conductor",
                        "Segundo_apellido_del_conductor", "Codigo_del_municipio_de_residencia_del_conductor",
                        "Direccion_de_residencia_del_conductor", "Telefono_de_residencia_del_conductor"
                    ]
                    for c in campos_v_vi_vii:
                        if record.get(c):
                            incidencias.append(Incidencia(
                                archivo=filename, campo=f"{c} (Fila {row_num})",
                                severidad=Severity.ADVERTENCIA, detalle=f"El campo debería estar vacío si Naturaleza_del_evento no es 01.",
                                norma="Condicionales FURIPS", sugerencia="Se mantiene el valor original para visualización."
                            ))
                            # record[c] = "" # Comentado para no ocultar la columna 59 si el usuario la envió
                            
                # Validación Bloque IX (Remisión)
                atencion_inicial = str(record.get("Es_atencion_inicial_paciente_remitido_o_control", "")).strip()
                if atencion_inicial in ["3", "7", "8"]:
                    campos_ix = [
                        "Placa_ambulancia_que_realiza_el_traslado_secundario", "Tipo_de_servicio_del_transporte_secundario",
                        "Codigo_de_habilitacion_del_prestador_que_remite", "Codigo_de_habilitacion_del_prestador_que_recibe",
                        "TIPO_de_documento_Profesional_que_recibe", "Numero_de_documento_Profesional_que_recibe",
                        "Fecha_de_aceptacion", "Hora_aceptacion"
                    ]
                    for c in campos_ix:
                        if not record.get(c):
                            incidencias.append(Incidencia(
                                archivo=filename, campo=f"{c} (Fila {row_num})",
                                severidad=Severity.CRITICO, detalle=f"Campo del bloque de remisión obligatorio cuando Es_atencion_inicial es {atencion_inicial}",
                                norma="Bloque IX Obligatorio", sugerencia="Completar campo."
                            ))
                            record_valid = False
                            
                # Reglas estrictas para Placa Vehículo
                estado_aseguramiento = str(record.get("Estado_de_aseguramiento", "")).strip()
                placa = str(record.get("Placa_vehiculo", "")).strip()
                if estado_aseguramiento in ["2", "4", "6", "7", "8"]:
                    if not placa:
                        incidencias.append(Incidencia(
                            archivo=filename, campo=f"Placa_vehiculo (Fila {row_num})",
                            severidad=Severity.CRITICO, detalle=f"La placa es obligatoria para Estado de Aseguramiento {estado_aseguramiento}.",
                            norma="Reglas Estado Aseguramiento", sugerencia="Suministrar placa."
                        ))
                        record_valid = False
                elif estado_aseguramiento == "3":
                    if placa:
                        incidencias.append(Incidencia(
                            archivo=filename, campo=f"Placa_vehiculo (Fila {row_num})",
                            severidad=Severity.CRITICO, detalle=f"La placa debe estar vacía para Estado de Aseguramiento 3. Recibido: {placa}",
                            norma="Reglas Estado Aseguramiento", sugerencia="Remover placa."
                        ))
                        record_valid = False
                        record["Placa_vehiculo"] = ""
                
                if record_valid or True: # Guardar incluso con errores para el reporte
                    data_clean.append(record)

    except Exception as e:
        return [], [Incidencia(
            archivo=filename, campo="LECTURA", severidad=Severity.CRITICO,
            detalle=str(e)[:200], norma="SISTEMA", sugerencia="Verificar archivo"
        )]
        
    return data_clean, incidencias


def parse_furips2(file_path: str) -> Tuple[List[Dict], List[Incidencia]]:
    """Parsea FURIPS2 (SERVICIOS) usando estrictamente el Diccionario ADRES"""
    data_clean = []
    incidencias = []
    filename = os.path.basename(file_path)
    
    if not SER_DICT:
        return [], [Incidencia(
            archivo=filename, campo="SISTEMA", severidad=Severity.CRITICO,
            detalle="Diccionario SER_DICT no disponible.",
            norma="SISTEMA", sugerencia="Revisar parse_docs.py"
        )]
    
    try:
        encoding = detect_encoding(file_path)
        with open(file_path, 'r', encoding=encoding, errors='replace') as f:
            first_line = f.readline()
            f.seek(0)
            
            delimiter = ';' if ';' in first_line else ','
            reader = csv.reader(f, delimiter=delimiter)
            
            row_num = 0
            header_skipped = False
            
            # Variables for surgical group state
            current_cod_gral = ""
            current_consecutivo_por_factura = {}
            current_header_desc = ""
            
            for row in reader:
                row_num += 1
                if not row or all(c.strip() == '' for c in row):
                    continue
                
                if not header_skipped:
                    if any('TIPO' in str(c).upper() or 'SERVICIO' in str(c).upper() or 'NIT' in str(c).upper() for c in row):
                        header_skipped = True
                        continue
                    header_skipped = True
                
                record = {}
                record_valid = True
                temp_incidencias = []
                
                num_cols = len(SER_DICT)
                for col_idx in range(num_cols):
                    if col_idx not in SER_DICT:
                        continue
                        
                    regla = SER_DICT[col_idx]
                    key_nombre = regla["nombre"]
                    mapeo = regla.get("mapeo", "")
                    
                    valor_raw = ""
                    if mapeo.lower().startswith("columna"):
                        try:
                            txt_idx = int(mapeo.lower().replace("columna", "").strip()) - 1
                            if txt_idx < len(row):
                                valor_raw = row[txt_idx]
                        except ValueError:
                            pass
                    elif mapeo != "":
                        valor_raw = mapeo
                    
                    valor_limpio, inc = _validarCampo(valor_raw, regla, filename, row_num)
                    
                    if inc:
                        temp_incidencias.append(inc)
                        if inc.severidad == Severity.CRITICO:
                            record_valid = False
                            
                    record[key_nombre] = valor_limpio if valor_limpio is not None else ""
                
                # -------------------------------------------------------------
                # LOGICA DE GRUPO QUIRÚRGICO (HEADER VS COMPONENTES)
                # -------------------------------------------------------------
                factura = str(record.get("NUM_FACTURA", "")).strip()
                tipo_serv = str(record.get("Tipo_de_servicio", "")).strip()
                cant_str = str(record.get("Cantidad_de_servicios", "")).strip()
                v_unit_str = str(record.get("Valor_unitario_facturado", "")).strip()
                
                def to_float(v):
                    try:
                        return float(str(v).replace(',', '.')) if v else 0.0
                    except:
                        return 1.0
                
                c_val = to_float(cant_str)
                v_val = to_float(v_unit_str)
                
                # Detectar fila Header de Cirugía (Cantidad 0 y Valor 0)
                is_header = tipo_serv == "2" and c_val == 0.0 and v_val == 0.0
                desc_str = str(record.get("Descripcion_del_servicio_o_elemento_reclamado", "")).strip()
                
                if is_header:
                    current_cod_gral = str(record.get("Codigo_del_servicio", "")).strip()
                    current_header_desc = desc_str
                    
                    if factura not in current_consecutivo_por_factura:
                        current_consecutivo_por_factura[factura] = 0
                    current_consecutivo_por_factura[factura] += 1
                    
                    # Descartar esta fila y sus incidencias (no va en el output final)
                    continue
                    
                # Si es un componente quirúrgico (Tipo 2, pero con cantidad > 0)
                if tipo_serv == "2":
                    
                    # Si no capturamos el cod_gral del header, intentar extraerlo de la descripción (ej: "13101-HONORARIOS")
                    if not current_cod_gral and re.match(r'^(\d+)-', desc_str):
                        extracted_cod = re.match(r'^(\d+)-', desc_str).group(1)
                        # Solo actualizar si es un nuevo grupo para avanzar el consecutivo
                        if extracted_cod != current_cod_gral:
                            current_cod_gral = extracted_cod
                            if factura not in current_consecutivo_por_factura:
                                current_consecutivo_por_factura[factura] = 0
                            current_consecutivo_por_factura[factura] += 1
                            current_header_desc = "" # Se limpió porque no hay header real
                            
                    if current_cod_gral:
                        record["Codigo_general_del_procedimiento_quirurgico"] = current_cod_gral
                        consecutivo_num = current_consecutivo_por_factura.get(factura, 1)
                        record["Consecutivo_procedimiento_quirurgico"] = str(consecutivo_num).zfill(2)
                        record["_Header_Desc"] = current_header_desc
                        # Aplicar INMEDIATAMENTE la descripción estructural para garantizarla incluso sin RIPS
                        if current_header_desc:
                            record["Descripcion_del_servicio_o_elemento_reclamado"] = current_header_desc
                    
                # Agregar las incidencias reales de la fila componente
                incidencias.extend(temp_incidencias)
                
                # Validaciones cruzadas de FUR SERVICIOS
                tipo_serv = str(record.get("Tipo_de_servicio", "")).strip()
                
                # Reglas para Codigo_general_del_procedimiento_quirurgico y Consecutivo_procedimiento_quirurgico
                if tipo_serv in ["1", "3", "4", "5", "6", "7", "8"]:
                    if record.get("Codigo_general_del_procedimiento_quirurgico"):
                        incidencias.append(Incidencia(
                            archivo=filename, campo=f"Codigo_general_del_procedimiento_quirurgico (Fila {row_num})",
                            severidad=Severity.LEVE, detalle=f"Debe estar vacío para tipo de servicio {tipo_serv}",
                            norma="Reglas de Negocio", sugerencia="Dejar vacío"
                        ))
                        record["Codigo_general_del_procedimiento_quirurgico"] = ""
                        
                    if record.get("Consecutivo_procedimiento_quirurgico"):
                        incidencias.append(Incidencia(
                            archivo=filename, campo=f"Consecutivo_procedimiento_quirurgico (Fila {row_num})",
                            severidad=Severity.LEVE, detalle=f"Debe estar vacío para tipo de servicio {tipo_serv}",
                            norma="Reglas de Negocio", sugerencia="Dejar vacío"
                        ))
                        record["Consecutivo_procedimiento_quirurgico"] = ""
                
                # Reglas para Codigo_del_servicio
                if tipo_serv in ["3", "4", "8"]:
                    if record.get("Codigo_del_servicio"):
                        incidencias.append(Incidencia(
                            archivo=filename, campo=f"Codigo_del_servicio (Fila {row_num})",
                            severidad=Severity.LEVE, detalle=f"Debe estar vacío para tipo de servicio {tipo_serv}",
                            norma="Reglas de Negocio", sugerencia="Dejar vacío"
                        ))
                        record["Codigo_del_servicio"] = ""
                        
                # Nota: La obligatoriedad del CUPS y el cruce financiero se delega al paso de enriquecimiento RIPS
                
                # Cálculos totales y validaciones de valor
                try:
                    cant = float(record.get("Cantidad_de_servicios") or 0)
                    v_unit = float(record.get("Valor_unitario_facturado") or 0)
                    v_reclamado = float(record.get("Valor_unitario_reclamado") or 0)
                    
                    if v_reclamado > v_unit:
                        incidencias.append(Incidencia(
                            archivo=filename, campo=f"Valor_unitario_reclamado (Fila {row_num})",
                            severidad=Severity.CRITICO, detalle="El valor reclamado no puede ser mayor al valor facturado",
                            norma="Reglas de Negocio", sugerencia="Corregir valor"
                        ))
                        record_valid = False
                        
                    calc_total_facturado = round(cant * v_unit, 2)
                    record["Valor_total_facturado"] = calc_total_facturado
                    
                    # El valor total reclamado se lee del archivo o se asume el proporcional
                    total_reclamado_raw = record.get("Valor_total_reclamado")
                    if total_reclamado_raw:
                        v_total_reclamado = float(total_reclamado_raw)
                        if v_total_reclamado > calc_total_facturado:
                            incidencias.append(Incidencia(
                                archivo=filename, campo=f"Valor_total_reclamado (Fila {row_num})",
                                severidad=Severity.CRITICO, detalle="El valor total reclamado no puede ser mayor al total facturado",
                                norma="Reglas de Negocio", sugerencia="Corregir valor"
                            ))
                            record_valid = False
                    else:
                        record["Valor_total_reclamado"] = round(cant * v_reclamado, 2)
                        
                except Exception as e:
                    pass
                
                if record_valid or True:
                    data_clean.append(record)

    except Exception as e:
        return [], [Incidencia(
            archivo=filename, campo="LECTURA_SER", severidad=Severity.CRITICO,
            detalle=str(e)[:200], norma="SISTEMA", sugerencia="Verificar archivo"
        )]
        
    # Validaciones cruzadas inter-filas (Procedimientos Quirúrgicos)
    cirugias_por_consecutivo = {}
    for idx, record in enumerate(data_clean):
        row_idx = idx + 2 # Ajuste aproximado de fila en CSV
        if record.get("Tipo_de_servicio") == "2":
            cod_gral = str(record.get("Codigo_general_del_procedimiento_quirurgico", "")).strip()
            consecutivo = str(record.get("Consecutivo_procedimiento_quirurgico", "")).strip()
            
            # Cantidad debe ser 1 si es un componente quirúrgico
            if cod_gral or consecutivo:
                cant = str(record.get("Cantidad_de_servicios", "")).strip()
                # Aceptamos 1 o 1.0 (en caso de parseo de float)
                if cant not in ["1", "1.0"]:
                    incidencias.append(Incidencia(
                        archivo=filename, campo=f"Cantidad_de_servicios (Fila {row_idx})",
                        severidad=Severity.CRITICO, detalle=f"La cantidad debe ser 1 por fila componente quirúrgico. Recibido: {cant}",
                        norma="Reglas Quirúrgicas", sugerencia="Forzar a 1."
                    ))
                    record["Cantidad_de_servicios"] = 1
            
            if consecutivo:
                if consecutivo not in cirugias_por_consecutivo:
                    cirugias_por_consecutivo[consecutivo] = {"codigos": set(), "filas": []}
                if cod_gral:
                    cirugias_por_consecutivo[consecutivo]["codigos"].add(cod_gral)
                cirugias_por_consecutivo[consecutivo]["filas"].append(row_idx)
                
    for consecutivo, datos in cirugias_por_consecutivo.items():
        if len(datos["codigos"]) > 1:
            incidencias.append(Incidencia(
                archivo=filename, campo=f"Codigo_general_del_procedimiento_quirurgico",
                severidad=Severity.CRITICO, detalle=f"El consecutivo {consecutivo} agrupa múltiples códigos generales diferentes: {datos['codigos']}. Filas: {datos['filas']}",
                norma="Reglas Quirúrgicas", sugerencia="Unificar el código general para todas las filas del mismo consecutivo."
            ))
            
    return data_clean, incidencias