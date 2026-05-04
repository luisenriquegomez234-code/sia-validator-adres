import React from 'react';
import { Download, FileArchive, FileSpreadsheet, RefreshCw, CheckCircle2, Clock } from 'lucide-react';

const Step5Download = ({ sessionId, zipReady, onDownloadZip, onDownloadExcel, onReset, startTime }) => {
  const elapsed = startTime ? Math.round((Date.now() - startTime) / 1000) : 0;

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="text-center py-6">
        <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-gradient-to-br from-sia-success to-emerald-400 flex items-center justify-center">
          <CheckCircle2 className="w-8 h-8 text-white" />
        </div>
        <h2 className="text-2xl font-bold text-gray-800">Proceso Completado</h2>
        <p className="text-gray-500 mt-2">Todos los archivos han sido validados y empaquetados.</p>
      </div>

      {/* Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white rounded-xl border shadow-sm p-5 text-center">
          <Clock className="w-6 h-6 mx-auto text-sia-secondary mb-2" />
          <p className="text-xl font-bold text-gray-800">{elapsed}s</p>
          <p className="text-xs text-gray-500">Tiempo total</p>
        </div>
        <div className="bg-white rounded-xl border shadow-sm p-5 text-center">
          <CheckCircle2 className="w-6 h-6 mx-auto text-sia-success mb-2" />
          <p className="text-xl font-bold text-gray-800">{zipReady ? '100%' : '—'}</p>
          <p className="text-xs text-gray-500">Éxito</p>
        </div>
        <div className="bg-white rounded-xl border shadow-sm p-5 text-center">
          <FileArchive className="w-6 h-6 mx-auto text-sia-primary mb-2" />
          <p className="text-xl font-bold text-gray-800">{zipReady ? 'Listo' : 'N/A'}</p>
          <p className="text-xs text-gray-500">ZIP ADRES</p>
        </div>
      </div>

      {/* Download Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white rounded-2xl border-2 border-emerald-100 shadow-md p-6 hover:shadow-lg transition-shadow">
          <div className="flex items-center gap-3 mb-4">
            <div className="w-12 h-12 rounded-xl bg-emerald-100 flex items-center justify-center">
              <FileSpreadsheet className="w-6 h-6 text-emerald-600" />
            </div>
            <div>
              <h3 className="font-bold text-gray-800">Reporte Excel</h3>
              <p className="text-xs text-gray-500">Auditoría de incidencias</p>
            </div>
          </div>
          <button onClick={onDownloadExcel}
            className="w-full py-3 rounded-xl bg-emerald-600 text-white font-semibold text-sm hover:bg-emerald-700 transition-colors flex items-center justify-center gap-2">
            <Download className="w-4 h-4" /> Descargar Excel
          </button>
        </div>

        <div className={`bg-white rounded-2xl border-2 shadow-md p-6 transition-shadow
          ${zipReady ? 'border-sia-primary/20 hover:shadow-lg' : 'border-gray-200 opacity-60'}`}>
          <div className="flex items-center gap-3 mb-4">
            <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${zipReady ? 'bg-blue-100' : 'bg-gray-100'}`}>
              <FileArchive className={`w-6 h-6 ${zipReady ? 'text-sia-primary' : 'text-gray-400'}`} />
            </div>
            <div>
              <h3 className="font-bold text-gray-800">ZIP ADRES</h3>
              <p className="text-xs text-gray-500">{zipReady ? 'Paquete listo para radicar' : 'No disponible (errores)'}</p>
            </div>
          </div>
          <button onClick={onDownloadZip} disabled={!zipReady}
            className={`w-full py-3 rounded-xl font-semibold text-sm flex items-center justify-center gap-2
              ${zipReady ? 'bg-sia-primary text-white hover:bg-blue-700' : 'bg-gray-200 text-gray-400 cursor-not-allowed'}`}>
            <Download className="w-4 h-4" /> {zipReady ? 'Descargar ZIP' : 'ZIP no disponible'}
          </button>
        </div>
      </div>

      {/* Reset */}
      <div className="text-center">
        <button onClick={onReset}
          className="px-8 py-3 rounded-xl text-sm font-medium text-gray-600 border border-gray-300 hover:bg-gray-50 flex items-center gap-2 mx-auto">
          <RefreshCw className="w-4 h-4" /> Nueva Radicación
        </button>
      </div>
    </div>
  );
};

export default Step5Download;
