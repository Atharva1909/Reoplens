import React, { useState } from 'react';
import QueryInput from '../components/QueryInput';
import QueryResult from '../components/QueryResult';

const QueryPage: React.FC = () => {
  const [querying, setQuerying] = useState(false);
  const [result, setResult] = useState<any>(null);

  const handleQuery = (q: string) => {
    setQuerying(true);
    setTimeout(() => {
      setResult({
        answer: "This is a simulated AI response based on the codebase.\n\nThe authentication is handled in `src/auth/service.ts` using JWT tokens.",
        relevantFiles: [{ path: 'src/auth/service.ts', score: 0.95 }],
        relevantEntities: [{ id: '1', name: 'AuthService', type: 'class', score: 0.9, filePath: 'src/auth/service.ts', startLine: 10, endLine: 50 }],
        relationshipPaths: []
      });
      setQuerying(false);
    }, 1500);
  };

  return (
    <div className="p-8 max-w-5xl mx-auto h-full flex flex-col">
      <div className="mb-12 text-center mt-10">
        <h1 className="text-4xl font-bold text-gray-100 mb-4">Ask about your code</h1>
        <p className="text-gray-400">Use natural language to search, understand, and navigate your codebase.</p>
      </div>
      
      <div className="mb-8">
        <QueryInput onSubmit={handleQuery} loading={querying} />
        <div className="flex flex-wrap gap-2 justify-center mt-6">
          {['Where is authentication implemented?', 'How does the database connection work?', 'Find all API endpoints'].map((q, i) => (
            <button key={i} onClick={() => handleQuery(q)} className="text-xs bg-gray-800 hover:bg-gray-700 text-gray-300 px-3 py-1.5 rounded-full transition-colors border border-gray-700">
              {q}
            </button>
          ))}
        </div>
      </div>

      <div className="flex-1 overflow-auto">
        {querying && (
          <div className="flex justify-center py-12">
            <div className="animate-pulse flex flex-col items-center gap-4 text-indigo-400">
              <div className="w-8 h-8 border-4 border-indigo-500 border-t-transparent rounded-full animate-spin"></div>
              <p>Analyzing repository context...</p>
            </div>
          </div>
        )}
        {result && !querying && <QueryResult result={result} />}
      </div>
    </div>
  );
};

export default QueryPage;