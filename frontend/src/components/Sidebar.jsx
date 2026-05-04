import {
  Upload,
  FileSpreadsheet,
  ShieldCheck,
  Package,
  Download,
  FileText,
  ChevronRight
} from 'lucide-react';

const STEPS = [
  { id: 1, label: 'Carga de Archivos', icon: Upload },
  { id: 2, label: 'Mapeo FURIPS', icon: FileSpreadsheet },
  { id: 3, label: 'Validación', icon: ShieldCheck },
  { id: 4, label: 'Renombrado', icon: Package },
  { id: 5, label: 'Descarga', icon: Download },
];

export default function Sidebar({ currentStep, completedSteps, onStepClick }) {
  return (
    <aside className="w-64 bg-[#1a1a2e] border-r border-[#2a2a4e] flex flex-col">
      <div className="p-6 border-b border-[#2a2a4e]">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-sia-primary to-sia-secondary flex items-center justify-center">
            <FileText className="w-6 h-6 text-white" />
          </div>
          <div>
            <h2 className="font-bold text-white">SIA Validator</h2>
            <p className="text-xs text-gray-400">Validador ADRES</p>
          </div>
        </div>
      </div>

      <nav className="flex-1 p-4 space-y-2">
        {STEPS.map((step) => {
          const Icon = step.icon;
          const isActive = step.id === currentStep;
          const isCompleted = completedSteps.includes(step.id) || step.id < currentStep;
          const isLocked = step.id > currentStep && !isCompleted;

          return (
            <button
              key={step.id}
              onClick={() => !isLocked && onStepClick(step.id)}
              disabled={isLocked}
              className={`
                w-full flex items-center gap-3 px-4 py-3 rounded-lg text-left
                transition-all duration-200 group
                ${isActive
                  ? 'bg-gradient-to-r from-sia-primary/20 to-sia-secondary/20 border border-sia-primary/30 text-white'
                  : isCompleted
                    ? 'text-gray-300 hover:bg-[#2a2a4e] hover:text-white'
                    : 'text-gray-600 cursor-not-allowed'
                }
              `}
            >
              <div className={`
                w-8 h-8 rounded-lg flex items-center justify-center
                transition-colors duration-200
                ${isActive
                  ? 'bg-sia-primary text-white'
                  : isCompleted
                    ? 'bg-green-600/20 text-green-400'
                    : 'bg-[#2a2a4e] text-gray-600'
                }
              `}>
                {isCompleted && !isActive ? (
                  <ShieldCheck className="w-4 h-4" />
                ) : (
                  <Icon className="w-4 h-4" />
                )}
              </div>

              <span className="flex-1 text-sm font-medium">{step.label}</span>

              {isActive && (
                <ChevronRight className="w-4 h-4 text-sia-primary animate-pulse" />
              )}
            </button>
          );
        })}
      </nav>

      <div className="p-4 border-t border-[#2a2a4e]">
        <div className="bg-[#0a0a0f] rounded-lg p-3">
          <p className="text-xs text-gray-400 mb-2">Estado del sistema</p>
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />
            <span className="text-xs text-green-400">Backend conectado</span>
          </div>
        </div>
      </div>
    </aside>
  );
}