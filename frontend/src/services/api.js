const API_BASE = ''; // Usa proxy de Vite

export const api = {
  // Paso 1: Upload
  step1Upload: async (files) => {
    const formData = new FormData();
    files.forEach(file => formData.append('files', file));
    
    const response = await fetch(`${API_BASE}/api/step1/upload`, {
      method: 'POST',
      body: formData
    });
    
    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.error || 'Error al subir archivos');
    }
    
    return response.json();
  },

  // Paso 2: Map
  step2Map: async (sessionId) => {
    const response = await fetch(`${API_BASE}/api/step2/map`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_id: sessionId })
    });
    
    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.error || 'Error en mapeo');
    }
    
    return response.json();
  },

  // Paso 3: Validate
  step3Validate: async (sessionId) => {
    const response = await fetch(`${API_BASE}/api/step3/validate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_id: sessionId })
    });
    
    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.error || 'Error en validación');
    }
    
    return response.json();
  },

  // Paso 4: Pack
  step4Pack: async (sessionId, filesToInclude = null) => {
    const response = await fetch(`${API_BASE}/api/step4/pack`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ 
        session_id: sessionId,
        files_to_include: filesToInclude 
      })
    });
    
    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.error || 'Error al empaquetar');
    }
    
    return response.json();
  },

  // Status polling
  getStatus: async (sessionId) => {
    const response = await fetch(`${API_BASE}/api/status/${sessionId}`);
    if (!response.ok) throw new Error('Error al obtener estado');
    return response.json();
  },

  // Downloads
  downloadZip: (sessionId) => {
    window.location.href = `${API_BASE}/api/download/zip/${sessionId}`;
  },
  
  downloadExcel: (sessionId) => {
    window.location.href = `${API_BASE}/api/download/excel/${sessionId}`;
  }
};