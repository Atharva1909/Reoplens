import React from 'react';

const LanguageChart: React.FC = () => {
  return (
    <div className="space-y-2">
      <div className="flex justify-between text-sm">
        <span className="text-gray-300">TypeScript</span>
        <span className="text-gray-400">65%</span>
      </div>
      <div className="w-full bg-gray-800 rounded-full h-2">
        <div className="bg-blue-500 h-2 rounded-full" style={{ width: '65%' }}></div>
      </div>
      <div className="flex justify-between text-sm pt-2">
        <span className="text-gray-300">Python</span>
        <span className="text-gray-400">25%</span>
      </div>
      <div className="w-full bg-gray-800 rounded-full h-2">
        <div className="bg-yellow-500 h-2 rounded-full" style={{ width: '25%' }}></div>
      </div>
      <div className="flex justify-between text-sm pt-2">
        <span className="text-gray-300">CSS</span>
        <span className="text-gray-400">10%</span>
      </div>
      <div className="w-full bg-gray-800 rounded-full h-2">
        <div className="bg-purple-500 h-2 rounded-full" style={{ width: '10%' }}></div>
      </div>
    </div>
  );
};

export default LanguageChart;