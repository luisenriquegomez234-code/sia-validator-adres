import { useState, useEffect, useRef } from 'react';
import {
  AlertTriangle, CheckCircle, FileSpreadsheet,
  ArrowLeft, Download, Search, ChevronDown, ChevronUp, Loader2, Table2
} from 'lucide-react';

export default function Step2Map({ sessionData, onConfirm, onBack, onRunMap, loading }) {
  // ── Estado local del resultado del mapeo ──
  const [mapResult, setMapResult] = useState(null);   // respuesta completa de la API
  const [mapping, setMapping]     = useState(false);
  const [mapError, setMapError]   = useState(null);
  const [showFurTable, setShowFurTable] = useState(false);
  const [showSerTable, setShowSerTable] = useState(false);
  const [searchTerm, setSearchTerm]     = useState('');
  const [exportingExcel, setExportingExcel]   = useState(false);
  const [exportingMapData, setExportingMapData] = useState(false);
  const hasTriggered = useRef(false);

  // Auto-ejecutar al montar
  useEffect(() => {
    if (!hasTriggered.current && onRunMap && !mapResult && !mapping) {
      hasTriggered.current = true;
      runMapping();
    }
  }, []);

  const runMapping = async () => {
    setMapping(true);
    setMapError(null);
    try {
      const result = await onRunMap(); // ← ahora retorna la respuesta
      setMapResult(result || {});
    } catch (err) {
      setMapError(err.message || 'Error al ejecutar el mapeo');
    } finally {
      setMapping(false);
    }
  };

  // Leer datos desde estado local (fuente de verdad)
  const furData    = mapResult?.preview_fur  || [];
  const serData    = mapResult?.preview_ser  || [];
  const incidencias = mapResult?.incidencias || [];
  const stats      = mapResult?.stats        || {};

  const totalFurRows = stats.total_fur_rows ?? furData.length;
  const totalSerRows = stats.total_ser_rows ?? serData.length;
  const totalCriticos    = incidencias.filter(i => i.severidad === 'CRÍTICO').length;
  const totalAdvertencias = incidencias.filter(i => i.severidad === 'ADVERTENCIA').length;
  const totalHallazgos   = totalCriticos + totalAdvertencias;

  const filteredIncidencias = incidencias.filter(inc =>
    inc.campo?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    inc.detalle?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    inc.archivo?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const canConfirm = !!mapResult && totalCriticos === 0 && !mapping && !loading;

  const nit     = furData[0]?.NIT_PRESTADOR || 'SIN_NIT';
  const factura = furData[0]?.NUM_FACTURA   || 'SIN_FACTURA';

  // ── Descargar hallazgos ──
  const handleDownloadExcel = async () => {
    setExportingExcel(true);
    try {
      const res = await fetch('/api/download/map-report', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ incidencias, nit, factura })
      });
      if (!res.ok) throw new Error((await res.json().catch(() => ({}))).error || 'Error al generar reporte');
      const blob = await res.blob();
      const url  = window.URL.createObjectURL(blob);
      const a    = document.createElement('a');
      a.href     = url;
      a.download = `Reporte_Mapeo_${nit}_${factura}.xlsx`;
      document.body.appendChild(a); a.click();
      window.URL.revokeObjectURL(url); document.body.removeChild(a);
    } catch (e) { alert('Error exportar hallazgos: ' + e.message); }
    finally { setExportingExcel(false); }
  };

  // ── Descargar mapeo completo FUR + SER ──
  const handleDownloadMapData = async () => {
    setExportingMapData(true);
    try {
      // Enviar todos los datos (no solo preview)
      const allFur = sessionData?.preview_fur || furData;
      const allSer = sessionData?.preview_ser || serData;
      const res = await fetch('/api/download/map-data', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ fur_data: allFur, ser_data: allSer, nit, factura })
      });
      if (!res.ok) throw new Error((await res.json().catch(() => ({}))).error || 'Error al generar Excel');
      const blob = await res.blob();
      const url  = window.URL.createObjectURL(blob);
      const a    = document.createElement('a');
      a.href     = url;
      a.download = `Mapeo_${nit}_${factura}.xlsx`;
      document.body.appendChild(a); a.click();
      window.URL.revokeObjectURL(url); document.body.removeChild(a);
    } catch (e) { alert('Error exportar mapeo: ' + e.message); }
    finally { setExportingMapData(false); }
  };

  const getSeverityBadge = (s) => {
    const cls = { 'CRÍTICO': 'badge-critico', 'ADVERTENCIA': 'badge-advertencia', 'OK': 'badge-ok' };
    return <span className={cls[s] || 'badge-ok'}>{s}</span>;
  };

  // ── Spinner ──
  if (mapping) return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white mb-2">Mapeo FURIPS → JSON</h2>
        <p className="text-gray-400">Paso 2 de 5 • Procesando archivos...</p>
      </div>
      <div className="card flex flex-col items-center justify-center py-16 gap-4">
        <div className="w-16 h-16 border-4 border-sia-primary/30 border-t-sia-primary rounded-full animate-spin" />
        <h3 className="text-lg font-semibold text-white">Ejecutando Mapeo...</h3>
        <p className="text-sm text-gray-400 text-center max-w-md">
          Parseando FURIPS1 y FURIPS2, normalizando datos y aplicando reglas de negocio.
        </p>
      </div>
      <div className="flex justify-between pt-4">
        <button onClick={onBack} className="inline-flex items-center gap-2 px-6 py-3 border border-[#2a2a4e] rounded-lg text-gray-300 font-medium hover:bg-[#2a2a4e] transition-colors">
          <ArrowLeft className="w-4 h-4" /> Volver
        </button>
      </div>
    </div>
  );

  // ── Error ──
  if (mapError) return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white mb-2">Mapeo FURIPS → JSON</h2>
        <p className="text-gray-400">Paso 2 de 5 • Error en el mapeo</p>
      </div>
      <div className="bg-red-900/30 border border-red-700/50 rounded-xl p-6">
        <div className="flex items-start gap-3">
          <AlertTriangle className="w-6 h-6 text-red-400 mt-0.5" />
          <div className="flex-1">
            <h3 className="font-semibold text-red-200 mb-2">Error en el Mapeo</h3>
            <p className="text-sm text-red-300/80 mb-4">{mapError}</p>
            <button onClick={() => { hasTriggered.current = false; setMapError(null); runMapping(); }}
              className="inline-flex items-center gap-2 px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg font-medium transition-colors">
              Reintentar Mapeo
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

  // ── Resultados ──
  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-white mb-2">Mapeo FURIPS → JSON</h2>
        <p className="text-gray-400">Paso 2 de 5 • Revisa los datos mapeados</p>
      </div>

      {/* Métricas */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="card flex items-center gap-3">
          <div className="w-12 h-12 bg-blue-500/20 rounded-lg flex items-center justify-center">
            <FileSpreadsheet className="w-6 h-6 text-blue-400" />
          </div>
          <div>
            <p className="text-2xl font-bold text-white">{totalFurRows}</p>
            <p className="text-sm text-gray-400">Filas FUR</p>
          </div>
        </div>
        <div className="card flex items-center gap-3">
          <div className="w-12 h-12 bg-cyan-500/20 rounded-lg flex items-center justify-center">
            <FileSpreadsheet className="w-6 h-6 text-cyan-400" />
          </div>
          <div>
            <p className="text-2xl font-bold text-white">{totalSerRows}</p>
            <p className="text-sm text-gray-400">Filas SER</p>
          </div>
        </div>
        <div className="card flex items-center gap-3">
          <div className="w-12 h-12 bg-yellow-500/20 rounded-lg flex items-center justify-center">
            <AlertTriangle className="w-6 h-6 text-yellow-400" />
          </div>
          <div>
            <p className="text-2xl font-bold text-yellow-400">{totalAdvertencias}</p>
            <p className="text-sm text-gray-400">Advertencias</p>
          </div>
        </div>
        <div className="card flex items-center gap-3">
          <div className="w-12 h-12 bg-red-500/20 rounded-lg flex items-center justify-center">
            <AlertTriangle className="w-6 h-6 text-red-400" />
          </div>
          <div>
            <p className="text-2xl font-bold text-red-400">{totalCriticos}</p>
            <p className="text-sm text-gray-400">Críticos</p>
          </div>
        </div>
      </div>

      {/* Banner éxito sin hallazgos */}
      {totalHallazgos === 0 && mapResult && (
        <div className="bg-green-900/30 border border-green-700/50 rounded-xl p-4">
          <div className="flex items-start justify-between gap-4">
            <div className="flex items-start gap-3">
              <CheckCircle className="w-5 h-5 text-green-400 mt-0.5 flex-shrink-0" />
              <div>
                <h3 className="font-semibold text-green-200 mb-1">¡Mapeo exitoso sin hallazgos!</h3>
                <p className="text-sm text-green-300/80">
                  {totalFurRows} registros FUR y {totalSerRows} servicios procesados correctamente.
                </p>
              </div>
            </div>
            {/* Botón descargar mapeo */}
            <button onClick={handleDownloadMapData} disabled={exportingMapData}
              className="inline-flex items-center gap-2 px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg font-medium text-sm transition-colors disabled:opacity-50 flex-shrink-0">
              {exportingMapData
                ? <><Loader2 className="w-4 h-4 animate-spin" /> Exportando...</>
                : <><Download className="w-4 h-4" /> Descargar Mapeo Excel</>}
            </button>
          </div>
        </div>
      )}

      {/* Banner hallazgos */}
      {totalHallazgos > 0 && (
        <div className={`border rounded-xl p-4 ${totalCriticos > 0 ? 'bg-red-900/30 border-red-700/50' : 'bg-yellow-900/30 border-yellow-700/50'}`}>
          <div className="flex items-start justify-between gap-4">
            <div className="flex items-start gap-3">
              <AlertTriangle className={`w-5 h-5 mt-0.5 flex-shrink-0 ${totalCriticos > 0 ? 'text-red-400' : 'text-yellow-400'}`} />
              <div>
                <h3 className={`font-semibold mb-1 ${totalCriticos > 0 ? 'text-red-200' : 'text-yellow-200'}`}>
                  {totalHallazgos} hallazgo(s) detectado(s)
                </h3>
                <p className={`text-sm ${totalCriticos > 0 ? 'text-red-300/80' : 'text-yellow-300/80'}`}>
                  {totalCriticos > 0
                    ? `${totalCriticos} crítico(s) impiden continuar. Descarga el reporte para corregir.`
                    : `${totalAdvertencias} advertencia(s). Puedes continuar o revisar el reporte.`}
                </p>
              </div>
            </div>
            <div className="flex flex-col gap-2 flex-shrink-0">
              <button onClick={handleDownloadExcel} disabled={exportingExcel}
                className={`inline-flex items-center gap-2 px-4 py-2 text-white rounded-lg font-medium text-sm transition-colors disabled:opacity-50 ${totalCriticos > 0 ? 'bg-red-600 hover:bg-red-700' : 'bg-yellow-600 hover:bg-yellow-700'}`}>
                {exportingExcel ? <><Loader2 className="w-4 h-4 animate-spin" /> Exportando...</> : <><Download className="w-4 h-4" /> Exportar Hallazgos</>}
              </button>
              <button onClick={handleDownloadMapData} disabled={exportingMapData}
                className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium text-sm transition-colors disabled:opacity-50">
                {exportingMapData ? <><Loader2 className="w-4 h-4 animate-spin" /> Exportando...</> : <><FileSpreadsheet className="w-4 h-4" /> Descargar Mapeo Excel</>}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Tabla Incidencias */}
      {incidencias.length > 0 && (
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-semibold text-white">Incidencias ({incidencias.length})</h3>
            <div className="relative">
              <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" />
              <input type="text" placeholder="Buscar..." value={searchTerm}
                onChange={e => setSearchTerm(e.target.value)}
                className="input-field pl-9 pr-4 py-2 w-56 text-sm" />
            </div>
          </div>
          <div className="overflow-x-auto max-h-72">
            <table className="w-full text-sm">
              <thead className="bg-[#0a0a0f] sticky top-0">
                <tr>
                  <th className="px-4 py-3 text-left font-semibold text-gray-300 w-32">Factura</th>
                  <th className="px-4 py-3 text-left font-semibold text-gray-300">Campo</th>
                  <th className="px-4 py-3 text-left font-semibold text-gray-300">Detalle</th>
                  <th className="px-4 py-3 text-left font-semibold text-gray-300 w-28">Severidad</th>
                  <th className="px-4 py-3 text-left font-semibold text-gray-300">Norma</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#2a2a4e]">
                {filteredIncidencias.slice(0, 15).map((inc, idx) => (
                  <tr key={idx} className="hover:bg-[#2a2a4e]/50 transition-colors">
                    <td className="px-4 py-3 font-mono text-xs text-purple-300 font-semibold">{inc.num_factura || '—'}</td>
                    <td className="px-4 py-3 text-white font-mono text-xs">{inc.campo}</td>
                    <td className="px-4 py-3 text-gray-300 text-xs">{inc.detalle}</td>
                    <td className="px-4 py-3">{getSeverityBadge(inc.severidad)}</td>
                    <td className="px-4 py-3 text-gray-500 text-xs">{inc.norma}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {filteredIncidencias.length > 15 && (
              <div className="p-3 text-center text-sm text-gray-500 border-t border-[#2a2a4e]">
                Mostrando 15 de {filteredIncidencias.length}. Descarga el Excel para ver todas.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Vista previa FUR */}
      {furData.length > 0 && (
        <div className="card">
          <button onClick={() => setShowFurTable(!showFurTable)}
            className="w-full flex items-center justify-between text-left">
            <span className="flex items-center gap-2 text-sm font-medium text-sia-primary">
              <Table2 className="w-4 h-4" />
              Vista previa FUR Primera Vez ({totalFurRows} registros)
            </span>
            {showFurTable ? <ChevronUp className="w-4 h-4 text-gray-400" /> : <ChevronDown className="w-4 h-4 text-gray-400" />}
          </button>
          {showFurTable && (
            <div className="overflow-x-auto mt-4 max-h-60">
              <table className="w-full text-sm">
                <thead className="bg-[#0a0a0f] sticky top-0">
                  <tr>
                    <th className="px-4 py-3 text-left font-semibold text-gray-300">Factura</th>
                    <th className="px-4 py-3 text-left font-semibold text-gray-300">NIT</th>
                    <th className="px-4 py-3 text-left font-semibold text-gray-300">Paciente</th>
                    <th className="px-4 py-3 text-left font-semibold text-gray-300">Documento</th>
                    <th className="px-4 py-3 text-left font-semibold text-gray-300">Fecha Evento</th>
                    <th className="px-4 py-3 text-left font-semibold text-gray-300">Naturaleza</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#2a2a4e]">
                  {furData.slice(0, 10).map((row, idx) => (
                    <tr key={idx} className="hover:bg-[#2a2a4e]/50">
                      <td className="px-4 py-3 text-purple-300 font-mono text-xs font-semibold">{row.NUM_FACTURA}</td>
                      <td className="px-4 py-3 text-gray-400 text-xs">{row.NIT_PRESTADOR || '—'}</td>
                      <td className="px-4 py-3 text-gray-300 text-xs">{row.Primer_nombre_victima} {row.Primer_apellido_victima}</td>
                      <td className="px-4 py-3 text-gray-400 text-xs">{row.Tipo_documento_identidad_victima} {row.Numero_documento_identidad_victima}</td>
                      <td className="px-4 py-3 text-gray-300 text-xs">{row.Fecha_de_ocurrencia_evento}</td>
                      <td className="px-4 py-3 text-gray-300 text-xs">{row.Naturaleza_del_evento}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {furData.length > 10 && <div className="p-2 text-center text-xs text-gray-500">Mostrando 10 de {totalFurRows}. Descarga el Excel para ver todos.</div>}
            </div>
          )}
        </div>
      )}

      {/* Vista previa SER */}
      {serData.length > 0 && (
        <div className="card">
          <button onClick={() => setShowSerTable(!showSerTable)}
            className="w-full flex items-center justify-between text-left">
            <span className="flex items-center gap-2 text-sm font-medium text-cyan-400">
              <Table2 className="w-4 h-4" />
              Vista previa FUR Servicios ({totalSerRows} registros)
            </span>
            {showSerTable ? <ChevronUp className="w-4 h-4 text-gray-400" /> : <ChevronDown className="w-4 h-4 text-gray-400" />}
          </button>
          {showSerTable && (
            <div className="overflow-x-auto mt-4 max-h-60">
              <table className="w-full text-sm">
                <thead className="bg-[#0a0a0f] sticky top-0">
                  <tr>
                    <th className="px-4 py-3 text-left font-semibold text-gray-300">Factura</th>
                    <th className="px-4 py-3 text-left font-semibold text-gray-300">Tipo Servicio</th>
                    <th className="px-4 py-3 text-left font-semibold text-gray-300">Código</th>
                    <th className="px-4 py-3 text-left font-semibold text-gray-300">Descripción</th>
                    <th className="px-4 py-3 text-left font-semibold text-gray-300">Cantidad</th>
                    <th className="px-4 py-3 text-left font-semibold text-gray-300">Vr. Unitario</th>
                    <th className="px-4 py-3 text-left font-semibold text-gray-300">Vr. Total</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#2a2a4e]">
                  {serData.slice(0, 10).map((row, idx) => (
                    <tr key={idx} className="hover:bg-[#2a2a4e]/50">
                      <td className="px-4 py-3 text-purple-300 font-mono text-xs font-semibold">{row.NUM_FACTURA}</td>
                      <td className="px-4 py-3 text-gray-300 text-xs text-center">{row.Tipo_de_servicio}</td>
                      <td className="px-4 py-3 text-gray-300 font-mono text-xs">{row.Codigo_del_servicio || row.Codificacion_CUPS || '—'}</td>
                      <td className="px-4 py-3 text-gray-400 text-xs max-w-xs truncate">{row.Descripcion_del_servicio_o_elemento_reclamado}</td>
                      <td className="px-4 py-3 text-gray-300 text-xs text-center">{row.Cantidad_de_servicios}</td>
                      <td className="px-4 py-3 text-gray-300 text-xs">{row.Valor_unitario_facturado?.toLocaleString('es-CO', {style:'currency', currency:'COP', minimumFractionDigits:0})}</td>
                      <td className="px-4 py-3 text-green-400 text-xs font-semibold">{row.Valor_total_facturado?.toLocaleString('es-CO', {style:'currency', currency:'COP', minimumFractionDigits:0})}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {serData.length > 10 && <div className="p-2 text-center text-xs text-gray-500">Mostrando 10 de {totalSerRows}. Descarga el Excel para ver todos.</div>}
            </div>
          )}
        </div>
      )}

      {/* Botones de acción */}
      <div className="flex justify-between pt-4">
        <button onClick={onBack} disabled={loading || mapping}
          className="inline-flex items-center gap-2 px-6 py-3 border border-[#2a2a4e] rounded-lg text-gray-300 font-medium hover:bg-[#2a2a4e] transition-colors disabled:opacity-50">
          <ArrowLeft className="w-4 h-4" /> Volver
        </button>
        <button onClick={onConfirm} disabled={!canConfirm}
          className={`inline-flex items-center gap-2 px-6 py-3 rounded-lg font-medium transition-all ${!canConfirm
            ? 'bg-[#2a2a4e] text-gray-500 cursor-not-allowed'
            : 'bg-gradient-to-r from-sia-primary to-sia-secondary hover:from-sia-secondary hover:to-sia-primary text-white shadow-lg shadow-purple-900/30'}`}>
          {loading ? <><Loader2 className="w-4 h-4 animate-spin" /> Procesando...</> : <>Confirmar Mapeo <CheckCircle className="w-4 h-4" /></>}
        </button>
      </div>
    </div>
  );
}