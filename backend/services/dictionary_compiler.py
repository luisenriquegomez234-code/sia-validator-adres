import os
import csv
import json
import unicodedata
from typing import Dict, Any

DOC_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "documentacion")

def normalize_key(key: str) -> str:
    if not key:
        return ""
    nfkd_form = unicodedata.normalize('NFKD', str(key))
    return "".join([c for c in nfkd_form if not unicodedata.combining(c)]).strip()

def load_plantilla_mapping(filename: str) -> Dict[str, str]:
    """Carga el mapeo de columnas desde las plantillas JSON."""
    json_path = os.path.join(DOC_DIR, filename)
    mapping = {}
    if not os.path.exists(json_path):
        return mapping
        
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        if isinstance(data, list) and len(data) > 0:
            for k, v in data[0].items():
                if v is not None:
                    mapping[normalize_key(k)] = str(v)
                
    return mapping

def load_fur_dictionary() -> Dict[int, Any]:
    """
    Carga el diccionario FUR (62 campos) desde el archivo JSON de reglas de negocio.
    Retorna un diccionario indexado por número de columna (0-61).
    """
    json_path = os.path.join(DOC_DIR, "reglas_negocio_FUR.json")
    mapping = load_plantilla_mapping("Plantilla_FUR_Primera_Vez.json")
    
    # Inyectar reglas específicas solicitadas por el usuario para agrupar columnas:
    mapping["Codigo_municipio_residencia_victima"] = "columna 16 + columna 17"
    mapping["Codigo_municipio_ocurrencia_evento"] = "columna 25 + columna 26"
    mapping["Codigo_del_municipio_de_residencia_del_propietario"] = "columna 52 + columna 53"
    mapping["Codigo_del_municipio_de_residencia_del_conductor"] = "columna 61 + columna 62"
    
    if not mapping.get("Tipo_de_poblacion_especial"):
        mapping["Tipo_de_poblacion_especial"] = "columna 13" # Guessing based on TXT structure
    
    if not os.path.exists(json_path):
        return {}

    dictionary = {}
    
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    for seccion in data.get("secciones", []):
        for field in seccion.get("fields", []):
            col_no = field.get("no")
            nombre_campo = field.get("nombre_campo")
            longitud = field.get("longitud")
            obligatorio = field.get("obligatorio", False)
            descripcion = "\n".join(field.get("reglas", []))
            
            valores_permitidos = []
            validacion = field.get("validacion_referencia", {})
            if "lista" in validacion:
                valores_permitidos = [str(x) for x in validacion["lista"]]
                
            regla_mapeo = mapping.get(normalize_key(nombre_campo), "")
            
            dictionary[col_no - 1] = {
                "no": col_no,
                "nombre": nombre_campo,
                "longitud": longitud,
                "obligatorio": obligatorio,
                "valores_permitidos": valores_permitidos,
                "descripcion": descripcion,
                "mapeo": regla_mapeo
            }

    return dictionary


def load_ser_dictionary() -> Dict[int, Any]:
    """
    Carga el diccionario FUR SERVICIOS desde el archivo JSON de reglas de negocio.
    Retorna un diccionario indexado por número de columna (0-N).
    """
    json_path = os.path.join(DOC_DIR, "reglas_negocio_FUR_SERVICIOS.json")
    mapping = load_plantilla_mapping("Plantilla_FUR_SERVICIOS.json")
    
    if not os.path.exists(json_path):
        return {}

    dictionary = {}
    
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    for field in data.get("campos", []):
        try:
            col_no = int(field.get("id", "").split("-")[1])
        except (IndexError, ValueError, AttributeError):
            continue
            
        nombre_campo = field.get("campo")
        longitud = field.get("longitud_maxima")
        obligatorio = field.get("obligatorio", False) or field.get("obligatorio_condicional", False)
        descripcion = "\n".join(field.get("restricciones", []))
        
        valores_permitidos = []
        if "valores_permitidos" in field:
            valores_permitidos = [str(x) for x in field["valores_permitidos"]]
            
        regla_mapeo = mapping.get(normalize_key(nombre_campo), "")
        
        dictionary[col_no - 1] = {
            "no": col_no,
            "nombre": nombre_campo,
            "longitud": longitud,
            "obligatorio": obligatorio,
            "valores_permitidos": valores_permitidos,
            "descripcion": descripcion,
            "mapeo": regla_mapeo
        }

    return dictionary

# Variables globales estáticas (Singleton) cargadas en memoria al inicio
FUR_DICT = load_fur_dictionary()
SER_DICT = load_ser_dictionary()

