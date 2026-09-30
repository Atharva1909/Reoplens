import React from 'react';
import { LucideIcon } from 'lucide-react';

interface StatsCardProps {
  label: string;
  value: string | number;
  icon: LucideIcon;
  trend?: string;
}

const StatsCard: React.FC<StatsCardProps> = ({ label, value, icon: Icon, trend }) => {
  return (
    <div className="bg-gray-900 border border-gray-800 rounded-lg p-5 flex items-center gap-4">
      <div className="w-12 h-12 bg-gray-800 rounded-lg flex items-center justify-center text-indigo-400">
        <Icon size={24} />
      </div>
      <div>
        <p className="text-gray-400 text-sm font-medium">{label}</p>
        <p className="text-2xl font-bold text-gray-100">{value}</p>
        {trend && <p className="text-xs text-green-400 mt-1">{trend}</p>}
      </div>
    </div>
  );
};

export default StatsCard;