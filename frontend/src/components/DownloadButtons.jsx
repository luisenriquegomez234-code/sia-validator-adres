import React from 'react';
import { Download, FileArchive } from 'lucide-react';
import { downloadZip, downloadReport } from '../services/api';

const DownloadButtons = ({ report, zipReady, sessionId }) => {
  if (!report || report.length === 0) return null;

  const hasCritical = report.some(inc => inc.Tipo_Error === 'CRÍTICO');

  const handleDownloadExcel = () => {
    if (sessionId) {
      downloadReport(sessionId);
    }
  };

  const handleDownloadZip = () => {
    if (zipReady && sessionId) {
      downloadZip(sessionId);
    }
  };

  return (
    <div className="mt-6 flex space-x-4">
      <button 
        onClick={handleDownloadExcel}
        className="flex items-center px-4 py-2 bg-white border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-sia-primary"
      >
        <Download className="w-4 h-4 mr-2 text-green-600" />
        Descargar Excel
      </button>

      <button 
        onClick={handleDownloadZip}
        disabled={!zipReady || hasCritical}
        className={`flex items-center px-4 py-2 rounded-md shadow-sm text-sm font-medium text-white focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-sia-primary
          ${(!zipReady || hasCritical) 
            ? 'bg-gray-400 cursor-not-allowed opacity-70' 
            : 'bg-sia-primary hover:bg-blue-700'}`}
        title={hasCritical ? "El ZIP no se generó porque existen errores CRÍTICOS." : "Descargar paquete listo para radicar."}
      >
        <FileArchive className="w-4 h-4 mr-2" />
        Descargar ZIP ADRES
      </button>
    </div>
  );
};

export default DownloadButtons;
