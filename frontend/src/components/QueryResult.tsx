import React from 'react';
import { QueryResponse } from '../types/query';
import { File, Box } from 'lucide-react';

interface Props {
  result: QueryResponse;
}

const QueryResult: React.FC<Props> = ({ result }) => {
  return (
    <div className="space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 shadow-sm">
        <div className="prose prose-invert max-w-none">
          {result.answer.split('\n').map((line, i) => (
            <p key={i} className="text-gray-300 mb-2">{line}</p>
          ))}
        </div>
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {result.relevantFiles?.length > 0 && (
          <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
            <h3 className="text-gray-200 font-medium mb-3 flex items-center gap-2">
              <File size={16} className="text-blue-400" />
              Relevant Files
            </h3>
            <ul className="space-y-2">
              {result.relevantFiles.map((f, i) => (
                <li key={i} className="flex justify-between items-center text-sm p-2 hover:bg-gray-800 rounded">
                  <span className="text-gray-300 truncate font-mono">{f.path}</span>
                  <span className="text-gray-500 text-xs">{(f.score * 100).toFixed(0)}%</span>
                </li>
              ))}
            </ul>
          </div>
        )}
        
        {result.relevantEntities?.length > 0 && (
          <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
            <h3 className="text-gray-200 font-medium mb-3 flex items-center gap-2">
              <Box size={16} className="text-purple-400" />
              Relevant Entities
            </h3>
            <ul className="space-y-2">
              {result.relevantEntities.map((e, i) => (
                <li key={i} className="p-2 hover:bg-gray-800 rounded border border-transparent hover:border-gray-700">
                  <div className="flex justify-between items-center mb-1">
                    <span className="text-indigo-400 font-medium text-sm">{e.name}</span>
                    <span className="text-gray-500 text-xs px-1.5 py-0.5 rounded bg-gray-800">{e.type}</span>
                  </div>
                  <div className="text-xs text-gray-500 font-mono truncate">{e.filePath}:{e.startLine}</div>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
};

export default QueryResult;