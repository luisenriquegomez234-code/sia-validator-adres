import React, { useState } from 'react';
import { Package, FileCheck, ArrowRight, Loader2 } from 'lucide-react';

const Step4Pack = ({ sessionData, onGenerate, onBack, loading }) => {
  const handlePack = () => {
    onGenerate(null); // Por defecto incluye todo
  };

  const renamedFiles = sessionData?.renamed_files || [];
  const zipReady = sessionData?.zip_ready || false;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-white mb-2">Empaquetado y Renombrado</h2>
        <p className="text-gray-400">Paso 4 de 5 • Clasificación de soportes y generación del ZIP plano</p>
      </div>

      <div className="card space-y-6">
        <div className="flex items-start gap-4">
          <div className="w-12 h-12 rounded-xl bg-sia-primary/20 flex items-center justify-center flex-shrink-0">
            <Package className="w-6 h-6 text-sia-primary" />
          </div>
          <div>
            <h3 className="text-lg font-semibold text-white mb-1">Guía de Radicación ADRES</h3>
            <p className="text-sm text-gray-400">
              El sistema clasificará automáticamente los PDFs detectados, les asignará la nomenclatura oficial 
              (FMO, EPICRISIS, IPO, etc.) y generará un paquete ZIP comprimido listo para su descarga.
            </p>
          </div>
        </div>

        {renamedFiles.length > 0 && (
          <div className="space-y-3">
            <p className="text-xs font-bold text-gray-500 uppercase tracking-widest">Archivos a incluir:</p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2 max-h-48 overflow-y-auto pr-2">
              {renamedFiles.map((f, i) => (
                <div key={i} className="flex items-center gap-3 px-4 py-2 bg-[#0a0a0f]/50 border border-[#2a2a4e] rounded-lg">
                  <FileCheck className="w-4 h-4 text-green-400" />
                  <span className="text-xs text-gray-300 font-mono truncate">{f}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {zipReady && (
          <div className="bg-green-900/30 border border-green-700/50 rounded-xl p-4 flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-green-500/20 flex items-center justify-center">
              <CheckCircle className="w-5 h-5 text-green-400" />
            </div>
            <p className="text-green-200 font-medium">¡ZIP generado correctamente!</p>
          </div>
        )}
      </div>

      {/* Action Buttons */}
      <div className="flex justify-between pt-4">
        <button
          onClick={onBack}
          className="inline-flex items-center gap-2 px-6 py-3 border border-[#2a2a4e] rounded-lg text-gray-300 font-medium hover:bg-[#2a2a4e] transition-colors"
        >
          ← Volver
        </button>
        {!zipReady && (
          <button
            onClick={handlePack}
            disabled={loading}
            className={`inline-flex items-center gap-2 px-8 py-3 rounded-lg font-medium transition-all ${loading
                ? 'bg-[#2a2a4e] text-gray-500 cursor-not-allowed'
                : 'bg-gradient-to-r from-sia-primary to-sia-secondary hover:from-sia-secondary hover:to-sia-primary text-white shadow-lg shadow-purple-900/30'
              }`}
          >
            {loading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>Generando Paquete...</span>
              </>
            ) : (
              <>
                <span>Generar ZIP Radicación</span>
                <ArrowRight className="w-4 h-4" />
              </>
            )}
          </button>
        )}
        {zipReady && (
          <button
            onClick={() => onGenerate(null)} // Esto dispara el avance al paso 5 en App.jsx
            className="inline-flex items-center gap-2 px-8 py-3 rounded-lg font-medium bg-gradient-to-r from-green-600 to-emerald-600 hover:from-emerald-600 hover:to-green-600 text-white shadow-lg shadow-green-900/30 transition-all"
          >
            <span>Ver Resultado Final</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        )}
      </div>
    </div>
  );
};

export default Step4Pack;
