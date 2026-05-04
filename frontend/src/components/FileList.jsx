import React from 'react';
import { FileText, X } from 'lucide-react';

const FileList = ({ files, onRemove }) => {
  if (!files || files.length === 0) return null;

  return (
    <div className="mt-6 bg-white p-4 rounded-lg shadow-sm border border-gray-200">
      <h3 className="text-lg font-medium text-gray-800 mb-3">Archivos Seleccionados ({files.length})</h3>
      <ul className="divide-y divide-gray-100 max-h-60 overflow-y-auto">
        {files.map((file, index) => (
          <li key={index} className="py-2 flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <FileText className="w-5 h-5 text-gray-400" />
              <div>
                <p className="text-sm font-medium text-gray-700 truncate w-64">{file.name}</p>
                <p className="text-xs text-gray-500">{(file.size / 1024 / 1024).toFixed(2)} MB</p>
              </div>
            </div>
            <button 
              onClick={() => onRemove(index)}
              className="p-1 text-gray-400 hover:text-red-500 hover:bg-red-50 rounded"
              title="Eliminar archivo"
            >
              <X className="w-4 h-4" />
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
};

export default FileList;
