/*
 * 文件说明：连板侧栏组件。
 * 作用：服务于涨停复盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useMemo } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import type { Stock } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface LadderSidebarProps {
  stocks: Stock[];
  selectedCode: string | null;
  onSelect: (stock: Stock) => void;
}

const LadderSidebar: React.FC<LadderSidebarProps> = ({
  stocks,
  selectedCode,
  onSelect,
}) => {
  const ladderGroups = useMemo(() => { // 缓存 ladderGroups 这份派生结果，避免每次渲染都重复执行相同计算。
    const groups: Record<string, Stock[]> = {
      '5板': [],
      '4板': [],
      '3板': [],
      '2板': [],
      '首板': [],
    };
    stocks.forEach((s) => {
      const key =
        s.board >= 5
          ? '5板'
          : s.board === 4
            ? '4板'
            : s.board === 3
              ? '3板'
              : s.board === 2
                ? '2板'
                : '首板';
      groups[key].push(s);
    });
    return groups; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }, [stocks]);

  return (
    <div className="w-56 bg-[#f6efdf] border-r border-[#3b2e21] flex flex-col shrink-0">
      <div className="h-10 px-3 border-b border-[#3b2e21] bg-[#f8f2e4] flex items-center justify-between">
        <span className="text-xs font-bold text-gray-200 flex items-center gap-2">
          <Icons.TrendingUp size={14} className="text-red-500" />
          连板天梯
        </span>
        <span className="text-[10px] text-gray-500">实时</span>
      </div>
      <div className="flex-1 overflow-y-auto p-2 space-y-4 custom-scrollbar">
        {Object.entries(ladderGroups).map( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
          ([key, group]) =>
            group.length > 0 && (
              <div key={key} className="animate-fade-in-up">
                <div className="flex justify-between items-center mb-2 px-1">
                  <span
                    className={`text-[10px] px-2 py-0.5 rounded font-bold border ${
                      key.includes('5') || key.includes('4')
                        ? 'bg-red-900/30 text-red-400 border-red-900'
                        : key.includes('3')
                          ? 'bg-yellow-900/30 text-yellow-400 border-yellow-900'
                          : 'bg-[#f1e7d4] text-gray-400 border-[#3b2e21]'
                    }`}
                  >
                    {key}
                  </span>
                  <span className="text-[10px] text-gray-600 font-mono">
                    {group.length}家
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  {group.map((s) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                    <button
                      key={s.code}
                      onClick={() => onSelect(s)}
                      className={`text-[11px] py-1.5 px-2 text-left rounded border transition-all truncate relative overflow-hidden ${
                        selectedCode === s.code
                          ? 'bg-red-600 text-white border-red-500 shadow-[0_0_10px_rgba(220,38,38,0.4)]'
                          : 'bg-[#eadfcb] border-[#3b2e21] text-gray-300 hover:border-gray-500 hover:bg-[#e5d6bf]'
                      }`}
                    >
                      <div className="font-medium truncate">{s.name}</div>
                      <div
                        className={`text-[9px] font-mono mt-0.5 ${
                          selectedCode === s.code
                            ? 'text-red-100'
                            : 'text-gray-500'
                        }`}
                      >
                        {s.code}
                      </div>
                      {s.turnover > 30 && (
                        <div className="absolute top-0 right-0 w-1.5 h-1.5 bg-yellow-500 rounded-bl" />
                      )}
                    </button>
                  ))}
                </div>
              </div>
            ),
        )}
      </div>
    </div>
  );
};

export default LadderSidebar;

