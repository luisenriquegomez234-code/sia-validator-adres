import React, { useCallback } from 'react';
import { UploadCloud } from 'lucide-react';

const DropZone = ({ onFilesAdded }) => {
  const handleDrop = useCallback((e) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      onFilesAdded(e.dataTransfer.files);
      e.dataTransfer.clearData();
    }
  }, [onFilesAdded]);

  const handleDragOver = (e) => {
    e.preventDefault();
  };

  const handleFileInput = (e) => {
    if (e.target.files && e.target.files.length > 0) {
      onFilesAdded(e.target.files);
    }
  };

  return (
    <div
      onDrop={handleDrop}
      onDragOver={handleDragOver}
      className="border-2 border-dashed border-gray-300 rounded-lg p-8 flex flex-col items-center justify-center text-gray-500 hover:border-sia-primary hover:bg-blue-50 transition-colors bg-white cursor-pointer"
    >
      <UploadCloud className="w-12 h-12 mb-4 text-sia-primary" />
      <p className="text-lg font-medium text-gray-700">Arrastra y suelta tus archivos aquí</p>
      <p className="text-sm mt-2 text-gray-400">Archivos permitidos: .txt, .json, .xml, .pdf (Max 900MB total)</p>
      
      <label className="mt-6 px-4 py-2 bg-sia-primary text-white rounded hover:bg-blue-700 cursor-pointer">
        Explorar Archivos
        <input 
          type="file" 
          multiple 
          className="hidden" 
          onChange={handleFileInput}
          accept=".txt,.json,.xml,.pdf"
        />
      </label>
    </div>
  );
};

export default DropZone;
