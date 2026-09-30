import React from 'react';
import ReactFlow, { Background, Controls, MiniMap } from '@reactflow/core';
import '@reactflow/core/dist/style.css';

const GraphCanvas: React.FC = () => {
  return (
    <div className="w-full h-full">
      <ReactFlow nodes={[]} edges={[]} fitView>
        <Background color="#374151" gap={16} />
        <Controls className="bg-gray-900 border-gray-800 fill-gray-300" />
        <MiniMap className="bg-gray-900" maskColor="rgba(17, 24, 39, 0.8)" />
      </ReactFlow>
    </div>
  );
};

export default GraphCanvas;