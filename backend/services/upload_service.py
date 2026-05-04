import os
import re
import json
from typing import List, Dict, Any, Tuple
import xml.etree.ElementTree as ET

# Diccionario Oficial de Soportes según Guía Primera Vez / Glosa
SUPPORTED_PREFIXES = {
    # Obligatorios Primera Vez
    "FEV": {"type": "XML", "name": "Factura Electrónica (XML)", "required": True},
    "RIP": {"type": "RIPS", "name": "Registro Individual (RIPS)", "required": True},
    "CUV": {"type": "CUV", "name": "Validación (CUV)", "required": True},
    "FAC": {"type": "PDF", "name": "Factura Gráfica (PDF)", "required": True},
    # Estos dos pueden venir en JSON o TXT dependiendo del sistema del prestador
    "FUR": {"type": "FURIPS1", "name": "FUR Primera Vez", "required": True},
    "SER": {"type": "FURIPS2", "name": "FUR Servicios", "required": True},
    
    # Soportes Anexos (PDFs)
    "OPF": {"type": "PDF", "name": "Orden o prescripción facultativa", "required": False},
    "HEV": {"type": "PDF", "name": "Resumen de atención u hoja de evolución", "required": False},
    "CRC": {"type": "PDF", "name": "Comprobante de recibido del usuario", "required": False},
    "HAO": {"type": "PDF", "name": "Hoja de atención odontológica", "required": False},
    "PDX": {"type": "PDF", "name": "Resultado procedimientos apoyo diagnóstico", "required": False},
    "HAM": {"type": "PDF", "name": "Hoja de administración de medicamentos", "required": False},
    "LDP": {"type": "PDF", "name": "Lista de precios", "required": False},
    "HAU": {"type": "PDF", "name": "Hoja de atención de urgencia", "required": False},
    "EPI": {"type": "PDF", "name": "Epicrisis", "required": False},
    "TAP": {"type": "PDF", "name": "Traslado asistencial de pacientes", "required": False},
    "RAN": {"type": "PDF", "name": "Registro de anestesia", "required": False},
    "DQX": {"type": "PDF", "name": "Descripción quirúrgica", "required": False},
    "FMO": {"type": "PDF", "name": "Factura material de osteosíntesis", "required": False},
    "FAT": {"type": "PDF", "name": "Factura cobro aseguradora SOAT", "required": False},
    "IPO": {"type": "PDF", "name": "Aviso a la entidad competente", "required": False},
    "CVE": {"type": "PDF", "name": "Acreditación víctima evento", "required": False},
    "FCT": {"type": "PDF", "name": "Certificación pago tercerizados", "required": False},
    "CRA": {"type": "PDF", "name": "Carta reconocimiento aseguradora", "required": False},
    "TIR": {"type": "PDF", "name": "Tarifas interinstitucionales remisiones", "required": False},
    "ADM": {"type": "PDF", "name": "Documentos anexos adicionales", "required": False},
}

def classify_and_validate_file(filename: str, filepath: str) -> Tuple[str, str, bool, str]:
    """
    Clasifica un archivo basado en su nombre (Guía ADRES) o patrones heredados.
    Valida su integridad superficial (JSON válido, XML válido).
    Retorna: (ftype, prefix, is_valid, error_message)
    """
    fname_upper = filename.upper()
    ext = os.path.splitext(fname_upper)[1]
    
    # Intentar identificar por prefijo estricto ADRES (ej: FEV_900123123_FV1.xml)
    match = re.match(r"^([A-Z]{3})_.*", fname_upper)
    prefix = match.group(1) if match else None

    ftype = "OTRO"
    error_msg = ""
    is_valid = True

    if prefix in SUPPORTED_PREFIXES:
        ftype = SUPPORTED_PREFIXES[prefix]["type"]
    else:
        # Clasificación heurística (Soporte heredado)
        if "FURIPS1" in fname_upper and ext in [".TXT", ".CSV"]:
            ftype = "FURIPS1"
            prefix = "FUR"
        elif "FURIPS2" in fname_upper and ext in [".TXT", ".CSV"]:
            ftype = "FURIPS2"
            prefix = "SER"
        elif "FEV" in fname_upper or (ext == ".XML" and "FACTURA" in fname_upper):
            ftype = "XML"
            prefix = "FEV"
        elif "CUV" in fname_upper and ext == ".JSON":
            ftype = "CUV"
            prefix = "CUV"
        elif "RIP" in fname_upper and ext == ".JSON":
            ftype = "RIPS"
            prefix = "RIP"
        elif ext == ".PDF":
            ftype = "PDF"
            # Si no tiene prefijo, le asignamos ADM por defecto
            prefix = prefix if prefix in SUPPORTED_PREFIXES else "ADM"

    # --- Validación Estructural Rápida y Reclasificación Inteligente ---
    try:
        if ext == ".JSON":
            with open(filepath, "r", encoding="utf-8-sig") as f:
                data = json.load(f)
                
            # Si el archivo fue clasificado como OTRO pero es JSON, intentamos deducir si es RIPS
            if ftype == "OTRO":
                is_rips = False
                if isinstance(data, dict):
                    rips_keys = ["procedimientos", "Procedimientos", "medicamentos", "Medicamentos", "consultas", "Consultas", "transaccion", "usuarios", "otrosServicios"]
                    if any(k in data for k in rips_keys):
                        is_rips = True
                elif isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
                    rips_keys = ["procedimientos", "medicamentos", "consultas", "codProcedimiento", "numFactura"]
                    if any(k in data[0] for k in rips_keys):
                        is_rips = True
                        
                if is_rips:
                    ftype = "RIPS"
                    prefix = "RIP"
                    is_valid = True
                    error_msg = ""
                    
        elif ext == ".XML":
            # Validar XML superficialmente
            try:
                ET.parse(filepath)
            except ET.ParseError as e:
                is_valid = False
                error_msg = f"Archivo XML corrupto o mal formado: {e}"
        elif ext == ".PDF":
            # Verificación básica de cabecera PDF
            with open(filepath, "rb") as f:
                header = f.read(4)
                if header != b"%PDF":
                    is_valid = False
                    error_msg = "El archivo PDF está corrupto o no es un PDF válido."
    except Exception as e:
        is_valid = False
        error_msg = f"Error al procesar el archivo: {e}"

    if ftype == "OTRO" and not is_valid:
        return ftype, "OTRO", False, error_msg or f"Archivo no reconocido por la Guía de Nombramiento: {filename}"

    return ftype, prefix, is_valid, error_msg

def check_missing_requirements(files_detected: List[Dict]) -> List[str]:
    """Revisa si faltan los archivos obligatorios para radicar."""
    detected_prefixes = {f.get("prefix") for f in files_detected if f.get("valid")}
    
    missing = []
    for pref, data in SUPPORTED_PREFIXES.items():
        if data["required"] and pref not in detected_prefixes:
            missing.append(data["name"])
            
    return missing
