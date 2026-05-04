from enum import Enum
from typing import Callable, Dict, List, Set

# ══════════════════════════════════════════════════════════════════════════════
#  ENUMS DE SEVERIDAD Y ESTADOS
# ══════════════════════════════════════════════════════════════════════════════

class Severity(str, Enum):
    """Niveles de severidad para incidencias"""
    CRITICO = "CRÍTICO"
    ADVERTENCIA = "ADVERTENCIA"
    OK = "OK"

class EstadoReclamacion(str, Enum):
    """Estados posibles de una reclamación"""
    PENDIENTE = "PENDIENTE"
    VALIDANDO = "VALIDANDO"
    APROBADO = "APROBADO"
    RECHAZADO = "RECHAZADO"
    RADICADO = "RADICADO"

class TipoDocumento(str, Enum):
    """Tipos de documento de identidad válidos"""
    CC = "CC"
    CE = "CE"
    TI = "TI"
    RC = "RC"
    AS = "AS"  # Asilado
    MS = "MS"  # Menor sin identificar
    PA = "PA"  # Pasaporte
    CD = "CD"  # Carné diplomático
    OT = "OT"  # Otro

class NaturalezaEvento(str, Enum):
    """Tipos de naturaleza del evento"""
    ACCIDENTE_TRANSITO = "01"
    ACCIDENTE_LABORAL = "02"
    ENFERMEDAD_GENERAL = "03"
    ENFERMEDAD_LABORAL = "04"
    ACCIDENTE_RUTA = "05"
    OTRO = "99"

# ══════════════════════════════════════════════════════════════════════════════
#  CONSTANTES DE VALIDACIÓN (FALTANTES - AGREGADAS)
# ══════════════════════════════════════════════════════════════════════════════

# Valores válidos para Tipo_de_poblacion_especial (cuando Tipo_documento = AS/MS)
POBLACION_ESPECIAL_VALIDA: Set[str] = {
    "01",  # Desplazado
    "02",  # Víctima de violencia
    "10",  # Persona en situación de calle
    "14",  # Persona con discapacidad
    "16",  # Adulto mayor
    "17",  # Niño, niña o adolescente
    "22",  # Población LGBTIQ+
    "25",  # Migrante venezolano
}

# Valores de Es_atencion_inicial_urgencias que requieren Bloque IX (Remisión)
ATENCION_INICIAL_REQUIERE_REMITENTE: Set[str] = {
    "3",  # Remitido de otra IPS
    "7",  # Remitido a otra IPS
    "8",  # Remitido y recibido
}

# ══════════════════════════════════════════════════════════════════════════════
#  CONSTANTES DE NOMENCLATURA ADRES/SIA
# ══════════════════════════════════════════════════════════════════════════════

# Prefijos obligatorios para ZIP de Primera Vez
REQUIRED_PREFIXES: Set[str] = {
    "FEV",  # Factura Electrónica de Venta (XML)
    "RIP",  # RIPS en JSON
    "CUV",  # CUV en JSON
    "FUR",  # FUR en JSON
    "SER",  # FUR Servicios en JSON
    "FAC",  # Factura impresa o soporte (PDF)
}

# Prefijos condicionales con sus reglas de activación
CONDITIONAL_PREFIXES: Dict[str, Callable[[Dict], bool]] = {
    "IPO": lambda fur: (
        fur.get("Naturaleza_del_evento") == "01" and 
        fur.get("Fecha_de_ocurrencia_evento", "") > "2025-02-01"
    ),
    "FMO": lambda fur: any(t in ["6", "7"] for t in fur.get("_tipos_servicio", [])),
    "CRA": lambda fur: fur.get("Cobro_por_agotamiento_tope_Aseguradora") == "1",
    "DQX": lambda fur: "2" in fur.get("_tipos_servicio", []),
    "RAN": lambda fur: "2" in fur.get("_tipos_servicio", []),
    "CVE": lambda fur: False,
}

# Keywords para clasificación de PDFs
PDF_KEYWORDS: Dict[str, List[str]] = {
    "HAU": ["HISTORIA CLINICA DE URGENCIAS", "MOTIVO DE CONSULTA", "ATENCIÓN INICIAL URGENCIAS"],
    "EPI": ["EPICRISIS", "RESUMEN DE ATENCION", "EGRESO", "EVOLUCION CLINICA FINAL"],
    "HEV": ["EVOLUCION ASISTENCIAL", "NOTA DE EVOLUCION", "CONTROL DE EVOLUCION"],
    "OPF": ["ORDENES MEDICAS", "PRESCRIPCION", "FORMULA MEDICA"],
    "PDX": ["RESULTADOS DE IMAGENOLOGIAS", "INFORME RADIOLOGICO", "TAC", "RAYOS X", "ECO", "RESONANCIA"],
    "HAM": ["ADMINISTRACION DE MEDICAMENTOS", "CONTROL DE LIQUIDOS", "REGISTRO DE ENFERMERIA"],
    "DQX": ["INFORME QUIRURGICO", "DESCRIPCION QUIRURGICA", "ACTO QUIRURGICO", "PROCEDIMIENTO QUIRURGICO"],
    "RAN": ["HOJA DE ANESTESIA", "BALANCE LIQUIDOS", "RECUPERACION POST ANESTESICA", "REGISTRO ANESTESICO"],
    "CRC": ["HE RECIBIDO SATISFACTORIAMENTE", "FIRMA PACIENTE", "COMPROBANTE DE RECIBIDO", "CONSTANCIA DE RECIBIDO"],
    "FMO": ["FACTURA ELECTRÓNICA DE VENTA", "ORTOSINU", "LOTE", "INVIMA", "MATERIAL DE OSTEOSINTESIS", "PLACA", "TORNILLO", "CLAVO", "IMPLANTE"],
    "IPO": ["AVISO A LA AUTORIDAD", "POLICIA JUDICIAL", "ACCIDENTE DE TRANSITO", "DENUNCIA", "CONSTANCIA POLICIAL"]
}

# ══════════════════════════════════════════════════════════════════════════════
#  REGLAS DE VALIDACIÓN Y FORMATOS
# ══════════════════════════════════════════════════════════════════════════════

REGEX_PATTERNS = {
    "nit_ips": r"^\d{9}$",
    "nit_persona": r"^\d{10}$",
    "telefono_cel": r"^3\d{9}$",
    "telefono_fijo": r"^60[1-9]\d{7}$",
    "telefono_generico": r"^\d{10}$",
    "fecha_iso": r"^\d{4}-\d{2}-\d{2}$",
    "hora": r"^\d{2}:\d{2}$",
    "factura": r"^[A-Za-z0-9\-_]{1,20}$",
}

ALLOWED_VALUES = {
    "Tipo_de_poblacion_especial": list(POBLACION_ESPECIAL_VALIDA),
    "Es_atencion_inicial_urgencias": ["1", "2", "3", "7", "8"],
    "Estado_de_aseguramiento": ["1", "2", "3", "4", "5", "6"],
    "Cobro_por_agotamiento_tope_Aseguradora": ["0", "1"],
}

LIMITS = {
    "max_zip_size_bytes": 1_000_000_000,
    "max_upload_size_bytes": 900_000_000,
    "descripcion_min_length": 100,
    "descripcion_max_length": 1000,
    "ventana_radicacion_dias": 22,
    "tolerancia_totales_porcentaje": 0.02,
    "tolerancia_matematica_cop": 1.0,
}

# ══════════════════════════════════════════════════════════════════════════════
#  MENSAJES DE NORMA Y SUGERENCIAS
# ══════════════════════════════════════════════════════════════════════════════

NORMA_REFERENCES = {
    "nit_formato": "Res. 2275/2023 - Art. 12: NIT sin dígito de verificación",
    "fecha_formato": "Estándar ISO 8601: YYYY-MM-DD",
    "telefono_formato": "Res. 2275/2023 - Formato numérico sin separadores",
    "descripcion_longitud": "Diccionario FUR - Campo 45: 100-1000 caracteres",
    "cups_obligatorio": "Res. 2284/2023 - CUPS obligatorio para procedimientos",
    "cantidad_tipo2": "Res. 2284/2023 - Cantidad=1 para estructura vertical Tipo 2",
    "ventana_22_dias": "Res. 2275/2023 Art.15 - Radicación dentro de 22 días",
    "cruce_totales": "Validación Cruzada ADRES - Totales FUR vs XML DIAN",
}

SUGERENCIAS_CORRECCION = {
    "nit_invalido": "Verificar NIT en certificado de existencia. IPS=9 dígitos, PN=10 dígitos",
    "fecha_invalida": "Convertir a formato YYYY-MM-DD. Ej: 14/02/2026 → 2026-02-14",
    "telefono_invalido": "Eliminar espacios, guiones o indicativos. Dejar solo 10 dígitos",
    "descripcion_corta": "Ampliar descripción a mínimo 100 caracteres",
    "cups_faltante": "Consultar catálogo CUPS oficial y agregar código válido",
    "cantidad_invalida": "Para Tipo=2, forzar Cantidad=1 por componente vertical",
    "ventana_excedida": "Radicar dentro de los 22 días hábiles posteriores a la validación DIAN",
    "totales_no_coinciden": "Revisar ítems facturados y valores unitarios en FUR Servicios",
}