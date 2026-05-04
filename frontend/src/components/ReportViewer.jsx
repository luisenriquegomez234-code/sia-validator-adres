import React from 'react';

const ReportViewer = ({ report }) => {
  if (!report || report.length === 0) return null;

  const getSeverityBadge = (severity) => {
    switch(severity) {
      case 'CRÍTICO':
        return <span className="px-2 py-1 bg-red-600 text-white text-xs font-bold rounded-full">🔴 CRÍTICO</span>;
      case 'ADVERTENCIA':
        return <span className="px-2 py-1 bg-yellow-500 text-white text-xs font-bold rounded-full">🟡 ADVERTENCIA</span>;
      case 'OK':
        return <span className="px-2 py-1 bg-green-500 text-white text-xs font-bold rounded-full">🟢 OK</span>;
      default:
        return <span className="px-2 py-1 bg-gray-500 text-white text-xs font-bold rounded-full">{severity}</span>;
    }
  };

  return (
    <div className="mt-8 bg-white rounded-lg shadow border border-gray-200 overflow-hidden">
      <div className="px-6 py-4 border-b border-gray-200 bg-gray-50">
        <h3 className="text-lg font-semibold text-gray-800">Reporte de Incidencias</h3>
      </div>
      <div className="overflow-x-auto max-h-96">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50 sticky top-0">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Severidad</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Factura</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Archivo / Campo</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Detalle</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Norma / Sugerencia</th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {report.map((incidencia, idx) => (
              <tr key={idx} className="hover:bg-gray-50">
                <td className="px-6 py-4 whitespace-nowrap">
                  {getSeverityBadge(incidencia.Tipo_Error)}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                  {incidencia.Factura}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                  <div className="font-semibold text-gray-700">{incidencia.Archivo}</div>
                  <div className="text-xs">{incidencia.Campo}</div>
                </td>
                <td className="px-6 py-4 text-sm text-gray-700 max-w-xs truncate" title={incidencia.Detalle}>
                  {incidencia.Detalle}
                </td>
                <td className="px-6 py-4 text-sm">
                  <div className="text-xs text-gray-400">{incidencia.Norma_Referencia}</div>
                  <div className="italic text-sia-secondary text-xs mt-1">{incidencia.Sugerencia_Correccion}</div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default ReportViewer;
