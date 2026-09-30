import React from 'react';

interface CodeViewerProps {
  content: string;
  language?: string;
}

const CodeViewer: React.FC<CodeViewerProps> = ({ content, language = 'text' }) => {
  const lines = content.split('\n');
  return (
    <div className="font-mono text-sm bg-gray-950 p-4 rounded-md overflow-auto h-full border border-gray-800">
      <div className="flex">
        <div className="flex-shrink-0 text-right pr-4 select-none text-gray-600 border-r border-gray-800 mr-4">
          {lines.map((_, i) => (
            <div key={i}>{i + 1}</div>
          ))}
        </div>
        <div className="flex-1 whitespace-pre text-gray-300">
          {lines.map((line, i) => (
            <div key={i}>{line || ' '}</div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default CodeViewer;
