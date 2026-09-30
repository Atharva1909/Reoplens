import React from 'react';

const Settings: React.FC = () => {
  return (
    <div className="p-8 max-w-4xl mx-auto space-y-8">
      <div>
        <h1 className="text-3xl font-bold text-gray-100">Settings</h1>
        <p className="text-gray-400 mt-1">Configure RepoLens preferences and AI connections</p>
      </div>

      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 space-y-6">
        <h2 className="text-xl font-semibold text-gray-200">LLM Configuration</h2>
        <div className="space-y-4 max-w-md">
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1">Ollama URL</label>
            <input type="text" defaultValue="http://localhost:11434" className="w-full bg-gray-950 border border-gray-700 rounded py-2 px-3 text-gray-200 focus:border-indigo-500 outline-none" />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-1">Model Name</label>
            <input type="text" defaultValue="llama3" className="w-full bg-gray-950 border border-gray-700 rounded py-2 px-3 text-gray-200 focus:border-indigo-500 outline-none" />
          </div>
          <button className="bg-gray-800 hover:bg-gray-700 text-gray-200 px-4 py-2 rounded text-sm font-medium transition-colors border border-gray-700">
            Test Connection
          </button>
        </div>
      </div>
    </div>
  );
};

export default Settings;