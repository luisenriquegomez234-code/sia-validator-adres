import { useState, useEffect } from 'react';
import Sidebar from './components/Sidebar';
import Step1Upload from './components/Step1Upload';
import Step2Map from './components/Step2Map';
import Step3Validate from './components/Step3Validate';
import Step4Pack from './components/Step4Pack';
import Step5Complete from './components/Step5Complete';
import { api } from './services/api';

export default function App() {
  const [currentStep, setCurrentStep] = useState(1);
  const [sessionId, setSessionId] = useState(null);
  const [sessionData, setSessionData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!sessionId) return;

    const interval = setInterval(async () => {
      try {
        const status = await api.getStatus(sessionId);
        setSessionData(status);

        if (status.current_step > currentStep) {
          setCurrentStep(status.current_step);
        }
      } catch (err) {
        console.error('Error polling status:', err);
      }
    }, 2000);

    return () => clearInterval(interval);
  }, [sessionId, currentStep]);

  const handleUpload = async (files) => {
    setLoading(true);
    setError(null);
    try {
      const response = await api.step1Upload(files);
      setSessionId(response.session_id);
      setSessionData(response);
      setCurrentStep(2);
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  };

  const handleRunMap = async () => {
    if (!sessionId) return;
    setLoading(true);
    try {
      const response = await api.step2Map(sessionId);
      setSessionData(prev => ({ ...prev, ...response }));
      return response; // ← retornar para que Step2Map lo capture localmente
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  };

  const handleConfirmMap = () => {
    setCurrentStep(3);
  };

  const handleRunValidation = async () => {
    if (!sessionId) return;
    setLoading(true);
    try {
      const response = await api.step3Validate(sessionId);
      setSessionData(prev => ({ ...prev, ...response }));
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  };

  const handleConfirmValidation = () => {
    setCurrentStep(4);
  };

  const handlePack = async (filesToInclude = null) => {
    if (!sessionId) return;
    setLoading(true);
    try {
      const response = await api.step4Pack(sessionId, filesToInclude);
      setSessionData(prev => ({ ...prev, ...response }));
      setCurrentStep(5);
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  };

  const handleNewProcess = () => {
    setSessionId(null);
    setSessionData(null);
    setCurrentStep(1);
    setError(null);
  };

  const renderStep = () => {
    switch (currentStep) {
      case 1:
        return <Step1Upload onUpload={handleUpload} loading={loading} error={error} />;
      case 2:
        return (
          <Step2Map
            sessionData={sessionData}
            onConfirm={handleConfirmMap}
            onRunMap={handleRunMap}
            onBack={() => setCurrentStep(1)}
            loading={loading}
          />
        );
      case 3:
        return (
          <Step3Validate
            sessionData={sessionData}
            onContinue={handleRunValidation}
            onAdvance={handleConfirmValidation}
            onBack={() => setCurrentStep(2)}
            loading={loading}
          />
        );
      case 4:
        return (
          <Step4Pack
            sessionData={sessionData}
            onGenerate={handlePack}
            onBack={() => setCurrentStep(3)}
            loading={loading}
          />
        );
      case 5:
        return (
          <Step5Complete
            sessionData={sessionData}
            onNewProcess={handleNewProcess}
            sessionId={sessionId}
          />
        );
      default:
        return <Step1Upload onUpload={handleUpload} loading={loading} error={error} />;
    }
  };

  return (
    <div className="min-h-screen bg-sia-dark text-white flex font-sans">
      <Sidebar
        currentStep={currentStep}
        completedSteps={sessionData?.completed_steps || []}
        onStepClick={setCurrentStep}
      />

      <main className="flex-1 p-6 lg:p-10 overflow-y-auto bg-gradient-to-br from-sia-dark to-[#0f0f1f]">
        <header className="mb-10">
          <div className="flex items-center justify-between mb-8">
            <div>
              <h1 className="text-3xl font-bold tracking-tight text-white mb-1">
                SIA Validator <span className="text-sia-primary">/</span> ADRES
              </h1>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {[1, 2, 3, 4, 5].map((step) => (
              <div key={step} className="flex items-center flex-1 last:flex-none">
                <div className={`
                  w-10 h-10 rounded-xl flex items-center justify-center text-sm font-bold
                  transition-all duration-500
                  ${step === currentStep
                    ? 'bg-sia-primary text-white shadow-[0_0_20px_rgba(107,45,123,0.4)] scale-110'
                    : (sessionData?.completed_steps?.includes(step) || step < currentStep)
                      ? 'bg-green-500/20 text-green-400 border border-green-500/30'
                      : 'bg-sia-card text-gray-600 border border-sia-border'
                  }
                `}>
                  {sessionData?.completed_steps?.includes(step) || step < currentStep ? '✓' : step}
                </div>
                {step < 5 && (
                  <div className={`
                    flex-1 h-[2px] mx-2 rounded-full
                    ${step < currentStep ? 'bg-green-500/30' : 'bg-sia-border'}
                  `} />
                )}
              </div>
            ))}
          </div>
        </header>

        <div className="animate-in fade-in slide-in-from-bottom-4 duration-700">
          {renderStep()}
        </div>
      </main>
    </div>
  );
}