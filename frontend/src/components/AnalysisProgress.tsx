import React from 'react';
import { AnalysisProgress as IAnalysisProgress } from '../types/repository';
import { CheckCircle2, Circle, Loader2, XCircle } from 'lucide-react';

interface Props {
  progress: IAnalysisProgress;
}

const AnalysisProgress: React.FC<Props> = ({ progress }) => {
  return (
    <div className="space-y-4">
      <h3 className="font-medium text-gray-200">Analysis Progress</h3>
      <div className="space-y-3">
        {progress.stages.map((stage, i) => (
          <div key={i} className="flex items-center gap-3">
            {stage.status === 'completed' && <CheckCircle2 size={18} className="text-green-500" />}
            {stage.status === 'running' && <Loader2 size={18} className="text-indigo-400 animate-spin" />}
            {stage.status === 'pending' && <Circle size={18} className="text-gray-600" />}
            {stage.status === 'error' && <XCircle size={18} className="text-red-500" />}
            <span className={`text-sm ${stage.status === 'running' ? 'text-gray-200 font-medium' : 'text-gray-400'}`}>
              {stage.name}
            </span>
            {stage.error && <span className="text-xs text-red-400 ml-auto">{stage.error}</span>}
          </div>
        ))}
      </div>
    </div>
  );
};

export default AnalysisProgress;