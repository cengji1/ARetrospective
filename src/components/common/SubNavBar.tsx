/*
 * 文件说明：二级导航栏组件。
 * 作用：服务于通用界面模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。

interface TabItem {
  key: string;
  label: string;
  icon?: React.FC<{ size?: number; className?: string }>;
}

interface SubNavBarProps {
  tabs?: TabItem[];
  activeTab?: string;
  onTabChange?: (key: string) => void;
  leftActions?: React.ReactNode;
  rightActions?: React.ReactNode;
}

/** 页面内子导航栏 */
const SubNavBar: React.FC<SubNavBarProps> = ({
  tabs,
  activeTab,
  onTabChange,
  leftActions,
  rightActions,
}) => {
  return (
    <div className="h-9 bg-[#f6efdf] border-b border-[#3b2e21] flex items-center justify-between px-4 shrink-0">
      <div className="flex items-center gap-1">

        {leftActions}


        {tabs && tabs.length > 0 && (
          <div className="flex items-center gap-0.5">
            {tabs.map((tab) => { // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
              const isActive = activeTab === tab.key; // 声明 is Active 变量，保存后续逻辑反复要使用的中间结果。
              return (
                <button
                  key={tab.key}
                  onClick={() => onTabChange?.(tab.key)}
                  className={`relative px-3 py-1.5 text-xs rounded-t transition-colors flex items-center gap-1 ${
                    isActive
                      ? 'text-[#b72914] font-bold'
                      : 'text-gray-500 hover:text-[#b72914]'
                  }`}
                >
                  {tab.icon && <tab.icon size={11} />}
                  {tab.label}
                  {isActive && (
                    <div className="absolute bottom-0 left-1 right-1 h-[2px] bg-[#b72914] rounded-full" />
                  )}
                </button>
              );
            })}
          </div>
        )}
      </div>


      {rightActions && (
        <div className="flex items-center gap-3 text-xs text-gray-400">
          {rightActions}
        </div>
      )}
    </div>
  );
};

export default SubNavBar;

