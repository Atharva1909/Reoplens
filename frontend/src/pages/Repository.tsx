import React, { useState } from 'react';
import AnalysisProgress from '../components/AnalysisProgress';

const Repository: React.FC = () => {
  const [url, setUrl] = useState('');
  const [analyzing, setAnalyzing] = useState(false);

  return (
    <div className="p-8 max-w-4xl mx-auto space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-gray-100">Import Repository</h1>
        <p className="text-gray-400 mt-1">Connect a local or remote repository for analysis</p>
      </div>

      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1">Repository URL or Local Path</label>
            <input 
              type="text" 
              value={url}
              onChange={e => setUrl(e.target.value)}
              placeholder="https://github.com/user/repo or /path/to/local/repo"
              className="w-full bg-gray-950 border border-gray-700 rounded-md py-2 px-3 text-gray-200 focus:outline-none focus:border-indigo-500"
            />
          </div>
          <button 
            onClick={() => setAnalyzing(true)}
            disabled={!url || analyzing}
            className="bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white px-4 py-2 rounded-md font-medium"
          >
            Start Analysis
          </button>
        </div>
      </div>

      {analyzing && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <AnalysisProgress progress={{
            status: 'running',
            stages: [
              { name: 'Loading Repository', status: 'completed' },
              { name: 'Scanning Files', status: 'running' },
              { name: 'Parsing Source Code', status: 'pending' },
              { name: 'Extracting Entities', status: 'pending' }
            ]
          }} />
        </div>
      )}
    </div>
  );
};

export default Repository;