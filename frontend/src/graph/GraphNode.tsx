import React from 'react';
import { Handle, Position } from '@reactflow/core';

const GraphNode: React.FC<{ data: any }> = ({ data }) => {
  return (
    <div className="px-4 py-2 shadow-md rounded-md bg-gray-900 border-2 border-indigo-500 min-w-[150px]">
      <Handle type="target" position={Position.Top} className="w-2 h-2 bg-indigo-500" />
      <div className="flex items-center">
        <div className="ml-2">
          <div className="text-sm font-bold text-gray-100">{data.label}</div>
          <div className="text-xs text-gray-400">{data.type}</div>
        </div>
      </div>
      <Handle type="source" position={Position.Bottom} className="w-2 h-2 bg-indigo-500" />
    </div>
  );
};

export default GraphNode;