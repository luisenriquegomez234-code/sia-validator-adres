class ParserError(Exception):
    """Excepción lanzada cuando hay un error crítico al parsear un archivo."""
    pass

class DataFormatError(Exception):
    """Excepción lanzada cuando una fila no tiene el formato esperado (ej. menos columnas)."""
    pass
