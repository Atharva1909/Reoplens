import React from 'react';
import StatsCard from '../components/StatsCard';
import LanguageChart from '../components/LanguageChart';
import { Files, Box, Play, Link as LinkIcon, GitBranch, Plus, GitPullRequest } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

const Dashboard: React.FC = () => {
  const navigate = useNavigate();
  return (
    <div className="p-8 max-w-7xl mx-auto space-y-8">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-gray-100">Dashboard</h1>
          <p className="text-gray-400 mt-1">Overview of your repository intelligence</p>
        </div>
        <button onClick={() => navigate('/repository')} className="bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 rounded-md font-medium flex items-center gap-2 transition-colors">
          <Plus size={18} /> Import Repository
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
        <StatsCard label="Total Files" value={1432} icon={Files} />
        <StatsCard label="Supported Files" value={890} icon={GitPullRequest} />
        <StatsCard label="Classes" value={245} icon={Box} />
        <StatsCard label="Functions" value={1890} icon={Play} />
        <StatsCard label="Imports" value={3400} icon={LinkIcon} />
        <StatsCard label="Relationships" value={5600} icon={GitBranch} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <div className="lg:col-span-2 bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h2 className="text-xl font-semibold text-gray-200 mb-4">Recent Queries</h2>
          <div className="space-y-3">
            {[1,2,3].map(i => (
              <div key={i} className="p-4 bg-gray-950 rounded-lg border border-gray-800 hover:border-gray-700 cursor-pointer transition-colors">
                <p className="text-gray-200 font-medium">"Where is the user authentication logic implemented?"</p>
                <p className="text-sm text-gray-500 mt-1">Found in src/auth/service.ts • 2 hours ago</p>
              </div>
            ))}
          </div>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h2 className="text-xl font-semibold text-gray-200 mb-4">Language Distribution</h2>
          <LanguageChart />
        </div>
      </div>
    </div>
  );
};

export default Dashboard;