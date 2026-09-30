import React, { useState } from 'react';
import { FileInfo } from '../types/repository';
import { ChevronRight, ChevronDown, File, Folder } from 'lucide-react';

interface FileTreeProps {
  files: FileInfo[];
  onSelect: (file: FileInfo) => void;
  selectedId?: string;
}

const FileTreeNode: React.FC<{
  node: FileInfo;
  depth: number;
  onSelect: (file: FileInfo) => void;
  selectedId?: string;
}> = ({ node, depth, onSelect, selectedId }) => {
  const [expanded, setExpanded] = useState(false);
  const isDir = node.type === 'directory';
  const isSelected = selectedId === node.id;

  const handleClick = () => {
    if (isDir) {
      setExpanded(!expanded);
    } else {
      onSelect(node);
    }
  };

  return (
    <div>
      <div
        className={`flex items-center py-1 cursor-pointer hover:bg-gray-800/50 text-sm ${isSelected ? 'bg-indigo-500/10 text-indigo-400' : 'text-gray-300'}`}
        style={{ paddingLeft: `${depth * 16 + 8}px` }}
        onClick={handleClick}
      >
        <span className="w-4 h-4 mr-1 flex items-center justify-center text-gray-500">
          {isDir ? (expanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />) : null}
        </span>
        <span className={`mr-2 ${isDir ? 'text-blue-400' : 'text-gray-400'}`}>
          {isDir ? <Folder size={14} /> : <File size={14} />}
        </span>
        <span className="truncate">{node.name}</span>
      </div>
      {isDir && expanded && node.children && (
        <div>
          {node.children.map(child => (
            <FileTreeNode
              key={child.id}
              node={child}
              depth={depth + 1}
              onSelect={onSelect}
              selectedId={selectedId}
            />
          ))}
        </div>
      )}
    </div>
  );
};

const FileTree: React.FC<FileTreeProps> = ({ files, onSelect, selectedId }) => {
  return (
    <div className="py-2">
      {files.map(file => (
        <FileTreeNode
          key={file.id}
          node={file}
          depth={0}
          onSelect={onSelect}
          selectedId={selectedId}
        />
      ))}
    </div>
  );
};

export default FileTree;
