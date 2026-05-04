from pydantic import BaseModel, Field, field_validator, model_validator, ConfigDict
from typing import Optional
from datetime import datetime
import re
from models.constants import Severity

class FURSchema(BaseModel):
    """
    FUR Primera Vez - 62 campos según Resolución 2275/2023
    NIT_PRESTADOR es OPCIONAL - se inyecta desde XML/RIPS
    """
    model_config = ConfigDict(extra='allow', validate_assignment=True, str_strip_whitespace=True)

    # BLOQUE I: Identificación
    NUM_FACTURA: str = Field(..., min_length=1, max_length=20)
    NIT_PRESTADOR: Optional[str] = Field(None, max_length=10)
    CODIGO_HABILITACION: Optional[str] = Field(None, max_length=20)
    FEV: Optional[str] = Field(None)
    CUV: Optional[str] = Field(None)

    # BLOQUE II: Víctima
    Tipo_documento_identidad_victima: str = Field(..., min_length=2, max_length=3)
    Numero_documento_identidad_victima: str = Field(..., min_length=1, max_length=20)
    Primer_nombre_victima: Optional[str] = Field(None, max_length=50)
    Segundo_nombre_victima: Optional[str] = Field(None, max_length=50)
    Primer_apellido_victima: Optional[str] = Field(None, max_length=50)
    Segundo_apellido_victima: Optional[str] = Field(None, max_length=50)
    Fecha_de_nacimiento_victima: Optional[str] = Field(None)
    Sexo_victima: Optional[str] = Field(None, max_length=1)
    Tipo_de_poblacion_especial: Optional[str] = Field(None, max_length=2)
    Codigo_municipio_residencia_victima: Optional[str] = Field(None, max_length=10)
    Telefono_victima: Optional[str] = Field(None)
    Direccion_residencia_victima: Optional[str] = Field(None, max_length=200)
    Correo_electronico_victima: Optional[str] = Field(None, max_length=100)
    Nombre_representante_legal: Optional[str] = Field(None, max_length=100)
    Tipo_documento_representante_legal: Optional[str] = Field(None, max_length=3)

    # BLOQUE III: Evento
    Naturaleza_del_evento: str = Field(..., min_length=2, max_length=2)
    Fecha_de_ocurrencia_evento: str = Field(..., min_length=10, max_length=10)
    Hora_de_ocurrencia_evento: Optional[str] = Field(None, max_length=5)
    Descripcion_corta_de_lo_ocurrido_en_el_evento: Optional[str] = Field(None, max_length=1000)
    Causa_externa: Optional[str] = Field(None, max_length=2)
    Mecanismo_de_muerte: Optional[str] = Field(None, max_length=1)
    Sitio_de_ocurrencia: Optional[str] = Field(None, max_length=2)
    Actividad_de_la_victima: Optional[str] = Field(None, max_length=2)
    Lugar_de_ocurrencia: Optional[str] = Field(None, max_length=2)
    Agente_causal: Optional[str] = Field(None, max_length=2)

    # BLOQUE IV: Atención
    Es_atencion_inicial_urgencias: Optional[str] = Field(None, max_length=1)
    Fecha_de_atencion: Optional[str] = Field(None)
    Hora_de_atencion: Optional[str] = Field(None, max_length=5)
    Codigo_diagnostico_principal: Optional[str] = Field(None, max_length=10)
    Codigo_diagnostico_relacionado_1: Optional[str] = Field(None, max_length=10)
    Codigo_diagnostico_relacionado_2: Optional[str] = Field(None, max_length=10)
    Codigo_diagnostico_relacionado_3: Optional[str] = Field(None, max_length=10)
    Causa_basica_muerte: Optional[str] = Field(None, max_length=10)

    # BLOQUE V: Vehículo
    Placa_vehiculo: Optional[str] = Field(None, max_length=20)
    Clase_de_vehiculo: Optional[str] = Field(None, max_length=2)
    Marca_de_vehiculo: Optional[str] = Field(None, max_length=50)
    Linea_de_vehiculo: Optional[str] = Field(None, max_length=50)
    Modelo_de_vehiculo: Optional[str] = Field(None, max_length=4)
    Color_de_vehiculo: Optional[str] = Field(None, max_length=20)

    # BLOQUE VI: Seguro
    Estado_de_aseguramiento: Optional[str] = Field(None, max_length=1)
    Codigo_de_la_aseguradora: Optional[str] = Field(None, max_length=10)
    Nombre_de_la_aseguradora: Optional[str] = Field(None, max_length=100)
    Numero_de_poliza: Optional[str] = Field(None, max_length=20)
    Cobertura_de_la_poliza: Optional[str] = Field(None, max_length=2)
    Cobro_por_agotamiento_tope_Aseguradora: str = Field("0", max_length=1)

    # BLOQUE VII: Remisión
    Codigo_prestador_que_remite: Optional[str] = Field(None, max_length=10)
    Nombre_prestador_que_remite: Optional[str] = Field(None, max_length=100)
    Codigo_prestador_que_recibe: Optional[str] = Field(None, max_length=10)
    Nombre_prestador_que_recibe: Optional[str] = Field(None, max_length=100)
    Fecha_de_remision: Optional[str] = Field(None)
    Hora_de_remision: Optional[str] = Field(None, max_length=5)

    # BLOQUE VIII: Certificación
    Codigo_profesional_que_certifica: Optional[str] = Field(None, max_length=20)
    Nombre_profesional_que_certifica: Optional[str] = Field(None, max_length=100)
    Tarjeta_profesional: Optional[str] = Field(None, max_length=20)
    Fecha_de_certificacion: Optional[str] = Field(None)
    Hora_de_certificacion: Optional[str] = Field(None, max_length=5)
    Firma_digital: Optional[str] = Field(None, max_length=500)

    @field_validator('NIT_PRESTADOR', mode='before')
    @classmethod
    def validate_nit(cls, v):
        if v is None or str(v).strip() in ['', 'None']:
            return None
        clean = re.sub(r'[^\d]', '', str(v))
        if len(clean) == 10:
            return clean[:-1]
        elif 1 <= len(clean) <= 9:
            return clean
        return None

    @field_validator('Fecha_de_ocurrencia_evento', 'Fecha_de_nacimiento_victima', 
                     'Fecha_de_atencion', 'Fecha_de_remision', 'Fecha_de_certificacion', mode='before')
    @classmethod
    def validate_date(cls, v):
        if v is None or str(v).strip() == '':
            return None
        return parse_date_flexible(str(v))

    @field_validator('Telefono_victima', mode='before')
    @classmethod
    def validate_phone(cls, v):
        if v is None or str(v).strip() == '':
            return None
        return clean_phone(str(v))

    @model_validator(mode='after')
    def validate_normativo(self):
        if self.Naturaleza_del_evento != "01":
            for field in ['Placa_vehiculo', 'Clase_de_vehiculo', 'Marca_de_vehiculo', 
                          'Linea_de_vehiculo', 'Modelo_de_vehiculo', 'Color_de_vehiculo']:
                setattr(self, field, None)
        
        if self.Tipo_documento_identidad_victima in ["AS", "MS"] and not self.Tipo_de_poblacion_especial:
            raise ValueError('Tipo_de_poblacion_especial obligatorio para AS/MS')
        
        if self.Cobro_por_agotamiento_tope_Aseguradora == "1" and self.Estado_de_aseguramiento != "6":
            setattr(self, 'Cobro_por_agotamiento_tope_Aseguradora', "0")
            
        return self


class FURSrvSchema(BaseModel):
    """FUR Servicios - 13 campos según Resolución 2275/2023"""
    model_config = ConfigDict(extra='allow', validate_assignment=True, str_strip_whitespace=True)

    NUM_FACTURA: str = Field(..., min_length=1, max_length=20)
    NIT_PRESTADOR: Optional[str] = Field(None, max_length=10)
    Tipo_de_servicio: str = Field(..., min_length=1, max_length=1)
    Codigo_del_servicio: Optional[str] = Field(None, max_length=50)
    Descripcion_del_servicio_o_elemento_reclamado: Optional[str] = Field(None, max_length=200)
    Codificacion_CUPS: Optional[str] = Field(None, max_length=10)
    Cantidad_de_servicios: int = Field(..., ge=1)
    Valor_unitario_facturado: float = Field(..., ge=0)
    Valor_unitario_reclamado: Optional[float] = Field(None, ge=0)
    Valor_total_facturado: float = Field(..., ge=0)
    Valor_total_reclamado: Optional[float] = Field(None, ge=0)
    Porcentaje_copago: Optional[float] = Field(None, ge=0, le=100)
    Porcentaje_cuota_moderadora: Optional[float] = Field(None, ge=0, le=100)

    @model_validator(mode='after')
    def validate_servicio(self):
        if self.Tipo_de_servicio == "2":
            setattr(self, 'Cantidad_de_servicios', 1)
            if not self.Codificacion_CUPS:
                raise ValueError('CUPS obligatorio para Tipo 2')
        
        if self.Tipo_de_servicio in ["1", "5", "6", "7", "8"]:
            setattr(self, 'Codificacion_CUPS', '')
        
        calc_total = round(self.Cantidad_de_servicios * self.Valor_unitario_facturado, 2)
        setattr(self, 'Valor_total_facturado', calc_total)
        
        if self.Valor_total_reclamado and self.Valor_total_reclamado > self.Valor_total_facturado:
            raise ValueError('Reclamado no puede ser mayor que Facturado')
            
        return self


class Incidencia(BaseModel):
    archivo: str
    campo: str
    severidad: Severity
    detalle: str
    norma: str
    sugerencia: str


# Funciones auxiliares
def parse_date_flexible(date_str: str) -> Optional[str]:
    """Convierte fecha a YYYY-MM-DD aceptando múltiples formatos"""
    if not date_str:
        return None
    date_str = date_str.strip()
    formats = ['%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%Y/%m/%d', '%d.%m.%Y']
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt).strftime('%Y-%m-%d')
        except:
            continue
    return date_str


def clean_phone(phone_raw: str) -> Optional[str]:
    """Limpia teléfono a 10 dígitos"""
    if not phone_raw:
        return None
    clean = re.sub(r'[^\d]', '', phone_raw.strip())
    if len(clean) == 10:
        return clean
    elif len(clean) > 10:
        return clean[-10:]
    return None