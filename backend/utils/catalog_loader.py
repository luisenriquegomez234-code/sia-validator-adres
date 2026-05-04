import pandas as pd
import os
from functools import lru_cache

CATALOGS_DIR = os.path.join(os.path.dirname(__file__), '..', '..', 'catalogs')

@lru_cache(maxsize=None)
def load_cups_catalog() -> set:
    try:
        df = pd.read_excel(os.path.join(CATALOGS_DIR, 'Codigos CUPS.xlsx'))
        return set(df['Codigo'].astype(str).str.strip().str.upper())
    except: return set()

@lru_cache(maxsize=None)
def load_cum_catalog() -> set:
    try:
        df = pd.read_excel(os.path.join(CATALOGS_DIR, 'Tabla de Medicamentos CUMS - Completo.xlsx'))
        return set(df['Codigo'].astype(str).str.strip().str.upper())
    except: return set()

@lru_cache(maxsize=None)
def load_aseguradoras_catalog() -> set:
    try:
        df = pd.read_excel(os.path.join(CATALOGS_DIR, 'Codigos Aseguradoras.xlsx'))
        return set(df['Codigo'].astype(str).str.strip().str.upper())
    except: return set()