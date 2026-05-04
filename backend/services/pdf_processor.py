import os
from datetime import datetime
from typing import List, Tuple

from config import OUTPUT_DIR
from models.constants import PDF_KEYWORDS, Severity
from models.schemas import Incidencia

def process_pdfs(pdf_paths: List[str], nit: str, factura: str, fecha_evento_str: str, naturaleza: str) -> Tuple[List[str], List[Incidencia]]:
    import fitz
    incidencias = []
    generated = []
    categorized = {p: [] for p in PDF_KEYWORDS}

    aplica_ipo = False
    if naturaleza == "01" and fecha_evento_str:
        try:
            if datetime.strptime(fecha_evento_str, "%Y-%m-%d") > datetime(2025, 2, 1):
                aplica_ipo = True
        except ValueError:
            pass

    has_fmo = any("FMO" in os.path.basename(p).upper() for p in pdf_paths)

    try:
        for pdf_path in pdf_paths:
            fname = os.path.basename(pdf_path)
            doc = fitz.open(pdf_path)
            for pn in range(len(doc)):
                text = doc.load_page(pn).get_text().upper()
                if len(text.strip()) < 50:
                    incidencias.append(Incidencia(
                        archivo=fname, campo=f"Pág {pn+1}", severidad=Severity.ADVERTENCIA,
                        detalle="Página imagen/OCR requerido", norma="PDF nativo",
                        sugerencia="Verificar manualmente"
                    ))

                matched = None
                if not has_fmo and any(kw in text for kw in PDF_KEYWORDS["FMO"]):
                    matched = "FMO"
                if not matched:
                    for prefix, kws in PDF_KEYWORDS.items():
                        if prefix == "FMO":
                            continue
                        if any(kw in text for kw in kws):
                            matched = prefix
                            break
                if matched:
                    categorized[matched].append((doc, pn))
    except Exception as e:
        incidencias.append(Incidencia(
            archivo="PDFs", campo="Procesador", severidad=Severity.CRITICO,
            detalle=str(e), norma="PDF", sugerencia="Verificar archivos"
        ))
        return generated, incidencias

    for prefix, pages in categorized.items():
        if not pages:
            continue
        import fitz as fitz2
        new_doc = fitz2.open()
        for orig_doc, pn in pages:
            new_doc.insert_pdf(orig_doc, from_page=pn, to_page=pn)
        out = os.path.join(OUTPUT_DIR, f"{prefix}_{nit}_{factura}.pdf")
        new_doc.save(out)
        new_doc.close()
        generated.append(out)

    found = [os.path.basename(p).split('_')[0] for p in generated]
    if "EPI" not in found and "HEV" not in found:
        incidencias.append(Incidencia(
            archivo="PDF", campo="Clasificación", severidad=Severity.CRITICO,
            detalle="Falta Epicrisis (EPI/HEV)", norma="Res 2284/2023",
            sugerencia="Adjuntar PDF clínico"
        ))
    if aplica_ipo and "IPO" not in found:
        incidencias.append(Incidencia(
            archivo="IPO", campo="Aviso Policía", severidad=Severity.CRITICO,
            detalle="Falta IPO para AT post 2025-02-01", norma="Res 0150344/2025",
            sugerencia="Adjuntar Aviso Autoridad"
        ))

    return generated, incidencias
