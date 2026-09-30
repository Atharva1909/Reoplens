import React from 'react';
import { Filter, Search } from 'lucide-react';

const GraphControls: React.FC = () => {
  return (
    <div className="bg-gray-950/80 backdrop-blur border border-gray-800 rounded-lg p-4 w-64 space-y-4">
      <div className="flex items-center gap-2 text-gray-200 font-medium pb-2 border-b border-gray-800">
        <Filter size={16} /> Filters
      </div>
      <div className="space-y-2">
        <label className="text-xs text-gray-400 uppercase font-semibold">Search Nodes</label>
        <div className="relative">
          <Search size={14} className="absolute left-2.5 top-1/2 -translate-y-1/2 text-gray-500" />
          <input type="text" placeholder="e.g. AuthController" className="w-full bg-gray-900 border border-gray-700 rounded text-sm py-1.5 pl-8 pr-3 text-gray-200 focus:outline-none focus:border-indigo-500" />
        </div>
      </div>
      <div className="space-y-2">
        <label className="text-xs text-gray-400 uppercase font-semibold">Node Types</label>
        <div className="space-y-1.5">
          {['Files', 'Classes', 'Functions'].map(t => (
            <label key={t} className="flex items-center gap-2 text-sm text-gray-300">
              <input type="checkbox" defaultChecked className="rounded border-gray-700 bg-gray-900 text-indigo-500 focus:ring-indigo-500 focus:ring-offset-gray-950" />
              {t}
            </label>
          ))}
        </div>
      </div>
      <div className="pt-2">
        <button className="w-full bg-gray-800 hover:bg-gray-700 text-gray-200 text-sm py-1.5 rounded transition-colors">
          Reset Filters
        </button>
      </div>
    </div>
  );
};

export default GraphControls;