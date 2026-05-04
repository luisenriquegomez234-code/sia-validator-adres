import pandas as pd
import glob
import os
import fitz  # PyMuPDF
import io

# Intento de cargar herramientas OCR para extraer texto de imágenes
try:
    from PIL import Image
    import pytesseract
    # NOTA PARA WINDOWS: Asegúrate de tener instalado Tesseract-OCR y configurada la ruta si es necesario.
    # pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
    print("⚠️ ADVERTENCIA: Las librerías 'Pillow' y 'pytesseract' no están instaladas.")
    print("Para procesar imágenes y PDFs escaneados ejecuta: pip install Pillow pytesseract")

DOC_DIR = os.path.dirname(os.path.abspath(__file__))

# Parse Excels
excel_files = glob.glob(os.path.join(DOC_DIR, "*.xlsx"))
for excelf in excel_files:
    fname = os.path.basename(excelf)
    out_path = os.path.join(DOC_DIR, fname + ".md")
    try:
        xls = pd.ExcelFile(excelf)
        with open(out_path.replace(".md", ".csv"), "w", encoding="utf-8") as f:
            for sheet_name in xls.sheet_names:
                df = pd.read_excel(xls, sheet_name=sheet_name)
                f.write(f"--- SHEET: {sheet_name} ---\n")
                f.write(df.to_csv(index=False))
                f.write("\n\n")
        print(f"✅ Excel procesado: {fname}")
    except Exception as e:
        print(f"❌ Error con {fname}: {e}")

# Parse PDFs (Con soporte OCR si no hay texto seleccionable)
pdf_files = glob.glob(os.path.join(DOC_DIR, "*.pdf"))
for pdff in pdf_files:
    fname = os.path.basename(pdff)
    out_path = os.path.join(DOC_DIR, fname + ".txt")
    try:
        doc = fitz.open(pdff)
        with open(out_path, "w", encoding="utf-8") as f:
            for page_num, page in enumerate(doc):
                text = page.get_text().strip()
                
                # Si la página no tiene texto y tenemos OCR, intentamos extraer de la imagen renderizada
                if not text and OCR_AVAILABLE:
                    pix = page.get_pixmap(dpi=300) # Alta resolución para OCR
                    img = Image.open(io.BytesIO(pix.tobytes()))
                    try:
                        text = pytesseract.image_to_string(img, lang='spa')
                    except Exception as e:
                        text = f"[Error OCR: {e}]"

                f.write(f"--- PAGE {page_num + 1} ---\n")
                f.write(text)
                f.write("\n\n")
        print(f"✅ PDF procesado: {fname}")
    except Exception as e:
        print(f"❌ Error con {fname}: {e}")

# Parse Imágenes Independientes (PNG, JPG, JPEG)
if OCR_AVAILABLE:
    image_files = []
    for ext in ("*.png", "*.jpg", "*.jpeg"):
        image_files.extend(glob.glob(os.path.join(DOC_DIR, ext)))
        
    for imgf in image_files:
        fname = os.path.basename(imgf)
        out_path = os.path.join(DOC_DIR, fname + ".txt")
        try:
            img = Image.open(imgf)
            # Extraemos texto asumiendo idioma español
            text = pytesseract.image_to_string(img, lang='spa')
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(text)
            print(f"✅ Imagen procesada con OCR: {fname}")
        except Exception as e:
            print(f"❌ Error OCR con {fname}: {e}")
else:
    print("ℹ️ Se omitió el procesamiento de imágenes porque no se encontró pytesseract/Pillow.")

print("\n¡Listo! Todos los archivos han sido analizados.")
