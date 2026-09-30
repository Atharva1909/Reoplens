import React from 'react';
import { ShieldAlert } from 'lucide-react';

const Header: React.FC = () => {
  return (
    <header className="h-14 border-b border-gray-800 bg-gray-950/50 flex items-center justify-between px-4 sticky top-0 z-10 backdrop-blur">
      <div className="flex items-center gap-2">
        <span className="text-gray-400 text-sm">Current Repository:</span>
        <span className="font-medium text-gray-200 text-sm bg-gray-800 px-2 py-1 rounded">No repo selected</span>
      </div>
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-1.5 text-xs font-medium text-gray-400 bg-gray-800/50 px-2 py-1 rounded border border-gray-800">
          <div className="w-2 h-2 rounded-full bg-green-500"></div>
          Backend Connected
        </div>
      </div>
    </header>
  );
};

export default Header;
