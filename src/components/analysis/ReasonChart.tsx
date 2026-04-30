/*
 * 文件说明：原因分布图表组件。
 * 作用：服务于深度分析模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useMemo } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import type { Stock } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { classifyReasons } from '../../utils/reasonClassify'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface ReasonChartProps {
  stocks: Stock[];
}

/** 涨停驱动力分布（纯 Tailwind 条形图） */
const ReasonChart: React.FC<ReasonChartProps> = ({ stocks }) => {
  const stats = useMemo(() => classifyReasons(stocks), [stocks]); // 缓存 stats 这份派生结果，避免每次渲染都重复执行相同计算。
  const total = stocks.length; // 声明 total 变量，保存后续逻辑反复要使用的中间结果。

  return (
    <div className="space-y-2.5">
      {stats.map((s) => { // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
        const pct = total > 0 ? (s.count / total) * 100 : 0; // 声明 pct 变量，保存后续逻辑反复要使用的中间结果。
        return (
          <div key={s.category}>
            <div className="flex items-center justify-between mb-1">
              <div className="flex items-center gap-2">
                <div className="w-2 h-2 rounded-full" style={{ backgroundColor: s.color }} />
                <span className="text-xs text-gray-300">{s.label}</span>
              </div>
              <span className="text-[10px] text-gray-500 font-mono">
                {s.count}只 {pct.toFixed(0)}%
              </span>
            </div>
            <div className="w-full h-3 bg-[#eadfcb] rounded-full overflow-hidden">
              <div
                className="h-full rounded-full transition-all duration-500"
                style={{ width: `${pct}%`, backgroundColor: s.color }}
              />
            </div>
            {s.stocks.length > 0 && (
              <div className="mt-0.5 text-[9px] text-gray-600 truncate pl-4">
                {s.stocks.slice(0, 5).join('、')}{s.stocks.length > 5 ? '...' : ''}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
};

export default ReasonChart;

