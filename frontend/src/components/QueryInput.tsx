import React, { useState } from 'react';
import { Send, Sparkles } from 'lucide-react';

interface Props {
  onSubmit: (q: string) => void;
  loading?: boolean;
}

const QueryInput: React.FC<Props> = ({ onSubmit, loading }) => {
  const [query, setQuery] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim() && !loading) {
      onSubmit(query.trim());
    }
  };

  return (
    <form onSubmit={handleSubmit} className="relative w-full max-w-3xl mx-auto">
      <div className="absolute left-4 top-1/2 -translate-y-1/2 text-indigo-400">
        <Sparkles size={20} />
      </div>
      <input
        type="text"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        placeholder="Ask anything about the codebase..."
        className="w-full bg-gray-900 border border-gray-700 text-gray-100 rounded-full py-4 pl-12 pr-16 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 transition-all shadow-lg"
        disabled={loading}
      />
      <button
        type="submit"
        disabled={!query.trim() || loading}
        className="absolute right-2 top-1/2 -translate-y-1/2 bg-indigo-600 text-white p-2.5 rounded-full hover:bg-indigo-500 disabled:opacity-50 disabled:hover:bg-indigo-600 transition-colors"
      >
        <Send size={18} />
      </button>
    </form>
  );
};

export default QueryInput;