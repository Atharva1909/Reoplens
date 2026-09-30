import React from 'react';
import GraphControls from '../components/GraphControls';
import { GitBranch } from 'lucide-react';

const GraphView: React.FC = () => {
  return (
    <div className="h-full relative flex">
      <div className="flex-1 bg-gray-900 flex items-center justify-center">
        <div className="text-center space-y-4">
          <div className="w-16 h-16 bg-gray-800 rounded-full flex items-center justify-center mx-auto text-gray-500">
            <GitBranch size={32} />
          </div>
          <h2 className="text-xl font-semibold text-gray-300">No Graph Data</h2>
          <p className="text-gray-500">Import a repository to visualize its architecture.</p>
        </div>
      </div>
      <div className="absolute top-4 left-4">
        <GraphControls />
      </div>
    </div>
  );
};

export default GraphView;