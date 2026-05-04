import {
    CheckCircle,
    Download,
    FileSpreadsheet,
    Package,
    RotateCcw,
    FileCheck,
    AlertTriangle
} from 'lucide-react';

export default function Step5Complete({ sessionData, onNewProcess, sessionId }) {
    const zipReady = sessionData?.zip_ready || false;
    const renamedFiles = sessionData?.renamed_files || [];
    const validationReport = sessionData?.validation_report || {};
    const zipSize = sessionData?.zip_size || 0;

    const formatFileSize = (bytes) => {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    };

    const handleDownloadZip = () => {
        window.location.href = `/api/download/zip/${sessionId}`;
    };

    const handleDownloadExcel = () => {
        window.location.href = `/api/download/excel/${sessionId}`;
    };

    return (
        <div className="space-y-6">
            {/* Header con estado */}
            <div className="text-center">
                <div className="inline-flex items-center justify-center w-20 h-20 rounded-full bg-gradient-to-br from-green-500 to-green-600 mb-4 shadow-lg shadow-green-900/30">
                    <CheckCircle className="w-10 h-10 text-white" />
                </div>
                <h2 className="text-2xl font-bold text-white mb-2">
                    ¡Proceso Completado!
                </h2>
                <p className="text-gray-400">
                    Paso 5 de 5 • Tu reclamación está lista para radicación
                </p>
            </div>

            {/* Resumen del proceso */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="card flex items-center gap-3">
                    <div className="w-12 h-12 bg-blue-500/20 rounded-lg flex items-center justify-center">
                        <FileCheck className="w-6 h-6 text-blue-400" />
                    </div>
                    <div>
                        <p className="text-2xl font-bold text-white">
                            {validationReport.total_rules || 0}
                        </p>
                        <p className="text-sm text-gray-400">Reglas validadas</p>
                    </div>
                </div>

                <div className="card flex items-center gap-3">
                    <div className="w-12 h-12 bg-green-500/20 rounded-lg flex items-center justify-center">
                        <Package className="w-6 h-6 text-green-400" />
                    </div>
                    <div>
                        <p className="text-2xl font-bold text-white">{renamedFiles.length}</p>
                        <p className="text-sm text-gray-400">Archivos empaquetados</p>
                    </div>
                </div>

                <div className="card flex items-center gap-3">
                    <div className="w-12 h-12 bg-purple-500/20 rounded-lg flex items-center justify-center">
                        <FileSpreadsheet className="w-6 h-6 text-purple-400" />
                    </div>
                    <div>
                        <p className="text-2xl font-bold text-white">
                            {formatFileSize(zipSize)}
                        </p>
                        <p className="text-sm text-gray-400">Tamaño del ZIP</p>
                    </div>
                </div>
            </div>

            {/* Estado del ZIP */}
            {zipReady ? (
                <div className="bg-green-900/30 border border-green-700/50 rounded-xl p-6">
                    <div className="flex items-start gap-4">
                        <div className="w-12 h-12 rounded-full bg-green-600/30 flex items-center justify-center flex-shrink-0">
                            <CheckCircle className="w-6 h-6 text-green-400" />
                        </div>
                        <div className="flex-1">
                            <h3 className="text-lg font-semibold text-green-200 mb-2">
                                ¡ZIP listo para descarga!
                            </h3>
                            <p className="text-sm text-green-300/80 mb-4">
                                El paquete cumple con todos los requisitos de la guía de nombramiento ADRES.
                                Contiene {renamedFiles.length} archivos correctamente renombrados y validados.
                            </p>

                            {/* Lista de archivos empaquetados */}
                            {renamedFiles.length > 0 && (
                                <div className="bg-[#0a0a0f] rounded-lg p-4 mb-4 max-h-48 overflow-y-auto">
                                    <p className="text-xs text-gray-400 mb-2 font-semibold">Archivos incluidos:</p>
                                    <ul className="space-y-1">
                                        {renamedFiles.map((file, idx) => (
                                            <li key={idx} className="text-sm text-gray-300 font-mono flex items-center gap-2">
                                                <span className="w-1.5 h-1.5 rounded-full bg-green-500"></span>
                                                {file}
                                            </li>
                                        ))}
                                    </ul>
                                </div>
                            )}
                        </div>
                    </div>
                </div>
            ) : (
                <div className="bg-yellow-900/30 border border-yellow-700/50 rounded-xl p-6">
                    <div className="flex items-start gap-4">
                        <div className="w-12 h-12 rounded-full bg-yellow-600/30 flex items-center justify-center flex-shrink-0">
                            <AlertTriangle className="w-6 h-6 text-yellow-400" />
                        </div>
                        <div className="flex-1">
                            <h3 className="text-lg font-semibold text-yellow-200 mb-2">
                                ZIP no generado
                            </h3>
                            <p className="text-sm text-yellow-300/80">
                                Se detectaron errores críticos durante la validación.
                                Descarga el reporte Excel para revisar los detalles y corregir los archivos fuente.
                            </p>
                        </div>
                    </div>
                </div>
            )}

            {/* Botones de acción */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* Descargar ZIP */}
                <button
                    onClick={handleDownloadZip}
                    disabled={!zipReady}
                    className={`
            btn-primary py-4 px-6
            ${!zipReady ? 'opacity-50 cursor-not-allowed' : 'hover:shadow-purple-900/50'}
          `}
                >
                    <Download className="w-5 h-5" />
                    <div className="text-left">
                        <p className="font-semibold">Descargar ZIP</p>
                        <p className="text-xs opacity-80">
                            {zipReady ? 'Listo para radicación' : 'No disponible'}
                        </p>
                    </div>
                </button>

                {/* Descargar Excel */}
                <button
                    onClick={handleDownloadExcel}
                    className="btn-secondary py-4 px-6"
                >
                    <FileSpreadsheet className="w-5 h-5" />
                    <div className="text-left">
                        <p className="font-semibold">Descargar Excel</p>
                        <p className="text-xs opacity-80">Reporte de incidencias</p>
                    </div>
                </button>
            </div>

            {/* Botón Nuevo Proceso */}
            <div className="pt-4 border-t border-[#2a2a4e]">
                <button
                    onClick={onNewProcess}
                    className="w-full btn-secondary py-4"
                >
                    <RotateCcw className="w-5 h-5" />
                    <span className="font-semibold">Iniciar Nueva Radicación</span>
                </button>
            </div>

            {/* Información adicional */}
            <div className="bg-[#0a0a0f] border border-[#2a2a4e] rounded-xl p-4">
                <h4 className="text-sm font-semibold text-white mb-2">
                    Recomendaciones:
                </h4>
                <ul className="space-y-2 text-sm text-gray-400">
                    <li className="flex items-start gap-2">
                        <span className="text-sia-primary mt-0.5">•</span>
                        <span>Verifica que todos los archivos PDF estén correctamente clasificados antes de radicar</span>
                    </li>
                    <li className="flex items-start gap-2">
                        <span className="text-sia-primary mt-0.5">•</span>
                        <span>Conserva el reporte Excel como respaldo de la validación realizada</span>
                    </li>
                    <li className="flex items-start gap-2">
                        <span className="text-sia-primary mt-0.5">•</span>
                        <span>El ZIP debe ser radicado dentro de los 22 días hábiles siguientes a la validación DIAN</span>
                    </li>
                </ul>
            </div>
        </div>
    );
}