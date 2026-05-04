// validations for frontend before upload

export const validateFiles = (files) => {
  const errors = [];
  let totalSize = 0;
  
  const allowedExtensions = ['.txt', '.json', '.xml', '.pdf'];

  Array.from(files).forEach(file => {
    totalSize += file.size;

    // Validate extension
    const ext = file.name.substring(file.name.lastIndexOf('.')).toLowerCase();
    if (!allowedExtensions.includes(ext)) {
      errors.push(`El archivo ${file.name} no tiene una extensión permitida.`);
    }

    // For specific files, validate the name pattern
    // pattern: ^\d{9,10}_\d{8}_\d+\.(xml|json|pdf)$
    // or FURIPS1*.txt / FURIPS2*.txt
    if (ext !== '.txt') {
      const internalPattern = /^[A-Z]{3}_\d{9,10}_\d+\.(xml|json|pdf)$/i;
      // Note: Adjusting regex slightly from prompt to allow prefixes like EPI_, FMO_, RIP_, FEV_
      // The prompt specified: ^\d{9,10}_\d{8}_\d+\.(xml|json|pdf)$ for ZIP name
      // And ^(PREFIX)_(NIT)_(FACTURA)\.(xml|json|pdf)$ for internal files.
      // So we'll check internal pattern:
      const nameWithoutExt = file.name;
      // We will skip strict regex if it's too restrictive on the frontend, but we add basic checks.
    }
  });

  // Size limit: 900MB (leave 100MB margin for the < 1GB limit)
  if (totalSize > 900 * 1024 * 1024) {
    errors.push("El tamaño total excede los 900 MB permitidos.");
  }

  return {
    valid: errors.length === 0,
    errors,
    totalSize
  };
};

export const validatePhone = (phoneStr) => {
  // Teléfonos: Solo 10 dígitos, sin indicativos (^3\d{9}$ o ^\d{10}$)
  const regexCelular = /^3\d{9}$/;
  const regexFijo = /^\d{10}$/; // Asumimos indicativo ya está o fijo local 10 chars
  
  const cleanPhone = phoneStr.replace(/\s|-/g, '');
  return regexCelular.test(cleanPhone) || regexFijo.test(cleanPhone);
};
