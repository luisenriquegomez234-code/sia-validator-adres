import React from 'react';
import { Loader2, CheckCircle, AlertCircle } from 'lucide-react';

const StatusBar = ({ status, error }) => {
  // status: 'waiting', 'processing', 'validating', 'completed', 'error'

  const getStatusContent = () => {
    switch (status) {
      case 'waiting':
        return null;
      case 'processing':
      case 'validating':
        return (
          <div className="flex items-center text-sia-primary bg-blue-50 p-4 rounded-lg border border-blue-100">
            <Loader2 className="w-5 h-5 animate-spin mr-3" />
            <span className="font-medium">
              {status === 'processing' ? 'Procesando archivos y validando reglas...' : 'Generando reportes y empaquetando...'}
            </span>
          </div>
        );
      case 'completed':
        return (
          <div className="flex items-center text-green-700 bg-green-50 p-4 rounded-lg border border-green-100">
            <CheckCircle className="w-5 h-5 mr-3" />
            <span className="font-medium">Validación completada con éxito.</span>
          </div>
        );
      case 'error':
        return (
          <div className="flex items-center text-red-700 bg-red-50 p-4 rounded-lg border border-red-100">
            <AlertCircle className="w-5 h-5 mr-3" />
            <span className="font-medium">Error: {error || 'Ha ocurrido un error inesperado.'}</span>
          </div>
        );
      default:
        return null;
    }
  };

  return (
    <div className="mt-4">
      {getStatusContent()}
    </div>
  );
};

export default StatusBar;
