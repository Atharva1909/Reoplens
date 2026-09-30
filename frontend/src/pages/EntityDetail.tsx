import React from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Box } from 'lucide-react';
import CodeViewer from '../components/CodeViewer';

const EntityDetail: React.FC = () => {
  const { entityId } = useParams();
  const navigate = useNavigate();

  return (
    <div className="p-8 max-w-6xl mx-auto space-y-6">
      <button onClick={() => navigate(-1)} className="flex items-center gap-2 text-sm text-gray-400 hover:text-gray-200 transition-colors">
        <ArrowLeft size={16} /> Back
      </button>
      
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <div className="flex items-center gap-3 mb-2">
          <Box size={24} className="text-purple-400" />
          <h1 className="text-2xl font-bold text-gray-100">AuthService</h1>
          <span className="bg-gray-800 text-gray-300 px-2 py-0.5 rounded text-xs border border-gray-700">Class</span>
        </div>
        <p className="text-gray-400 font-mono text-sm">src/services/auth.ts • Lines 12-85</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 h-[500px]">
          <CodeViewer content="class AuthService {\n  constructor() {}\n  login() {}\n}" language="typescript" />
        </div>
        <div className="space-y-6">
          <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
            <h3 className="font-medium text-gray-200 mb-3">Called By</h3>
            <div className="text-sm text-gray-500">No callers found.</div>
          </div>
          <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
            <h3 className="font-medium text-gray-200 mb-3">Calls</h3>
            <div className="text-sm text-gray-500">No calls found.</div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default EntityDetail;