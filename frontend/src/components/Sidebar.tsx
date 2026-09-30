import React from 'react';
import { NavLink } from 'react-router-dom';
import { LayoutDashboard, FolderGit2, Files, GitBranch, MessageSquare, Settings } from 'lucide-react';

const Sidebar: React.FC = () => {
  const links = [
    { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
    { to: '/repository', icon: FolderGit2, label: 'Repository' },
    { to: '/explorer', icon: Files, label: 'Explorer' },
    { to: '/graph', icon: GitBranch, label: 'Code Graph' },
    { to: '/query', icon: MessageSquare, label: 'AI Query' },
    { to: '/settings', icon: Settings, label: 'Settings' }
  ];

  return (
    <div className="w-[220px] flex-shrink-0 border-r border-gray-800 bg-gray-950 flex flex-col">
      <div className="p-4 border-b border-gray-800 flex items-center gap-2">
        <div className="w-8 h-8 bg-indigo-600 rounded flex items-center justify-center font-bold text-white">RL</div>
        <span className="font-bold text-xl tracking-tight text-gray-100">RepoLens</span>
      </div>
      <nav className="flex-1 py-4 px-2 space-y-1">
        {links.map(link => (
          <NavLink
            key={link.to}
            to={link.to}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2 rounded-md transition-colors ${
                isActive ? 'bg-indigo-500/10 text-indigo-400' : 'text-gray-400 hover:text-gray-100 hover:bg-gray-800/50'
              }`
            }
          >
            <link.icon size={18} />
            <span className="font-medium text-sm">{link.label}</span>
          </NavLink>
        ))}
      </nav>
    </div>
  );
};

export default Sidebar;
