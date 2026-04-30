/*
 * 文件说明：仪表盘卡片组件。
 * 作用：服务于通用界面模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。

interface DashboardCardProps {
  title: string;
  icon?: React.FC<{ size?: number; className?: string }>;
  children: React.ReactNode;
  className?: string;
}

const DashboardCard: React.FC<DashboardCardProps> = ({
  title,
  icon: Icon,
  children,
  className = '',
}) => (
  <div
    className={`ink-panel bg-[#f8f2e4] border border-[#3b2e21] rounded-sm flex flex-col ${className} shadow-sm`}
  >
    <div className="flex items-center justify-between px-3 py-2 border-b border-[#3b2e21] bg-[#f6efdf]/50 backdrop-blur-sm">
      <div className="flex items-center gap-2">
        {Icon && <Icon size={14} className="text-[#b72914]" />}
        <span className="text-xs font-bold text-gray-300 tracking-wide">
          {title}
        </span>
      </div>
      <div className="flex gap-1">
        <div className="w-1 h-1 rounded-full bg-gray-600"></div>
        <div className="w-1 h-1 rounded-full bg-gray-600"></div>
      </div>
    </div>
    <div className="flex-1 p-3 overflow-hidden relative">{children}</div>
  </div>
);

export default DashboardCard;

