/*
 * 文件说明：筛选栏组件。
 * 作用：服务于涨停复盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import type { FilterState } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface FilterBarProps {
  onApply: (filters: FilterState) => void;
  onReset: () => void;
  watchlistMode: boolean;
  onToggleWatchlistMode: () => void;
}

const DEFAULT_FILTER: FilterState = {
  boardMin: 0,
  boardMax: 99,
  marketCapMin: 0,
  marketCapMax: 99999,
  turnoverMin: 0,
  turnoverMax: 100,
  sealMoneyMin: 0,
  sealMoneyMax: 999999,
  searchQuery: '',
};

const FilterBar: React.FC<FilterBarProps> = ({
  onApply,
  onReset,
  watchlistMode,
  onToggleWatchlistMode,
}) => {
  const [filters, setFilters] = useState<FilterState>({ ...DEFAULT_FILTER }); // 声明 filters 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [expanded, setExpanded] = useState(false); // 声明 expanded 状态，用来驱动当前组件对应的界面数据和交互结果。

  const update = (key: keyof FilterState, val: string) => { // 定义 update 这段可复用处理逻辑，集中处理当前组件的业务行为。
    setFilters((prev) => ({ // 更新 Filters 对应的组件状态，驱动界面内容或交互反馈同步变化。
      ...prev,
      [key]: key === 'searchQuery' ? val : Number(val) || 0,
    }));
  };

  const handleApply = () => onApply(filters); // 声明 handle Apply 变量，保存后续逻辑反复要使用的中间结果。

  const handleReset = () => { // 定义 handleReset 这段可复用处理逻辑，集中处理当前组件的业务行为。
    const reset = { ...DEFAULT_FILTER }; // 声明 reset 变量，保存后续逻辑反复要使用的中间结果。
    setFilters(reset); // 更新 Filters 对应的组件状态，驱动界面内容或交互反馈同步变化。
    onReset();
  };

  return (
    <div className="bg-[#f8f2e4] border-b border-[#3b2e21] px-4 py-2 shrink-0">

      <div className="flex items-center gap-3">
        <div className="relative flex-1 max-w-xs">
          <div className="absolute left-2.5 top-1/2 -translate-y-1/2 text-gray-500">
            <Icons.Search size={14} />
          </div>
          <input
            type="text"
            placeholder="代码 / 简称 / 概念"
            value={filters.searchQuery}
            onChange={(e) => {
              update('searchQuery', e.target.value);
              onApply({ ...filters, searchQuery: e.target.value });
            }}
            className="w-full bg-[#f6efdf] border border-[#3b2e21] rounded-full pl-8 pr-3 py-1 text-xs text-gray-200 focus:outline-none focus:border-blue-500 transition-colors"
          />
        </div>

        <div className="h-5 w-[1px] bg-[#3b2e21]" />


        <button
          onClick={onToggleWatchlistMode}
          className={`flex items-center gap-1.5 px-3 py-1 text-xs rounded border transition-all ${
            watchlistMode
              ? 'bg-yellow-900/30 border-yellow-600 text-yellow-500'
              : 'border-[#3b2e21] text-gray-400 hover:text-white hover:border-gray-500'
          }`}
        >
          <Icons.Sparkles
            size={12}
            className={watchlistMode ? 'text-yellow-500' : 'text-gray-500'}
          />
          <span>只看自选</span>
        </button>

        <div className="flex-1" />

        <button
          onClick={() => setExpanded(!expanded)} // 更新 Expanded 对应的组件状态，驱动界面内容或交互反馈同步变化。
          className="flex items-center gap-1.5 px-3 py-1 text-xs rounded border border-[#3b2e21] text-gray-400 hover:text-white hover:border-gray-500 transition-colors"
        >
          <Icons.Filter size={12} />
          <span>高级筛选</span>
          {expanded ? (
            <Icons.ChevronUp size={12} />
          ) : (
            <Icons.ChevronDown size={12} />
          )}
        </button>
      </div>


      {expanded && (
        <div className="mt-3 pt-3 border-t border-[#3b2e21] flex flex-wrap items-end gap-4 animate-fade-in">

          <div className="flex flex-col gap-1">
            <label className="text-[10px] text-gray-500">连板数</label>
            <div className="flex items-center gap-1">
              <input
                type="number"
                min={0}
                value={filters.boardMin || ''}
                onChange={(e) => update('boardMin', e.target.value)}
                placeholder="0"
                className="w-14 bg-[#f6efdf] border border-[#3b2e21] rounded px-2 py-1 text-xs text-gray-200 focus:outline-none focus:border-blue-500"
              />
              <span className="text-gray-600 text-xs">~</span>
              <input
                type="number"
                min={0}
                value={filters.boardMax === 99 ? '' : filters.boardMax}
                onChange={(e) => update('boardMax', e.target.value || '99')}
                placeholder="∞"
                className="w-14 bg-[#f6efdf] border border-[#3b2e21] rounded px-2 py-1 text-xs text-gray-200 focus:outline-none focus:border-blue-500"
              />
            </div>
          </div>


          <div className="flex flex-col gap-1">
            <label className="text-[10px] text-gray-500">市值（亿）</label>
            <div className="flex items-center gap-1">
              <input
                type="number"
                min={0}
                value={filters.marketCapMin || ''}
                onChange={(e) => update('marketCapMin', e.target.value)}
                placeholder="0"
                className="w-16 bg-[#f6efdf] border border-[#3b2e21] rounded px-2 py-1 text-xs text-gray-200 focus:outline-none focus:border-blue-500"
              />
              <span className="text-gray-600 text-xs">~</span>
              <input
                type="number"
                min={0}
                value={
                  filters.marketCapMax >= 99999 ? '' : filters.marketCapMax
                }
                onChange={(e) =>
                  update('marketCapMax', e.target.value || '99999')
                }
                placeholder="∞"
                className="w-16 bg-[#f6efdf] border border-[#3b2e21] rounded px-2 py-1 text-xs text-gray-200 focus:outline-none focus:border-blue-500"
              />
            </div>
          </div>


          <div className="flex flex-col gap-1">
            <label className="text-[10px] text-gray-500">换手率（%）</label>
            <div className="flex items-center gap-1">
              <input
                type="number"
                min={0}
                value={filters.turnoverMin || ''}
                onChange={(e) => update('turnoverMin', e.target.value)}
                placeholder="0"
                className="w-14 bg-[#f6efdf] border border-[#3b2e21] rounded px-2 py-1 text-xs text-gray-200 focus:outline-none focus:border-blue-500"
              />
              <span className="text-gray-600 text-xs">~</span>
              <input
                type="number"
                min={0}
                value={filters.turnoverMax >= 100 ? '' : filters.turnoverMax}
                onChange={(e) => update('turnoverMax', e.target.value || '100')}
                placeholder="∞"
                className="w-14 bg-[#f6efdf] border border-[#3b2e21] rounded px-2 py-1 text-xs text-gray-200 focus:outline-none focus:border-blue-500"
              />
            </div>
          </div>


          <div className="flex flex-col gap-1">
            <label className="text-[10px] text-gray-500">封单额（万）</label>
            <div className="flex items-center gap-1">
              <input
                type="number"
                min={0}
                value={filters.sealMoneyMin || ''}
                onChange={(e) => update('sealMoneyMin', e.target.value)}
                placeholder="0"
                className="w-16 bg-[#f6efdf] border border-[#3b2e21] rounded px-2 py-1 text-xs text-gray-200 focus:outline-none focus:border-blue-500"
              />
              <span className="text-gray-600 text-xs">~</span>
              <input
                type="number"
                min={0}
                value={
                  filters.sealMoneyMax >= 999999 ? '' : filters.sealMoneyMax
                }
                onChange={(e) =>
                  update('sealMoneyMax', e.target.value || '999999')
                }
                placeholder="∞"
                className="w-16 bg-[#f6efdf] border border-[#3b2e21] rounded px-2 py-1 text-xs text-gray-200 focus:outline-none focus:border-blue-500"
              />
            </div>
          </div>


          <div className="flex items-end gap-2 pb-0.5 ml-auto">
            <button
              onClick={handleApply}
              className="px-4 py-1 text-xs rounded bg-blue-600 text-white hover:bg-blue-500 transition-colors font-medium"
            >
              应用筛选
            </button>
            <button
              onClick={handleReset}
              className="flex items-center gap-1 px-3 py-1 text-xs rounded border border-[#3b2e21] text-gray-400 hover:text-white hover:border-gray-500 transition-colors"
            >
              <Icons.RotateCcw size={11} />
              重置
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default FilterBar;

