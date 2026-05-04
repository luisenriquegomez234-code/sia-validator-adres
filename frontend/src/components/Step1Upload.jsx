import { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import {
  UploadCloud,
  FileText,
  FileJson,
  File,
  AlertCircle,
  X,
  Check,
  Loader2,
  FileCode,
  FileArchive,
  Database,
  Files,
  Trash2
} from 'lucide-react';

export default function Step1Upload({ onUpload, loading, error: propError }) {
  const [files, setFiles] = useState([]);
  const [localError, setLocalError] = useState('');

  const error = propError || localError;

  const handleFilesAdded = (acceptedFiles) => {
    setLocalError('');
    setFiles(prev => {
      const existingNames = new Set(prev.map(f => f.name));
      const newFiles = acceptedFiles.filter(f => !existingNames.has(f.name));
      return [...prev, ...newFiles];
    });
  };

  // Dropzone para FURIPS y Datos (TXT, JSON, XML)
  const { getRootProps: getFuripsProps, getInputProps: getFuripsInput, isDragActive: isFuripsActive } = useDropzone({
    onDrop: handleFilesAdded,
    accept: {
      'text/plain': ['.txt'],
      'application/json': ['.json'],
      'application/xml': ['.xml']
    },
    maxSize: 900 * 1024 * 1024,
    multiple: true
  });

  // Dropzone para Soportes (PDF)
  const { getRootProps: getSoportesProps, getInputProps: getSoportesInput, isDragActive: isSoportesActive } = useDropzone({
    onDrop: handleFilesAdded,
    accept: {
      'application/pdf': ['.pdf']
    },
    maxSize: 900 * 1024 * 1024,
    multiple: true
  });

  const removeFile = (name) => {
    setFiles(prev => prev.filter(f => f.name !== name));
  };

  const clearAll = () => {
    setFiles([]);
    setLocalError('');
  };

  const handleUpload = async () => {
    if (files.length === 0) {
      setLocalError('Debes cargar al menos un archivo para continuar');
      return;
    }
    await onUpload(files);
  };

  const getFileIcon = (filename) => {
    const ext = filename.split('.').pop().toLowerCase();
    const baseClass = "w-5 h-5 flex-shrink-0";
    switch (ext) {
      case 'txt': return <FileText className={`${baseClass} text-blue-400`} />;
      case 'json': return <FileJson className={`${baseClass} text-green-400`} />;
      case 'xml': return <FileCode className={`${baseClass} text-orange-400`} />;
      case 'pdf': return <FileArchive className={`${baseClass} text-red-400`} />;
      default: return <File className={`${baseClass} text-gray-400`} />;
    }
  };

  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const totalSize = files.reduce((acc, file) => acc + file.size, 0);
  const isOverLimit = totalSize > 900 * 1024 * 1024;

  const furipsFiles = files.filter(f => !f.name.toLowerCase().endsWith('.pdf'));
  const soporteFiles = files.filter(f => f.name.toLowerCase().endsWith('.pdf'));

  return (
    <div className="space-y-8 max-w-5xl mx-auto">
      {/* Título y Descripción */}
      <div className="text-center space-y-2">
        <h2 className="text-3xl font-bold text-white tracking-tight">
          Carga de Documentación
        </h2>
        <p className="text-gray-400 max-w-lg mx-auto text-sm">
          Sube los archivos de datos (FURIPS/RIPS) y los soportes documentales para iniciar la validación técnica.
        </p>
      </div>

      {/* Error Alert */}
      {error && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-2xl p-4 flex items-center gap-4 animate-in fade-in slide-in-from-top-2">
          <AlertCircle className="w-6 h-6 text-red-500 flex-shrink-0" />
          <p className="text-red-200 text-sm flex-1">{error}</p>
          <button onClick={() => setLocalError('')} className="text-red-500 hover:text-red-400">
            <X className="w-5 h-5" />
          </button>
        </div>
      )}

      {/* Upload Zones - Horizontal Compact Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Zona FURIPS */}
        <div
          {...getFuripsProps()}
          className={`
            relative overflow-hidden cursor-pointer
            border-2 border-dashed rounded-xl p-5 transition-all duration-300
            flex items-center gap-4
            ${isFuripsActive 
              ? 'border-sia-primary bg-sia-primary/10 shadow-[0_0_30px_rgba(107,45,123,0.2)]' 
              : 'border-sia-border bg-sia-card/30 hover:border-sia-primary/40 hover:bg-sia-card/50'
            }
          `}
        >
          <input {...getFuripsInput()} />
          <div className={`
            w-12 h-12 rounded-lg flex items-center justify-center flex-shrink-0 transition-all
            ${isFuripsActive ? 'bg-sia-primary text-white' : 'bg-sia-primary/20 text-sia-primary'}
          `}>
            <Database className="w-6 h-6" />
          </div>
          <div className="text-left">
            <h3 className="text-lg font-bold text-white leading-tight">FURIPS y Datos</h3>
            <p className="text-[10px] text-gray-500 font-medium uppercase tracking-wider">TXT, JSON, XML</p>
          </div>
        </div>

        {/* Zona Soportes */}
        <div
          {...getSoportesProps()}
          className={`
            relative overflow-hidden cursor-pointer
            border-2 border-dashed rounded-xl p-5 transition-all duration-300
            flex items-center gap-4
            ${isSoportesActive 
              ? 'border-sia-secondary bg-sia-secondary/10 shadow-[0_0_30px_rgba(157,78,173,0.2)]' 
              : 'border-sia-secondary/20 border-sia-border bg-sia-card/30 hover:border-sia-secondary/40 hover:bg-sia-card/50'
            }
          `}
        >
          <input {...getSoportesInput()} />
          <div className={`
            w-12 h-12 rounded-lg flex items-center justify-center flex-shrink-0 transition-all
            ${isSoportesActive ? 'bg-sia-secondary text-white' : 'bg-sia-secondary/20 text-sia-secondary'}
          `}>
            <Files className="w-6 h-6" />
          </div>
          <div className="text-left">
            <h3 className="text-lg font-bold text-white leading-tight">Soportes PDF</h3>
            <p className="text-[10px] text-gray-500 font-medium uppercase tracking-wider">Historias, Epicrisis, FEV</p>
          </div>
        </div>
      </div>

      {/* Files Panel - Better Organized */}
      {files.length > 0 && (
        <div className="card !p-0 overflow-hidden border-sia-border/60">
          <div className="bg-sia-dark/60 px-6 py-4 border-b border-sia-border flex justify-between items-center">
            <div className="flex items-center gap-3">
              <div className="w-2 h-2 rounded-full bg-sia-primary animate-pulse" />
              <span className="font-bold text-sm tracking-wide uppercase text-gray-300">Archivos cargados ({files.length})</span>
            </div>
            <button
              onClick={clearAll}
              className="text-xs font-bold text-red-400 hover:text-red-300 transition-colors flex items-center gap-2"
            >
              <Trash2 className="w-4 h-4" />
              ELIMINAR TODO
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 divide-x divide-sia-border">
            {/* Columna FURIPS/Datos */}
            <div className="p-4 space-y-3">
              <h4 className="text-[10px] font-bold text-gray-500 uppercase tracking-widest px-2">Datos y Estructuras</h4>
              <div className="space-y-1 max-h-[300px] overflow-y-auto px-1">
                {furipsFiles.length > 0 ? furipsFiles.map((file) => (
                  <FileItem key={file.name} file={file} onRemove={removeFile} getIcon={getFileIcon} formatSize={formatFileSize} />
                )) : <p className="text-xs text-gray-600 italic px-2 py-4">No hay archivos de datos cargados</p>}
              </div>
            </div>

            {/* Columna Soportes */}
            <div className="p-4 space-y-3">
              <h4 className="text-[10px] font-bold text-gray-500 uppercase tracking-widest px-2">Documentos PDF</h4>
              <div className="space-y-1 max-h-[300px] overflow-y-auto px-1">
                {soporteFiles.length > 0 ? soporteFiles.map((file) => (
                  <FileItem key={file.name} file={file} onRemove={removeFile} getIcon={getFileIcon} formatSize={formatFileSize} />
                )) : <p className="text-xs text-gray-600 italic px-2 py-4">No hay soportes PDF cargados</p>}
              </div>
            </div>
          </div>

          {/* Footer del Panel */}
          <div className="bg-sia-dark/40 px-6 py-3 border-t border-sia-border flex justify-between items-center">
            <div className="flex items-center gap-4 text-xs">
              <span className="text-gray-500">Tamaño Total:</span>
              <span className={`font-mono font-bold ${isOverLimit ? 'text-red-500' : 'text-sia-primary'}`}>
                {formatFileSize(totalSize)}
              </span>
            </div>
            {isOverLimit && (
              <span className="text-red-500 text-[10px] font-bold flex items-center gap-1">
                <AlertCircle className="w-3 h-3" /> EXCEDIDO (MÁX 900MB)
              </span>
            )}
          </div>
        </div>
      )}

      {/* Main Action Button */}
      <div className="pt-8 flex justify-end">
        <button
          onClick={handleUpload}
          disabled={files.length === 0 || loading || isOverLimit}
          className={`inline-flex items-center gap-2 px-6 py-3 rounded-lg font-medium transition-all ${
            files.length === 0 || loading || isOverLimit
              ? 'bg-[#2a2a4e] text-gray-500 cursor-not-allowed'
              : 'bg-gradient-to-r from-sia-primary to-sia-secondary hover:from-sia-secondary hover:to-sia-primary text-white shadow-lg shadow-purple-900/30'
          }`}
        >
          {loading ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              <span>Procesando...</span>
            </>
          ) : (
            <>
              <span>Iniciar Procesamiento</span>
              <UploadCloud className="w-4 h-4" />
            </>
          )}
        </button>
      </div>
    </div>
  );
}

// Sub-componente para cada item de archivo
function FileItem({ file, onRemove, getIcon, formatSize }) {
  return (
    <div className="flex items-center gap-3 p-3 rounded-xl hover:bg-sia-card/60 transition-all border border-transparent hover:border-sia-border group">
      <div className="bg-sia-dark/80 p-2 rounded-lg border border-sia-border">
        {getIcon(file.name)}
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-sm font-bold text-white truncate">{file.name}</p>
        <p className="text-[10px] text-gray-500 font-mono tracking-tighter uppercase">{formatSize(file.size)} • LISTO</p>
      </div>
      <button
        onClick={() => onRemove(file.name)}
        className="opacity-0 group-hover:opacity-100 p-2 text-gray-500 hover:text-red-400 transition-all"
      >
        <X className="w-4 h-4" />
      </button>
    </div>
  );
}