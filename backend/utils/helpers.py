import re
from datetime import datetime
from typing import Optional

def detect_encoding(file_path: str) -> str:
    """Detecta encoding probando múltiples opciones"""
    encodings = ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252', 'iso-8859-1', 'windows-1252']
    for encoding in encodings:
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                f.read(1024)
            return encoding
        except:
            continue
    return 'utf-8'


def parse_date_flexible(date_str: str) -> Optional[str]:
    """Convierte fecha a YYYY-MM-DD"""
    if not date_str or not isinstance(date_str, str):
        return None
    date_str = date_str.strip()
    if not date_str:
        return None
    
    formats = ['%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%Y/%m/%d', '%d.%m.%Y']
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt).strftime('%Y-%m-%d')
        except:
            continue
    return None


def clean_nit(nit_raw: str) -> Optional[str]:
    """Limpia NIT: quita DV si tiene 10 dígitos"""
    if not nit_raw or not isinstance(nit_raw, str):
        return None
    clean = re.sub(r'[^\d]', '', nit_raw.strip())
    if not clean:
        return None
    if len(clean) == 10:
        return clean[:-1]
    elif 1 <= len(clean) <= 9:
        return clean
    return None


def clean_phone(phone_raw: str) -> Optional[str]:
    """Limpia teléfono a 10 dígitos"""
    if not phone_raw or not isinstance(phone_raw, str):
        return None
    clean = re.sub(r'[^\d]', '', phone_raw.strip())
    if len(clean) == 10:
        return clean
    elif len(clean) > 10:
        return clean[-10:]
    return None


def safe_get(row: list, index: int, default: str = '') -> str:
    """Obtiene valor seguro de lista"""
    if isinstance(row, list) and index < len(row):
        value = row[index]
        return str(value).strip() if value else default
    return default