import React, { useState, useEffect, useRef } from 'react';
import {
  ShieldCheck, AlertTriangle, CheckCircle, XCircle,
  ArrowRight, ArrowLeft, Search, Loader2, Download, FileSpreadsheet
} from 'lucide-react';

const Step3Validate = ({ sessionData, onContinue, onAdvance, onBack, loading }) => {
  const [searchTerm, setSearchTerm] = useState('');
  const [severityFilter, setSeverityFilter] = useState('TODOS');
  const [validating, setValidating] = useState(false);
  const [validated, setValidated] = useState(false);
  const [valError, setValError] = useState(null);
  const [exportingExcel, setExportingExcel] = useState(false);
  const hasTriggered = useRef(false);

  // Auto-ejecutar la validación al montar
  useEffect(() => {
    if (!hasTriggered.current && !validated && !validating) {
      hasTriggered.current = true;
      runValidation();
    }
  }, []);

  const runValidation = async () => {
    setValidating(true);
    setValError(null);
    try {
      await onContinue();
      setValidated(true);
    } catch (err) {
      setValError(err.message || 'Error al ejecutar la validación');
    } finally {
      setValidating(false);
    }
  };

  // Datos de validación desde sessionData
  const vr = sessionData?.validation_report || {};
  const { total_rules = 0, critical = 0, warnings = 0, ok = 0, can_continue = false, incidencias = [] } = vr;

  // Obtener NIT y factura para el nombre del archivo
  const furData = sessionData?.preview_fur || [];
  const nit = furData[0]?.NIT_PRESTADOR || sessionData?.stats?.nit || 'SIN_NIT';
  const factura = furData[0]?.NUM_FACTURA || sessionData?.stats?.factura || 'SIN_FACTURA';

  // Filtrado de incidencias
  const filteredIncidencias = incidencias.filter(inc => {
    const matchSearch =
      inc.campo?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      inc.detalle?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      inc.archivo?.toLowerCase().includes(searchTerm.toLowerCase());
    const matchSeverity = severityFilter === 'TODOS' || inc.severidad === severityFilter;
    return matchSearch && matchSeverity;
  });

  const getSeverityBadge = (severity) => {
    const styles = {
      'CRÍTICO': 'badge-critico',
      'ADVERTENCIA': 'badge-advertencia',
      'OK': 'badge-ok'
    };
    return <span className={styles[severity] || 'badge-ok'}>{severity}</span>;
  };

  // ── Descargar Excel de hallazgos de validación ──
  const handleDownloadExcel = async () => {
    if (incidencias.length === 0) return;
    setExportingExcel(true);
    try {
      const response = await fetch('/api/download/validation-report', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ incidencias, nit, factura })
      });

      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.error || 'Error al generar el reporte');
      }

      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `Reporte_Validacion_${nit}_${factura}.xlsx`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (error) {
      alert('Error al exportar: ' + error.message);
    } finally {
      setExportingExcel(false);
    }
  };

  // ── Estado: Ejecutando ──
  if (validating) {
    return (
      <div className="space-y-6">
        <div>
          <h2 className="text-2xl font-bold text-white mb-2">Validación de Negocio</h2>
          <p className="text-gray-400">Paso 3 de 5 • Ejecutando validación cruzada...</p>
        </div>
        <div className="card flex flex-col items-center justify-center py-16 gap-4">
          <div className="w-16 h-16 border-4 border-sia-primary/30 border-t-sia-primary rounded-full animate-spin" />
          <h3 className="text-lg font-semibold text-white">Ejecutando Validación Cruzada...</h3>
          <p className="text-sm text-gray-400 text-center max-w-md">
            Cruzando datos FUR con RIPS, XML y CUV. Aplicando reglas de negocio y catálogos CUPS/CUM.
          </p>
        </div>
        <div className="flex justify-between pt-4">
          <button onClick={onBack} className="inline-flex items-center gap-2 px-6 py-3 border border-[#2a2a4e] rounded-lg text-gray-300 font-medium hover:bg-[#2a2a4e] transition-colors">
            <ArrowLeft className="w-4 h-4" /> Volver
          </button>
        </div>
      </div>
    );
  }

  // ── Estado: Error de sistema ──
  if (valError) {
    return (
      <div className="space-y-6">
        <div>
          <h2 className="text-2xl font-bold text-white mb-2">Validación de Negocio</h2>
          <p className="text-gray-400">Paso 3 de 5 • Error en la validación</p>
        </div>
        <div className="bg-red-900/30 border border-red-700/50 rounded-xl p-6">
          <div className="flex items-start gap-3">
            <AlertTriangle className="w-6 h-6 text-red-400 mt-0.5" />
            <div className="flex-1">
              <h3 className="font-semibold text-red-200 mb-2">Error en la Validación</h3>
              <p className="text-sm text-red-300/80 mb-4">{valError}</p>
              <button
                onClick={() => { hasTriggered.current = false; setValError(null); runValidation(); }}
                className="inline-flex items-center gap-2 px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg font-medium transition-colors"
              >
                Reintentar Validación
              </button>
            </div>
          </div>
        </div>
        <div className="flex justify-between pt-4">
          <button onClick={onBack} className="inline-flex items-center gap-2 px-6 py-3 border border-[#2a2a4e] rounded-lg text-gray-300 font-medium hover:bg-[#2a2a4e] transition-colors">
            <ArrowLeft className="w-4 h-4" /> Volver
          </button>
        </div>
      </div>
    );
  }

  // ── Estado: Resultados ──
  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-white mb-2">Validación de Negocio</h2>
        <p className="text-gray-400">Paso 3 de 5 • Cruce de datos y reglas de integridad</p>
      </div>

      {/* Métricas */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="card flex items-center gap-3">
          <div className="w-12 h-12 bg-blue-500/20 rounded-lg flex items-center justify-center">
            <ShieldCheck className="w-6 h-6 text-blue-400" />
          </div>
          <div>
            <p className="text-2xl font-bold text-white">{total_rules}</p>
            <p className="text-sm text-gray-400">Total Reglas</p>
          </div>
        </div>
        <div className="card flex items-center gap-3">
          <div className="w-12 h-12 bg-red-500/20 rounded-lg flex items-center justify-center">
            <XCircle className="w-6 h-6 text-red-400" />
          </div>
          <div>
            <p className="text-2xl font-bold text-red-400">{critical}</p>
            <p className="text-sm text-gray-400">Críticos</p>
          </div>
        </div>
        <div className="card flex items-center gap-3">
          <div className="w-12 h-12 bg-yellow-500/20 rounded-lg flex items-center justify-center">
            <AlertTriangle className="w-6 h-6 text-yellow-400" />
          </div>
          <div>
            <p className="text-2xl font-bold text-yellow-400">{warnings}</p>
            <p className="text-sm text-gray-400">Advertencias</p>
          </div>
        </div>
        <div className="card flex items-center gap-3">
          <div className="w-12 h-12 bg-green-500/20 rounded-lg flex items-center justify-center">
            <CheckCircle className="w-6 h-6 text-green-400" />
          </div>
          <div>
            <p className="text-2xl font-bold text-green-400">{ok}</p>
            <p className="text-sm text-gray-400">Correctos</p>
          </div>
        </div>
      </div>

      {/* Banner de estado + botón descargar */}
      <div className={`border rounded-xl p-4 ${can_continue ? 'bg-green-900/30 border-green-700/50' : 'bg-red-900/30 border-red-700/50'}`}>
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-start gap-3">
            {can_continue
              ? <CheckCircle className="w-6 h-6 text-green-400 mt-0.5 flex-shrink-0" />
              : <XCircle className="w-6 h-6 text-red-400 mt-0.5 flex-shrink-0" />
            }
            <div>
              <p className={`font-semibold text-sm ${can_continue ? 'text-green-200' : 'text-red-200'}`}>
                {can_continue
                  ? 'Validación exitosa. No se encontraron errores críticos.'
                  : `Se encontraron ${critical} error(es) crítico(s) que impiden la continuación.`
                }
              </p>
              {!can_continue && (
                <p className="text-xs text-red-300/70 mt-1">
                  Descarga el reporte Excel para revisar, corregir y re-subir los archivos corregidos.
                </p>
              )}
            </div>
          </div>

          {/* Botón Descargar Excel — siempre visible si hay incidencias */}
          {incidencias.length > 0 && (
            <button
              onClick={handleDownloadExcel}
              disabled={exportingExcel}
              className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg font-medium text-sm transition-all flex-shrink-0 disabled:opacity-50 ${
                can_continue
                  ? 'bg-green-600 hover:bg-green-700 text-white'
                  : 'bg-red-600 hover:bg-red-700 text-white'
              }`}
            >
              {exportingExcel
                ? <><Loader2 className="w-4 h-4 animate-spin" /> Exportando...</>
                : <><FileSpreadsheet className="w-4 h-4" /> Descargar Reporte Excel</>
              }
            </button>
          )}
        </div>
      </div>

      {/* Tabla de incidencias */}
      {incidencias.length > 0 && (
        <div className="card">
          {/* Header tabla */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
            <h3 className="font-semibold text-white">
              Detalle de Validaciones
              <span className="text-gray-400 font-normal ml-2">
                ({filteredIncidencias.length} de {incidencias.length})
              </span>
            </h3>
            <div className="flex items-center gap-2">
              {/* Filtro por severidad */}
              <div className="flex gap-1">
                {['TODOS', 'CRÍTICO', 'ADVERTENCIA', 'OK'].map(sev => (
                  <button
                    key={sev}
                    onClick={() => setSeverityFilter(sev)}
                    className={`px-3 py-1 rounded-lg text-xs font-medium transition-colors ${
                      severityFilter === sev
                        ? sev === 'CRÍTICO' ? 'bg-red-600 text-white'
                          : sev === 'ADVERTENCIA' ? 'bg-yellow-600 text-white'
                          : sev === 'OK' ? 'bg-green-600 text-white'
                          : 'bg-sia-primary text-white'
                        : 'bg-[#2a2a4e] text-gray-400 hover:text-white'
                    }`}
                  >
                    {sev === 'TODOS' ? `Todo (${incidencias.length})` : sev}
                  </button>
                ))}
              </div>
              {/* Búsqueda */}
              <div className="relative">
                <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" />
                <input
                  type="text"
                  placeholder="Buscar..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="input-field pl-9 pr-4 py-2 w-48 text-sm"
                />
              </div>
            </div>
          </div>

          <div className="overflow-x-auto max-h-96">
            <table className="w-full text-sm">
              <thead className="bg-[#0a0a0f] sticky top-0">
                <tr>
                  <th className="px-4 py-3 text-left font-semibold text-gray-300 w-32">Factura</th>
                  <th className="px-4 py-3 text-left font-semibold text-gray-300 w-32">Archivo</th>
                  <th className="px-4 py-3 text-left font-semibold text-gray-300 w-36">Campo</th>
                  <th className="px-4 py-3 text-left font-semibold text-gray-300 w-28">Severidad</th>
                  <th className="px-4 py-3 text-left font-semibold text-gray-300">Detalle</th>
                  <th className="px-4 py-3 text-left font-semibold text-gray-300 w-40">Norma</th>
                  <th className="px-4 py-3 text-left font-semibold text-gray-300 w-40">Sugerencia</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#2a2a4e]">
                {filteredIncidencias.slice(0, 50).map((inc, idx) => (
                  <tr key={idx} className="hover:bg-[#2a2a4e]/50 transition-colors">
                    <td className="px-4 py-3 font-mono text-xs text-purple-300 font-semibold">{inc.num_factura || '—'}</td>
                    <td className="px-4 py-3 text-gray-400 text-xs">{inc.archivo}</td>
                    <td className="px-4 py-3 text-white font-mono text-xs">{inc.campo}</td>
                    <td className="px-4 py-3">{getSeverityBadge(inc.severidad)}</td>
                    <td className="px-4 py-3 text-gray-300 text-xs">{inc.detalle}</td>
                    <td className="px-4 py-3 text-gray-500 text-xs">{inc.norma}</td>
                    <td className="px-4 py-3 text-gray-400 text-xs">{inc.sugerencia}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {filteredIncidencias.length > 50 && (
              <div className="p-3 text-center text-sm text-gray-500 border-t border-[#2a2a4e]">
                Mostrando 50 de {filteredIncidencias.length} incidencias. Descarga el Excel para ver todas.
              </div>
            )}
          </div>

          {/* Footer con botón descargar secundario */}
          {incidencias.length > 0 && (
            <div className="mt-4 pt-4 border-t border-[#2a2a4e] flex justify-end">
              <button
                onClick={handleDownloadExcel}
                disabled={exportingExcel}
                className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium text-sm transition-colors disabled:opacity-50"
              >
                {exportingExcel
                  ? <><Loader2 className="w-4 h-4 animate-spin" /> Exportando...</>
                  : <><Download className="w-4 h-4" /> Exportar {incidencias.length} hallazgos a Excel</>
                }
              </button>
            </div>
          )}
        </div>
      )}

      {/* Botones de acción */}
      <div className="flex justify-between pt-4">
        <button
          onClick={onBack}
          className="inline-flex items-center gap-2 px-6 py-3 border border-[#2a2a4e] rounded-lg text-gray-300 font-medium hover:bg-[#2a2a4e] transition-colors"
        >
          ← Volver
        </button>
        <button
          onClick={onAdvance}
          disabled={!can_continue || loading}
          className={`inline-flex items-center gap-2 px-6 py-3 rounded-lg font-medium transition-all ${
            !can_continue || loading
              ? 'bg-[#2a2a4e] text-gray-500 cursor-not-allowed'
              : 'bg-gradient-to-r from-sia-primary to-sia-secondary hover:from-sia-secondary hover:to-sia-primary text-white shadow-lg shadow-purple-900/30'
          }`}
        >
          {loading ? 'Procesando...' : 'Continuar al Empaquetado'}
          <ArrowRight className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
};
export default Step3Validate;
