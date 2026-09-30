import React from 'react';
import { CodeEntity, EntityType } from '../types/entity';
import { Box, Play, Variable, Link } from 'lucide-react';

interface EntityListProps {
  entities: CodeEntity[];
  onSelect: (entity: CodeEntity) => void;
}

const getIcon = (type: EntityType) => {
  switch(type) {
    case EntityType.CLASS: return <Box size={14} className="text-purple-400" />;
    case EntityType.FUNCTION: return <Play size={14} className="text-green-400" />;
    case EntityType.METHOD: return <Play size={14} className="text-teal-400" />;
    case EntityType.VARIABLE: return <Variable size={14} className="text-orange-400" />;
    case EntityType.IMPORT: return <Link size={14} className="text-blue-400" />;
    default: return <Box size={14} className="text-gray-400" />;
  }
};

const EntityList: React.FC<EntityListProps> = ({ entities, onSelect }) => {
  return (
    <div className="space-y-1">
      {entities.map(e => (
        <div
          key={e.id}
          className="flex items-center gap-2 p-2 rounded hover:bg-gray-800 cursor-pointer text-sm border border-transparent hover:border-gray-700 transition-colors"
          onClick={() => onSelect(e)}
        >
          {getIcon(e.type)}
          <span className="font-medium text-gray-200">{e.name}</span>
          <span className="text-xs text-gray-500 ml-auto">L{e.startLine}</span>
        </div>
      ))}
    </div>
  );
};

export default EntityList;
