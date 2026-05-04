import os
import zipfile
import re
from datetime import datetime
from typing import List, Tuple, Dict

from config import OUTPUT_DIR, MAX_ZIP_SIZE
from models.schemas import Incidencia
from models.constants import Severity

def build_zip(
    nit: str,
    fecha_radicacion: str,
    consecutivo: str,
    files_to_pack: List[str],
    fur_data: List[Dict] = None,
    ser_data: List[Dict] = None
) -> Tuple[str, List[Incidencia]]:
    """Construye el paquete ZIP plano verificando tamaño, nomenclatura y existencia."""
    incidencias = []
    fur_data = fur_data or []
    ser_data = ser_data or []

    if not nit: nit = "999999999"
    if not fecha_radicacion: fecha_radicacion = datetime.now().strftime("%Y%m%d")
    if not consecutivo: consecutivo = "01"

    zip_name = f"{nit}_{fecha_radicacion}_{consecutivo}.zip"
    
    # Validar nomenclatura del ZIP
    if not re.match(r'^\d{9,10}_\d{8}_\d+\.zip$', zip_name):
        incidencias.append(Incidencia(
            archivo=zip_name, campo="Nomenclatura", severidad=Severity.CRITICO,
            detalle="El nombre del ZIP no cumple la estructura estricta NIT_FECHA_CONSECUTIVO.zip",
            norma="SIA Nomenclaturas", sugerencia="Ajustar parámetros"
        ))
        
    zip_path = os.path.join(OUTPUT_DIR, zip_name)

    total_size = 0
    valid_files = []
    
    # Base de tipos encontrados
    found_types = set()

    for fp in files_to_pack:
        if os.path.exists(fp):
            bname = os.path.basename(fp)
            total_size += os.path.getsize(fp)
            valid_files.append(fp)
            
            # Extraer prefijo (FEV, RIP, CUV, FUR, SER, FAC, etc)
            prefix = bname.split("_")[0] if "_" in bname else bname[:3]
            found_types.add(prefix.upper())
            
            # Validar nomenclatura interna estricta
            if not re.match(r'^[A-Z]{2,3}_\d{9,10}_[A-Za-z0-9]{1,20}\.(xml|json|pdf|txt|csv)$', bname, re.IGNORECASE):
                incidencias.append(Incidencia(
                    archivo=bname, campo="Nomenclatura", severidad=Severity.ADVERTENCIA,
                    detalle="El nombre del archivo interno no cumple la estructura PREFIX_NIT_FACTURA.ext",
                    norma="SIA Nomenclaturas", sugerencia="Renombrar archivo"
                ))
        else:
            incidencias.append(Incidencia(
                archivo=os.path.basename(fp), campo="Empaquetado", severidad=Severity.ADVERTENCIA,
                detalle=f"Archivo no existe: {fp}", norma="Integridad ZIP", sugerencia="Verificar rutas"
            ))

    # Validar checklist obligatorio
    checklist_obligatorio = ["FEV", "RIP", "CUV", "FUR", "SER", "FAC"]
    for req in checklist_obligatorio:
        if req not in found_types:
            incidencias.append(Incidencia(
                archivo=zip_name, campo="Checklist Obligatorio", severidad=Severity.CRITICO,
                detalle=f"Falta archivo obligatorio de tipo {req}", norma="Integridad ZIP", sugerencia="Adjuntar archivo faltante"
            ))

    # Validar condicionales
    if fur_data:
        nat_evento = str(fur_data[0].get("Naturaleza_del_evento", "")).strip()
        f_ocurrencia = str(fur_data[0].get("Fecha_de_ocurrencia_evento", "")).strip()
        cobro_agotamiento = str(fur_data[0].get("Cobro_por_agotamiento_tope_Aseguradora", "")).strip()
        
        # IPO.pdf si Naturaleza == 01 y Fecha > 2025-02-01
        if nat_evento == "01" and f_ocurrencia > "2025-02-01":
            if "IPO" not in found_types:
                incidencias.append(Incidencia(
                    archivo=zip_name, campo="Soportes (IPO)", severidad=Severity.CRITICO,
                    detalle="Falta IPO.pdf: Requerido por Naturaleza 01 y Fecha > 2025-02-01",
                    norma="Soportes Condicionales", sugerencia="Adjuntar Informe Policial"
                ))
                
        # CRA.pdf si Cobro_por_agotamiento_tope_Aseguradora == 1
        if cobro_agotamiento == "1":
            if "CRA" not in found_types:
                incidencias.append(Incidencia(
                    archivo=zip_name, campo="Soportes (CRA)", severidad=Severity.CRITICO,
                    detalle="Falta CRA.pdf: Requerido por agotamiento de tope aseguradora",
                    norma="Soportes Condicionales", sugerencia="Adjuntar Carta"
                ))
                
        # CVE.pdf si Naturaleza in 02-17, 25-27
        if nat_evento in ["02", "03", "04", "05", "06", "07", "08", "09", "10", "11", "12", "13", "14", "15", "16", "17", "25", "26", "27"]:
            if "CVE" not in found_types:
                incidencias.append(Incidencia(
                    archivo=zip_name, campo="Soportes (CVE)", severidad=Severity.CRITICO,
                    detalle=f"Falta CVE.pdf: Requerido por Naturaleza {nat_evento}",
                    norma="Soportes Condicionales", sugerencia="Adjuntar Certificado"
                ))

    # TIR.pdf si transporte secundario reclamado
    transporte_secundario = False
    for s in ser_data:
        if str(s.get("Tipo_de_servicio", "")).strip() == "4":
            transporte_secundario = True
            break
            
    if transporte_secundario and "TIR" not in found_types:
        incidencias.append(Incidencia(
            archivo=zip_name, campo="Soportes (TIR)", severidad=Severity.CRITICO,
            detalle="Falta TIR.pdf: Requerido porque se facturó Transporte Secundario (Tipo 4)",
            norma="Soportes Condicionales", sugerencia="Adjuntar soportes de remisión"
        ))

    if total_size >= MAX_ZIP_SIZE:
        incidencias.append(Incidencia(
            archivo=zip_name, campo="Tamaño", severidad=Severity.CRITICO,
            detalle="Tamaño total supera 1GB", norma="Límites ADRES", sugerencia="Dividir radicación"
        ))
        return "", incidencias

    try:
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            for fp in valid_files:
                zf.write(fp, arcname=os.path.basename(fp))
    except Exception as e:
        incidencias.append(Incidencia(
            archivo=zip_name, campo="Compresión", severidad=Severity.CRITICO,
            detalle=str(e), norma="Empaquetado ZIP", sugerencia="Verificar permisos"
        ))
        return "", incidencias

    return zip_path, incidencias
