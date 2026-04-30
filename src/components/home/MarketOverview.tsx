/*
 * 文件说明：市场概览组件。
 * 作用：服务于首页短线看盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import type { MarketIndex } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface MarketOverviewProps {
  indices: MarketIndex[];
}

/** 顶部指数条 */
const MarketOverview: React.FC<MarketOverviewProps> = ({ indices }) => (
  <div className="h-10 bg-[#f6efdf] border-b border-[#3b2e21] flex items-center px-4 overflow-x-auto no-scrollbar gap-6 shrink-0">
    {indices.map((idx, i) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
      <div key={i} className="flex items-center gap-2 shrink-0">
        <span className="text-xs text-gray-400">{idx.name}</span>
        <span
          className={`text-sm font-mono font-bold ${
            idx.status === 'up'
              ? 'text-red-500'
              : idx.status === 'down'
                ? 'text-green-500'
                : 'text-gray-300'
          }`}
        >
          {idx.value}
        </span>
        <span
          className={`text-xs font-mono ${
            idx.status === 'up'
              ? 'text-red-500'
              : idx.status === 'down'
                ? 'text-green-500'
                : 'text-gray-400'
          }`}
        >
          {idx.change}
        </span>
      </div>
    ))}
  </div>
);

export default MarketOverview;

