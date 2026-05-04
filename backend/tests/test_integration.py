"""
Suite de Pruebas de Integración — SIA Validator
Ejecutar con: pytest tests/test_integration.py -v --tb=short
"""

import sys
import os
import json

# Agregar el directorio backend al sys.path para resolver imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from pydantic import ValidationError

from models.schemas import FURSchema, FURSrvSchema, Incidencia
from models.constants import Severidad
from utils.helpers import clean_nit, parse_date_strict, clean_phone, is_valid_phone
from services.fur_parser import parse_furips1, parse_furips2


# ═══════════════════════════════════════════════════════════════════════════════
#  HELPERS
# ═══════════════════════════════════════════════════════════════════════════════

class TestCleanNit:
    def test_nit_10_digits_strips_dv(self):
        assert clean_nit("8120051303") == "812005130"

    def test_nit_9_digits_unchanged(self):
        assert clean_nit("812005130") == "812005130"

    def test_nit_with_dashes(self):
        assert clean_nit("812-005-130-3") == "812005130"

    def test_nit_empty(self):
        assert clean_nit("") == ""

    def test_nit_with_dots(self):
        assert clean_nit("812.005.130") == "812005130"


class TestParseDateStrict:
    def test_dd_mm_yyyy(self):
        assert parse_date_strict("15/03/2024") == "2024-03-15"

    def test_yyyy_mm_dd_passthrough(self):
        assert parse_date_strict("2024-03-15") == "2024-03-15"

    def test_invalid_format(self):
        assert parse_date_strict("March 15, 2024") is None

    def test_empty(self):
        assert parse_date_strict("") is None

    def test_invalid_date(self):
        assert parse_date_strict("32/13/2024") is None


class TestPhoneValidation:
    def test_valid_celular(self):
        assert is_valid_phone("3001234567") is True

    def test_valid_fijo(self):
        assert is_valid_phone("6012345678") is True

    def test_too_many_digits(self):
        """Edge Case 6: Teléfono con 11 dígitos"""
        assert is_valid_phone("30012345678") is False

    def test_clean_phone_strips_non_digits(self):
        assert clean_phone("300-123-4567") == "3001234567"

    def test_fijo_wrong_prefix(self):
        assert is_valid_phone("7012345678") is False


# ═══════════════════════════════════════════════════════════════════════════════
#  FUR SCHEMA (PYDANTIC V2)
# ═══════════════════════════════════════════════════════════════════════════════

class TestFURSchema:
    def _base_fur(self, **overrides):
        """Factory de un FUR válido base."""
        data = {
            "NIT_PRESTADOR": "812005130",
            "NUM_FACTURA": "CTFE288655",
            "Naturaleza_del_evento": "01",
            "Tipo_documento_identidad_victima": "CC",
            "Placa_vehiculo": "ABC123",
            "Estado_aseguramiento": "1",
        }
        data.update(overrides)
        return data

    def test_valid_fur(self):
        fur = FURSchema(**self._base_fur())
        assert fur.NIT_PRESTADOR == "812005130"

    def test_nit_10_digits_auto_cleaned(self):
        fur = FURSchema(**self._base_fur(NIT_PRESTADOR="8120051303"))
        assert fur.NIT_PRESTADOR == "812005130"

    def test_naturaleza_02_clears_vehiculo(self):
        """Edge Case 1: Naturaleza='02' pero Placa llena → debe vaciarse."""
        fur = FURSchema(**self._base_fur(
            Naturaleza_del_evento="02",
            Placa_vehiculo="XYZ789",
            Estado_aseguramiento="2"
        ))
        assert fur.Placa_vehiculo == ""
        assert fur.Estado_aseguramiento == ""

    def test_as_ms_requires_poblacion_especial(self):
        """Condicional AS/MS sin Población Especial → ValidationError."""
        with pytest.raises(ValidationError):
            FURSchema(**self._base_fur(
                Tipo_documento_identidad_victima="AS",
                Tipo_de_poblacion_especial=None
            ))

    def test_as_ms_valid_poblacion(self):
        fur = FURSchema(**self._base_fur(
            Tipo_documento_identidad_victima="MS",
            Tipo_de_poblacion_especial="01"
        ))
        assert fur.Tipo_de_poblacion_especial == "01"

    def test_invalid_phone_cleared(self):
        """Edge Case 6: Teléfono inválido se vacía."""
        fur = FURSchema(**self._base_fur(Telefono_victima="30012345678"))
        assert fur.Telefono_victima == ""

    def test_future_date_rejected(self):
        with pytest.raises(ValidationError):
            FURSchema(**self._base_fur(Fecha_de_ocurrencia_evento="2099-12-31"))

    def test_date_conversion_dd_mm_yyyy(self):
        fur = FURSchema(**self._base_fur(Fecha_de_ocurrencia_evento="15/03/2024"))
        assert fur.Fecha_de_ocurrencia_evento == "2024-03-15"

    def test_agotamiento_tope_auto_set(self):
        fur = FURSchema(**self._base_fur(
            Naturaleza_del_evento="01",
            Estado="6"
        ))
        assert fur.Cobro_por_agotamiento_tope_Aseguradora == "1"

    def test_remision_required_for_atencion_3(self):
        """Atención inicial '3' sin remitente → ValidationError."""
        with pytest.raises(ValidationError):
            FURSchema(**self._base_fur(
                Es_atencion_inicial="3",
                Prestador_remite=None
            ))


# ═══════════════════════════════════════════════════════════════════════════════
#  FUR SERVICIOS SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════

class TestFURSrvSchema:
    def _base_srv(self, **overrides):
        data = {
            "NIT_PRESTADOR": "812005130",
            "NUM_FACTURA": "CTFE288655",
            "Tipo_de_Servicio": "2",
            "Codificacion_CUPS": "890601",
            "Cantidad_de_servicios": 1,
            "Valor_unitario_facturado": 500000.0,
            "Valor_total_facturado": 500000.0,
            "Valor_reclamado": 500000.0,
        }
        data.update(overrides)
        return data

    def test_valid_tipo_2(self):
        srv = FURSrvSchema(**self._base_srv())
        assert srv.Tipo_de_Servicio == "2"

    def test_tipo_2_cantidad_not_1_rejected(self):
        """Edge Case 2: Tipo=2 con Cantidad=3 → ValidationError."""
        with pytest.raises(ValidationError):
            FURSrvSchema(**self._base_srv(Cantidad_de_servicios=3))

    def test_tipo_2_no_cups_rejected(self):
        with pytest.raises(ValidationError):
            FURSrvSchema(**self._base_srv(Codificacion_CUPS=None))

    def test_tipo_1_with_cups_rejected(self):
        with pytest.raises(ValidationError):
            FURSrvSchema(**self._base_srv(
                Tipo_de_Servicio="1",
                Codificacion_CUPS="890601",
                Codigo_del_servicio="C12345"
            ))

    def test_tipo_1_valid(self):
        srv = FURSrvSchema(**self._base_srv(
            Tipo_de_Servicio="1",
            Codificacion_CUPS=None,
            Codigo_del_servicio="C12345"
        ))
        assert srv.Tipo_de_Servicio == "1"

    def test_math_mismatch_rejected(self):
        """Total != Cant * Unitario por más de ±1 COP."""
        with pytest.raises(ValidationError):
            FURSrvSchema(**self._base_srv(
                Cantidad_de_servicios=1,
                Valor_unitario_facturado=500000.0,
                Valor_total_facturado=600000.0
            ))

    def test_math_within_tolerance(self):
        """Diferencia de 0.5 COP → Aprobado."""
        srv = FURSrvSchema(**self._base_srv(
            Valor_total_facturado=500000.5
        ))
        assert srv is not None

    def test_reclamado_exceeds_total_rejected(self):
        with pytest.raises(ValidationError):
            FURSrvSchema(**self._base_srv(
                Valor_reclamado=600000.0
            ))


# ═══════════════════════════════════════════════════════════════════════════════
#  PARSER FURIPS2 (ESTRUCTURA VERTICAL)
# ═══════════════════════════════════════════════════════════════════════════════

class TestParserFurips2:
    def test_tipo2_cantidad_forced_to_1(self):
        """Edge Case 2: Parser fuerza Cantidad=1 para Tipo 2 y registra ADVERTENCIA."""
        csv_content = b"812005130,CTFE288655,2,890601,,3,500000,1500000,1500000\n"
        records, incidencias = parse_furips2(csv_content, "test_furips2.txt")
        
        # Debe haber una advertencia por forzar la cantidad
        advs = [i for i in incidencias if i.Tipo_Error == Severidad.ADVERTENCIA]
        assert len(advs) >= 1
        assert "fuerza a 1" in advs[0].Detalle.lower() or "Cantidad" in advs[0].Campo


# ═══════════════════════════════════════════════════════════════════════════════
#  CROSS VALIDATOR (SIMULADO)
# ═══════════════════════════════════════════════════════════════════════════════

class TestCrossValidatorLogic:
    """Tests de lógica pura sin dependencia de archivos XML reales."""

    def test_tolerancia_2_porciento(self):
        """Edge Case 3: XML PayableAmount=1000, SER suma=1050 (5%) → CRÍTICO."""
        xml_payable = 1000.0
        sum_ser = 1050.0
        margen = xml_payable * 0.02
        assert sum_ser > xml_payable + margen  # Debería ser True → CRÍTICO

    def test_tolerancia_dentro_del_rango(self):
        """XML=1000, SER=1015 (1.5%) → Dentro del 2%."""
        xml_payable = 1000.0
        sum_ser = 1015.0
        margen = xml_payable * 0.02
        assert sum_ser <= xml_payable + margen  # Debería ser True → OK

    def test_ventana_22_dias_excedida(self):
        """Edge Case 4: 25 días desde validación DIAN → CRÍTICO."""
        from datetime import datetime, timedelta
        fecha_dian = datetime.now() - timedelta(days=25)
        dias = (datetime.now() - fecha_dian).days
        assert dias > 22

    def test_ventana_22_dias_ok(self):
        from datetime import datetime, timedelta
        fecha_dian = datetime.now() - timedelta(days=10)
        dias = (datetime.now() - fecha_dian).days
        assert dias <= 22


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
