import React from 'react';
import FileTree from '../components/FileTree';
import CodeViewer from '../components/CodeViewer';

const Explorer: React.FC = () => {
  return (
    <div className="flex h-full">
      <div className="w-64 border-r border-gray-800 bg-gray-950/50 flex flex-col">
        <div className="p-3 border-b border-gray-800 text-sm font-semibold text-gray-300 uppercase">Files</div>
        <div className="flex-1 overflow-auto p-2">
          <FileTree files={[]} onSelect={() => {}} />
        </div>
      </div>
      <div className="flex-1 flex flex-col bg-gray-900">
        <div className="p-3 border-b border-gray-800 text-sm font-medium text-gray-300 bg-gray-950">Select a file to view</div>
        <div className="flex-1 p-4 overflow-hidden">
          <CodeViewer content="// Select a file from the explorer to view its contents" />
        </div>
      </div>
    </div>
  );
};

export default Explorer;