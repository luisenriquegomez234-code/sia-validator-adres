from typing import Tuple, Optional, Any, Dict
from models.schemas import Incidencia, Severity
import re
from datetime import datetime

def _validarCampo(valor: str, regla: Dict[str, Any], archivo: str, fila: int) -> Tuple[Any, Optional[Incidencia]]:
    """
    Motor de validación dinámica basado en las reglas del diccionario ADRES.
    
    Args:
        valor: El dato extraído del archivo TXT/CSV.
        regla: La configuración del diccionario compilado (longitud, obligatorio, etc.).
        archivo: Nombre del archivo de origen (ej. "FURIPS1.txt").
        fila: Número de fila procesada.
        
    Returns:
        (valor_limpio, incidencia): El valor tipificado/limpiado, y una Incidencia si hubo error (o None).
    """
    campo_nombre = regla["nombre"]
    col_no = regla["no"]
    valor_str = str(valor).strip() if valor is not None else ""
    
    # 1. Validación de Obligatoriedad
    if not valor_str:
        if regla["obligatorio"]:
            inc = Incidencia(
                archivo=archivo,
                campo=f"Columna {col_no}: {campo_nombre} (Fila {fila})",
                severidad=Severity.CRITICO,
                detalle="El campo es obligatorio y se encuentra vacío.",
                norma="Diccionario de Datos ADRES (JSON)",
                sugerencia=regla.get("descripcion") or "Proveer un valor válido según la norma."
            )
            return None, inc
        return None, None

    # 2. Limpieza y Formato Específico por Nombre (Heurísticas Adicionales)
    if "fecha" in campo_nombre.lower():
        # Validar formato de fecha YYYY-MM-DD
        formats = ['%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%Y/%m/%d']
        valid_date = None
        for fmt in formats:
            try:
                valid_date = datetime.strptime(valor_str, fmt).strftime('%Y-%m-%d')
                break
            except ValueError:
                pass
        
        if not valid_date:
            inc = Incidencia(
                archivo=archivo,
                campo=f"Columna {col_no}: {campo_nombre} (Fila {fila})",
                severidad=Severity.CRITICO,
                detalle=f"Formato de fecha inválido: '{valor_str}'. Se esperaba AAAA-MM-DD.",
                norma="Estándar ISO 8601 ADRES",
                sugerencia="Convertir la fecha al formato AAAA-MM-DD."
            )
            return valor_str, inc
        valor_str = valid_date

    elif "teléfono" in campo_nombre.lower() or "telefono" in campo_nombre.lower():
        valor_str = re.sub(r'[^\d]', '', valor_str)
        if valor_str:
            # Celular (inicia en 3) o Fijo (inicia en 60) de 10 dígitos
            if not re.match(r'^(3\d{9}|60[1-8]\d{7})$', valor_str):
                return valor_str, Incidencia(
                    archivo=archivo, campo=f"Columna {col_no}: {campo_nombre} (Fila {fila})",
                    severidad=Severity.CRITICO, detalle=f"Teléfono inválido: {valor_str}. Debe ser celular (3XXXXXXXXX) o fijo (60XXXXXXXX).",
                    norma="Formato de Teléfonos", sugerencia="Verificar indicativos."
                )

    elif "dirección" in campo_nombre.lower() or "direccion" in campo_nombre.lower():
        if valor_str:
            # Validar regex estricto de direcciones
            if not re.match(r'^(CRA|CL|AV|TV|DG)\s+[A-Za-z0-9\s#\-./()]+$', valor_str.upper()):
                # Exigir prefijo normativo básico, relajar resto para evitar falsos positivos
                if not any(valor_str.upper().startswith(p) for p in ["CRA", "CL", "AV", "TV", "DG"]):
                    return valor_str, Incidencia(
                        archivo=archivo, campo=f"Columna {col_no}: {campo_nombre} (Fila {fila})",
                        severidad=Severity.CRITICO, detalle=f"Dirección inválida: {valor_str}. Debe iniciar con CRA, CL, AV, TV o DG.",
                        norma="Formato de Direcciones", sugerencia="Estandarizar formato."
                    )
                    
    elif "nit" in campo_nombre.lower():
        if valor_str:
            valor_str = re.sub(r'[^\d]', '', valor_str)
            if len(valor_str) not in [9, 10]:
                return valor_str, Incidencia(
                    archivo=archivo, campo=f"Columna {col_no}: {campo_nombre} (Fila {fila})",
                    severidad=Severity.CRITICO, detalle=f"NIT inválido: {valor_str}. Debe tener 9 (IPS) o 10 (Natural) dígitos sin DV.",
                    norma="Estructura NIT", sugerencia="Remover dígito de verificación."
                )
                
    elif "descripcion_corta" in campo_nombre.lower() or "descripción_corta" in campo_nombre.lower():
        if valor_str:
            if len(valor_str) < 100 or len(valor_str) > 1000:
                return valor_str, Incidencia(
                    archivo=archivo, campo=f"Columna {col_no}: {campo_nombre} (Fila {fila})",
                    severidad=Severity.CRITICO, detalle=f"La descripción tiene {len(valor_str)} caracteres. Debe tener entre 100 y 1000.",
                    norma="Reglas de Negocio", sugerencia="Ampliar o resumir la descripción."
                )

    # 2.5 Zero-padding for categorical fields that require exactly 2 digits
    if valor_str and regla.get("longitud") == 2 and valor_str.isdigit() and len(valor_str) == 1:
        valor_str = valor_str.zfill(2)

    # 3. Validación de Longitud (Estricta)
    if regla["longitud"] and len(valor_str) > regla["longitud"]:
        inc = Incidencia(
            archivo=archivo,
            campo=f"Columna {col_no}: {campo_nombre} (Fila {fila})",
            severidad=Severity.CRITICO,
            detalle=f"Excede longitud máxima. Tiene {len(valor_str)} caracteres (máx {regla['longitud']}).",
            norma=f"Diccionario ADRES (Max: {regla['longitud']})",
            sugerencia="Recortar el valor a la longitud máxima permitida."
        )
        return valor_str, inc

    # 4. Validación de Valores Permitidos (Catálogo)
    if valor_str and regla["valores_permitidos"]:
        if valor_str not in regla["valores_permitidos"]:
            # Intento de normalización si hay ceros a la izquierda, pero el catálogo es estricto
            inc = Incidencia(
                archivo=archivo,
                campo=f"Columna {col_no}: {campo_nombre} (Fila {fila})",
                severidad=Severity.CRITICO,
                detalle=f"Valor '{valor_str}' no permitido. Valores válidos: {', '.join(regla['valores_permitidos'])}",
                norma="Valores Permitidos Diccionario ADRES (JSON)",
                sugerencia=regla.get("descripcion") or "Usar un valor de la lista oficial."
            )
            return valor_str, inc

    return valor_str, None
