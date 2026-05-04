# backend/main.py
from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from pydantic import BaseModel
import uuid
import os
import json
import shutil
import re

# Imports locales del proyecto
from models.schemas import Incidencia, Severity
from models.constants import REQUIRED_PREFIXES, CONDITIONAL_PREFIXES, POBLACION_ESPECIAL_VALIDA
from config import UPLOAD_DIR, OUTPUT_DIR, MAX_ZIP_SIZE

# ══════════════════════════════════════════════════════════════════════════════
#  INICIALIZACIÓN DE FASTAPI
# ══════════════════════════════════════════════════════════════════════════════
app = FastAPI(
    title="Validador SIA / ADRES",
    description="Sistema de validación y auditoría para facturas de prestación de servicios de salud",
    version="2.0.0",
    docs_url="/docs",
    redoc_url=None
)

# Configuración CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ══════════════════════════════════════════════════════════════════════════════
#  GESTIÓN DE SESIONES EN MEMORIA
# ══════════════════════════════════════════════════════════════════════════════
SESSIONS: Dict[str, Dict[str, Any]] = {}
SESSION_TTL_HOURS = 24

@app.get("/dev/read-templates")
def read_templates():
    import pandas as pd
    import os
    doc_dir = r"C:\Equipo de Trabajo\Datos\Proyectos\Workspaces\Modelo_SIA\sia-validator\documentacion"
    files = ["Plantilla_FUR_Primera_Vez.xlsx", "Plantilla_FUR_SERVICIOS.xlsx"]
    out = ""
    for f in files:
        path = os.path.join(doc_dir, f)
        out += f"\n\n{'='*50}\nFILE: {f}\n{'='*50}\n"
        try:
            df = pd.read_excel(path)
            out += df.head(5).to_csv(index=False)
        except Exception as e:
            out += str(e)
    return {"content": out}
def get_session(sid: str) -> Dict[str, Any]:
    """Obtiene una sesión válida o lanza error"""
    if sid not in SESSIONS:
        raise HTTPException(status_code=404, detail="Sesión no encontrada")
    
    # Verificar expiración
    created = datetime.fromisoformat(SESSIONS[sid]["created_at"])
    if datetime.now() - created > timedelta(hours=SESSION_TTL_HOURS):
        # Limpiar archivos temporales
        session_dir = SESSIONS[sid].get("session_dir")
        if session_dir and os.path.exists(session_dir):
            shutil.rmtree(session_dir, ignore_errors=True)
        del SESSIONS[sid]
        raise HTTPException(status_code=410, detail="Sesión expirada")
    
    return SESSIONS[sid]

def cleanup_old_sessions():
    """Limpia sesiones expiradas (ejecutar periódicamente)"""
    now = datetime.now()
    expired = [
        sid for sid, s in SESSIONS.items()
        if now - datetime.fromisoformat(s["created_at"]) > timedelta(hours=SESSION_TTL_HOURS)
    ]
    for sid in expired:
        session_dir = SESSIONS[sid].get("session_dir")
        if session_dir and os.path.exists(session_dir):
            shutil.rmtree(session_dir, ignore_errors=True)
        del SESSIONS[sid]

# ══════════════════════════════════════════════════════════════════════════════
#  STEP 1: UPLOAD — Carga y clasificación de archivos
# ══════════════════════════════════════════════════════════════════════════════
@app.post("/api/step1/upload")
async def step1_upload(files: List[UploadFile] = File(...)):
    session_id = str(uuid.uuid4())
    session_dir = os.path.join(UPLOAD_DIR, session_id)
    os.makedirs(session_dir, exist_ok=True)

    files_detected = []
    total_size = 0
    errors = []

    from services.upload_service import classify_and_validate_file, check_missing_requirements

    for file in files:
        try:
            content = await file.read()
            fpath = os.path.join(session_dir, file.filename)
            with open(fpath, "wb") as f:
                f.write(content)

            fsize = len(content)
            total_size += fsize
            
            ftype, prefix, is_valid, error_msg = classify_and_validate_file(file.filename, fpath)

            files_detected.append({
                "name": file.filename,
                "size": fsize,
                "type": ftype,
                "prefix": prefix,
                "path": fpath,
                "valid": is_valid
            })
            
            if not is_valid:
                errors.append(error_msg)
                
        except Exception as e:
            errors.append(f"Error al procesar {file.filename}: {str(e)}")

    missing_reqs = check_missing_requirements(files_detected)

    SESSIONS[session_id] = {
        "current_step": 1,
        "completed_steps": [1],
        "files": files_detected,
        "total_size": total_size,
        "session_dir": session_dir,
        "fur_data": [],
        "ser_data": [],
        "incidencias": [],
        "mapped_stats": {},
        "validation_report": {},
        "renamed_files": [],
        "zip_path": "",
        "report_path": "",
        "zip_ready": False,
        "created_at": datetime.now().isoformat(),
        "extracted_nit": None
    }

    return {
        "session_id": session_id,
        "status": "uploaded",
        "files_detected": files_detected,
        "total_size": total_size,
        "errors": errors,
        "missing_requirements": missing_reqs,
        "can_proceed": len(missing_reqs) == 0 and len(errors) == 0,
        "message": "Archivos cargados correctamente" if len(missing_reqs) == 0 and not errors else "Atención: Faltan archivos o hay errores"
    }

# ══════════════════════════════════════════════════════════════════════════════
#  STEP 2: MAP — Parseo FURIPS con auto-corrección y NIT desde XML/RIPS
# ══════════════════════════════════════════════════════════════════════════════
@app.post("/api/step2/map")
async def step2_map(body: dict):
    sid = body.get("session_id", "")
    session = get_session(sid)

    if 1 not in session["completed_steps"]:
        return JSONResponse(status_code=400, content={"status": "error", "error": "Debe completar el paso 1 primero"})

    from services.fur_parser import parse_furips1, parse_furips2

    fur_data = []
    ser_data = []
    incidencias = []
    
    # ============================================================
    # 1. EXTRAER NIT DESDE ARCHIVOS XML O RIPS (SOLUCIÓN DEFINITIVA)
    # ============================================================
    nit_from_source = None
    full_rips_data = {}
    
    
    for f in session["files"]:
        # Buscar en XML
        if f["type"] == "XML" and not nit_from_source:
            try:
                from lxml import etree
                tree = etree.parse(f["path"])
                root = tree.getroot()
                
                # Namespace para XML DIAN
                ns = {'cbc': 'urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2'}
                
                # Intentar buscar CompanyID
                nit_elem = root.find('.//cbc:CompanyID', namespaces=ns)
                if nit_elem is not None:
                    nit_text = nit_elem.text.strip()
                    # Limpiar DV si tiene 10 dígitos
                    if len(nit_text) == 10 and nit_text.isdigit():
                        nit_from_source = nit_text[:-1]
                    else:
                        nit_from_source = nit_text
                
            except Exception as e:
                pass
        
        # Buscar en RIPS
        elif f["type"] == "RIPS":
            try:
                with open(f["path"], "r", encoding="utf-8-sig") as fh:
                    rips_data = json.load(fh)
                    full_rips_data = rips_data
                    if not nit_from_source and 'numDocumentoIdObligado' in rips_data:
                        nit_val = rips_data['numDocumentoIdObligado']
                        if len(nit_val) == 10 and nit_val.isdigit():
                            nit_from_source = nit_val[:-1]
                        else:
                            nit_from_source = nit_val
            except Exception as e:
                pass

    # Guardar NIT en sesión para pasos futuros
    session["extracted_nit"] = nit_from_source
    
    # ============================================================
    # 2. PROCESAR FURIPS1 (FUR)
    # ============================================================
    for f in session["files"]:
        if f["type"] == "FURIPS1":
            records, incs = parse_furips1(f["path"])
            
            # Inyectar NIT extraído en todos los registros de FUR
            if nit_from_source:
                for record in records:
                    record['NIT_PRESTADOR'] = nit_from_source
            
            fur_data.extend(records)
            incidencias.extend(incs)
            
        elif f["type"] == "FURIPS2":
            # ============================================================
            # 3. PROCESAR FURIPS2 (SERVICIOS)
            # ============================================================
            records, incs = parse_furips2(f["path"])
            
            # Inyectar NIT extraído en servicios
            if nit_from_source:
                for record in records:
                    record['NIT_PRESTADOR'] = nit_from_source
            
            ser_data.extend(records)
            incidencias.extend(incs)

    # ============================================================
    # 3.5 ENRIQUECER Y CRUZAR SERVICIOS (FURIPS2) CON RIPS
    # ============================================================
    if full_rips_data and ser_data:
        try:
            from services.fur_parser import enrich_furips2_with_rips
            enrich_incs = enrich_furips2_with_rips(ser_data, full_rips_data)
            incidencias.extend(enrich_incs)
        except Exception as e:
            print(f"ERROR ENRICHING RIPS: {e}")
            import traceback
            traceback.print_exc()

    # Actualizar sesión con datos procesados
    session["fur_data"] = fur_data
    session["ser_data"] = ser_data
    session["incidencias"] = [i.model_dump() for i in incidencias]
    session["current_step"] = 2
    if 2 not in session["completed_steps"]:
        session["completed_steps"].append(2)

    stats = {
        "total_fur_rows": len(fur_data),
        "total_ser_rows": len(ser_data),
        "critical": sum(1 for i in incidencias if i.severidad == Severity.CRITICO),
        "warnings": sum(1 for i in incidencias if i.severidad == Severity.ADVERTENCIA)
    }
    session["mapped_stats"] = stats

    return {
        "status": "mapped",
        "stats": stats,
        "preview_fur": fur_data,
        "preview_ser": ser_data,
        "incidencias": session["incidencias"]
    }

# ══════════════════════════════════════════════════════════════════════════════
#  STEP 3: VALIDATE — Cruce RIPS/XML/CUV + Reglas de negocio
# ══════════════════════════════════════════════════════════════════════════════
@app.post("/api/step3/validate")
async def step3_validate(body: dict):
    sid = body.get("session_id", "")
    session = get_session(sid)

    if 2 not in session["completed_steps"]:
        return JSONResponse(status_code=400, content={"status": "error", "error": "Debe completar el paso 2 primero"})

    cross_incs_dicts = []

    try:
        from services.cross_validator import cross_validate

        # Cargar RIPS, XML, CUV
        rips_data = {}
        xml_path = ""
        cuv_data = {}

        for f in session.get("files", []):
            if f.get("type") == "RIPS":
                try:
                    with open(f["path"], "r", encoding="utf-8-sig") as fh:
                        rips_data = json.load(fh)
                except Exception as e:
                    session["incidencias"].append({
                        "archivo": os.path.basename(f["path"]), "campo": "ESTRUCTURA_JSON",
                        "severidad": "CRÍTICO", "detalle": f"JSON corrupto o mal formado: {str(e)[:100]}",
                        "norma": "Formato UTF-8 ADRES", "sugerencia": "Verificar sintaxis y codificación"
                    })
            elif f.get("type") == "XML":
                xml_path = f.get("path", "")
            elif f.get("type") == "CUV":
                try:
                    with open(f["path"], "r", encoding="utf-8-sig") as fh:
                        cuv_data = json.load(fh)
                except Exception as e:
                    session["incidencias"].append({
                        "archivo": os.path.basename(f["path"]), "campo": "ESTRUCTURA_JSON",
                        "severidad": "CRÍTICO", "detalle": f"CUV JSON corrupto o mal formado: {str(e)[:100]}",
                        "norma": "Formato UTF-8 ADRES", "sugerencia": "Verificar sintaxis y codificación"
                    })

        nit = session.get("fur_data", [{}])[0].get("NIT_PRESTADOR", "") if session.get("fur_data") else ""
        factura = session.get("fur_data", [{}])[0].get("NUM_FACTURA", "") if session.get("fur_data") else ""

        try:
            cross_incs = cross_validate(
                fur_data=session.get("fur_data", []),
                ser_data=session.get("ser_data", []),
                rips_data=rips_data,
                xml_path=xml_path,
                cuv_data=cuv_data,
                nit=nit,
                factura=factura
            )
            cross_incs_dicts = [i.model_dump() if hasattr(i, 'model_dump') else (i.dict() if hasattr(i, 'dict') else i) for i in cross_incs]
        except Exception as e:
            cross_incs_dicts = [{
                "archivo": "SISTEMA",
                "campo": "CROSS_VALIDATE",
                "severidad": "CRÍTICO",
                "detalle": f"Error en validación cruzada: {str(e)[:300]}",
                "norma": "SISTEMA",
                "sugerencia": "Revisar logs del servidor"
            }]

    except Exception as e:
        cross_incs_dicts = [{
            "archivo": "SISTEMA",
            "campo": "IMPORT_ERROR",
            "severidad": "ADVERTENCIA",
            "detalle": f"No se pudo ejecutar validación cruzada: {str(e)[:300]}",
            "norma": "SISTEMA",
            "sugerencia": "Verificar dependencias del backend (lxml, pandas)"
        }]
        nit = ""
        factura = ""

    # Combinar incidencias previas del mapeo con las nuevas
    prev_incs = session.get("incidencias", [])
    all_incs = prev_incs + cross_incs_dicts
    session["incidencias"] = all_incs

    total = len(all_incs)
    critico = sum(1 for i in all_incs if i.get("severidad") == "CRÍTICO")
    advertencia = sum(1 for i in all_incs if i.get("severidad") == "ADVERTENCIA")
    ok_count = sum(1 for i in all_incs if i.get("severidad") == "OK")

    report = {
        "total_rules": total,
        "critical": critico,
        "warnings": advertencia,
        "ok": ok_count,
        "can_continue": critico == 0,
        "incidencias": all_incs
    }
    session["validation_report"] = report
    session["current_step"] = 3
    if 3 not in session.get("completed_steps", []):
        session.setdefault("completed_steps", []).append(3)

    # Generar Excel de reporte
    try:
        from services.report_generator import create_report
        rpath = create_report(all_incs, nit or "SIN_NIT", factura or "SIN_FACTURA")
        session["report_path"] = rpath
    except Exception:
        pass

    return {"status": "validated", "validation_report": report}

# ══════════════════════════════════════════════════════════════════════════════
#  STEP 4: PACK — Clasificar PDFs + generar ZIP
# ══════════════════════════════════════════════════════════════════════════════
@app.post("/api/step4/pack")
async def step4_pack(body: dict):
    sid = body.get("session_id", "")
    session = get_session(sid)

    if 3 not in session["completed_steps"]:
        return JSONResponse(status_code=400, content={"status": "error", "error": "Debe completar el paso 3 primero"})

    nit = session["fur_data"][0].get("NIT_PRESTADOR", "") if session["fur_data"] else ""
    factura = session["fur_data"][0].get("NUM_FACTURA", "") if session["fur_data"] else ""
    fecha_ev = session["fur_data"][0].get("Fecha_de_ocurrencia_evento", "") if session["fur_data"] else ""
    naturaleza = session["fur_data"][0].get("Naturaleza_del_evento", "") if session["fur_data"] else ""

    # Procesar PDFs
    pdf_paths = [f["path"] for f in session["files"] if f["type"] == "PDF"]
    generated_pdfs = []
    pack_incs = []

    if pdf_paths:
        from services.pdf_processor import process_pdfs
        try:
            gen, incs = process_pdfs(pdf_paths, nit, factura, fecha_ev, naturaleza)
            generated_pdfs.extend(gen)
            pack_incs.extend(incs)
        except Exception:
            pass

    # Archivos a empaquetar
    files_to_include = body.get("files_to_include", None)
    all_pack_files = generated_pdfs.copy()

    for f in session["files"]:
        if f["type"] != "PDF":
            all_pack_files.append(f["path"])

    if files_to_include:
        all_pack_files = [p for p in all_pack_files if os.path.basename(p) in files_to_include]

    # Generar ZIP
    from services.zip_builder import build_zip
    fecha_rad = datetime.now().strftime("%Y%m%d")
    consecutivo = "01"
    
    try:
        zip_path, zip_incs = build_zip(
            nit, fecha_rad, consecutivo, all_pack_files, 
            session.get("fur_data", []), 
            session.get("ser_data", [])
        )
        pack_incs.extend(zip_incs)
    except Exception as e:
        zip_path = ""
        pack_incs.append(Incidencia(
            archivo="ZIP_BUILDER",
            campo="EMPACADO",
            severidad=Severity.CRITICO,
            detalle=f"Error al generar ZIP: {str(e)}",
            norma="SISTEMA",
            sugerencia="Verificar tamaño total < 1GB y nombres de archivos"
        ))

    has_critical = any(i.severidad == Severity.CRITICO for i in pack_incs)
    zip_ready = bool(zip_path) and not has_critical

    session["renamed_files"] = [os.path.basename(p) for p in all_pack_files]
    session["zip_path"] = zip_path
    session["zip_ready"] = zip_ready
    session["incidencias"] += [i.model_dump() for i in pack_incs]
    session["current_step"] = 4
    if 4 not in session["completed_steps"]:
        session["completed_steps"].append(4)

    return {
        "status": "packed",
        "renamed_files": session["renamed_files"],
        "zip_ready": zip_ready,
        "zip_size": os.path.getsize(zip_path) if zip_path and os.path.exists(zip_path) else 0,
        "zip_path": zip_path
    }

# ══════════════════════════════════════════════════════════════════════════════
#  STATUS & DOWNLOADS
# ══════════════════════════════════════════════════════════════════════════════
@app.get("/api/status/{session_id}")
async def get_status(session_id: str):
    try:
        s = get_session(session_id)
        return {
            "current_step": s["current_step"],
            "completed_steps": s["completed_steps"],
            "files": s["files"],
            "mapped_stats": s.get("mapped_stats", {}),
            "validation_report": s.get("validation_report", {}),
            "zip_ready": s.get("zip_ready", False),
            "renamed_files": s.get("renamed_files", []),
            "incidencias": s.get("incidencias", []),
            "upload_errors": s.get("upload_errors", [])
        }
    except HTTPException as e:
        return JSONResponse(status_code=e.status_code, content={"error": e.detail})

@app.get("/api/download/zip/{session_id}")
async def download_zip(session_id: str):
    try:
        s = get_session(session_id)
        if not s.get("zip_path") or not os.path.exists(s["zip_path"]):
            return JSONResponse(status_code=404, content={"error": "ZIP no disponible"})
        if not s.get("zip_ready"):
            return JSONResponse(status_code=400, content={"error": "No se puede descargar: hay errores críticos"})
        return FileResponse(s["zip_path"], filename=os.path.basename(s["zip_path"]), media_type="application/zip")
    except HTTPException as e:
        return JSONResponse(status_code=e.status_code, content={"error": e.detail})

@app.post("/api/download/map-report")
async def download_map_report(body: dict):
    """
    Genera y devuelve un Excel con los hallazgos del mapeo.
    Recibe las incidencias directamente en el payload para no depender
    de la sesión en memoria (que se pierde si el servidor reinicia).
    Body: { "incidencias": [...], "nit": "...", "factura": "..." }
    """
    try:
        from services.report_generator import create_report
        incidencias = body.get("incidencias", [])
        nit = body.get("nit", "SIN_NIT") or "SIN_NIT"
        factura = body.get("factura", "SIN_FACTURA") or "SIN_FACTURA"

        if not incidencias:
            return JSONResponse(status_code=404, content={"error": "No hay hallazgos para exportar"})

        report_path = create_report(incidencias, nit, factura)

        return FileResponse(
            report_path,
            filename=f"Reporte_Mapeo_{nit}_{factura}.xlsx",
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": f"Error al generar reporte: {str(e)}"})

@app.post("/api/download/validation-report")
async def download_validation_report(body: dict):
    """
    Genera y descarga un Excel con los hallazgos de la Validación de Negocio (Paso 3).
    Incluye todas las columnas: archivo, campo, severidad, detalle, norma, sugerencia.
    Body: { "incidencias": [...], "nit": "...", "factura": "..." }
    """
    try:
        from services.report_generator import create_report
        incidencias = body.get("incidencias", [])
        nit = body.get("nit", "SIN_NIT") or "SIN_NIT"
        factura = body.get("factura", "SIN_FACTURA") or "SIN_FACTURA"

        if not incidencias:
            return JSONResponse(status_code=404, content={"error": "No hay hallazgos de validación para exportar"})

        report_path = create_report(incidencias, nit, factura)

        return FileResponse(
            report_path,
            filename=f"Reporte_Validacion_{nit}_{factura}.xlsx",
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": f"Error al generar reporte de validación: {str(e)}"})

@app.post("/api/download/map-data")
async def download_map_data(body: dict):
    """
    Genera un Excel con los datos mapeados de FUR y Servicios.
    Permite al usuario revisar cómo quedó el mapeo aunque no haya hallazgos.
    Body: { "fur_data": [...], "ser_data": [...], "nit": "...", "factura": "..." }
    """
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter as gcl

        fur_data = body.get("fur_data", [])
        ser_data = body.get("ser_data", [])
        nit = body.get("nit", "SIN_NIT") or "SIN_NIT"
        factura = body.get("factura", "SIN_FACTURA") or "SIN_FACTURA"

        if not fur_data and not ser_data:
            return JSONResponse(status_code=404, content={"error": "No hay datos mapeados para exportar"})

        wb = Workbook()
        fill_header = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        font_header = Font(bold=True, color="FFFFFF", size=11)
        thin_border = Border(
            left=Side(style='thin'), right=Side(style='thin'),
            top=Side(style='thin'), bottom=Side(style='thin')
        )

        # ---- Hoja FURIPS1 ----
        ws_fur = wb.active
        ws_fur.title = "FURIPS1 - Datos Mapeados"

        if fur_data:
            fur_keys = list(fur_data[0].keys())
            for col, key in enumerate(fur_keys, 1):
                cell = ws_fur.cell(row=1, column=col, value=key)
                cell.fill = fill_header
                cell.font = font_header
                cell.alignment = Alignment(horizontal='center')
                cell.border = thin_border

            for row_num, record in enumerate(fur_data, 2):
                for col, key in enumerate(fur_keys, 1):
                    val = record.get(key, '')
                    cell = ws_fur.cell(row=row_num, column=col, value=str(val) if val is not None else '')
                    cell.border = thin_border

            for col in range(1, len(fur_keys) + 1):
                ws_fur.column_dimensions[gcl(col)].width = 22
            ws_fur.freeze_panes = 'A2'

        # ---- Hoja FURIPS2 ----
        if ser_data:
            ws_ser = wb.create_sheet("FURIPS2 - Servicios")
            ser_keys = list(ser_data[0].keys())
            for col, key in enumerate(ser_keys, 1):
                cell = ws_ser.cell(row=1, column=col, value=key)
                cell.fill = fill_header
                cell.font = font_header
                cell.alignment = Alignment(horizontal='center')
                cell.border = thin_border

            for row_num, record in enumerate(ser_data, 2):
                for col, key in enumerate(ser_keys, 1):
                    val = record.get(key, '')
                    cell = ws_ser.cell(row=row_num, column=col, value=str(val) if val is not None else '')
                    cell.border = thin_border

            for col in range(1, len(ser_keys) + 1):
                ws_ser.column_dimensions[gcl(col)].width = 22
            ws_ser.freeze_panes = 'A2'

        os.makedirs(OUTPUT_DIR, exist_ok=True)
        from datetime import datetime as dt
        filepath = os.path.join(OUTPUT_DIR, f"Mapeo_{nit}_{factura}_{dt.now().strftime('%Y%m%d_%H%M%S')}.xlsx")
        wb.save(filepath)

        return FileResponse(
            filepath,
            filename=f"Mapeo_{nit}_{factura}.xlsx",
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": f"Error al generar Excel de mapeo: {str(e)}"})

@app.get("/api/download/excel/{session_id}")
async def download_excel(session_id: str):
    try:
        s = get_session(session_id)
        if not s.get("report_path") or not os.path.exists(s["report_path"]):
            return JSONResponse(status_code=404, content={"error": "Reporte no disponible"})
        return FileResponse(s["report_path"], filename=os.path.basename(s["report_path"]), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    except HTTPException as e:
        return JSONResponse(status_code=e.status_code, content={"error": e.detail})

# ══════════════════════════════════════════════════════════════════════════════
#  HEALTH CHECK & ROOT
# ══════════════════════════════════════════════════════════════════════════════
@app.get("/")
def root():
    return {
        "message": "Validador SIA / ADRES API v2.0",
        "endpoints": {
            "POST /api/step1/upload": "Carga de archivos",
            "POST /api/step2/map": "Parseo FURIPS",
            "POST /api/step3/validate": "Validación cruzada",
            "POST /api/step4/pack": "Generación de ZIP",
            "GET /api/status/{session_id}": "Estado de sesión",
            "GET /api/download/zip/{session_id}": "Descargar ZIP",
            "GET /api/download/excel/{session_id}": "Descargar Excel"
        },
        "docs": "/docs"
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "sessions_active": len(SESSIONS)
    }

@app.get("/dev/read-docs")
def read_docs():
    import pandas as pd
    import os
    import glob
    doc_dir = r"C:\Equipo de Trabajo\Datos\Proyectos\Workspaces\Modelo_SIA\sia-validator\documentacion"
    out = ""
    for excelf in glob.glob(os.path.join(doc_dir, "*.xlsx")):
        out += f"\n\n{'='*50}\nFILE: {os.path.basename(excelf)}\n{'='*50}\n"
        try:
            xls = pd.ExcelFile(excelf)
            for sheet in xls.sheet_names:
                df = pd.read_excel(xls, sheet_name=sheet)
                out += f"\n--- SHEET: {sheet} ---\n"
                out += df.to_csv(index=False)
        except Exception as e:
            out += str(e)
    return {"content": out}

# ══════════════════════════════════════════════════════════════════════════════
#  STARTUP/SHUTDOWN EVENTS
# ══════════════════════════════════════════════════════════════════════════════
@app.on_event("startup")
async def startup_event():
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    cleanup_old_sessions()

@app.on_event("shutdown")
async def shutdown_event():
    cleanup_old_sessions()