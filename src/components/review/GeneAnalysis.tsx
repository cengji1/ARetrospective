/*
 * 文件说明：题材基因分析组件。
 * 作用：服务于涨停复盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useMemo } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import type { Stock } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { analyzeDistribution } from '../../utils/stockGene'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface GeneAnalysisProps {
  stocks: Stock[];
}

/** 分布条 */
const DistBar: React.FC<{ data: Record<string, number>; total: number; colors: string[] }> = ({
  data,
  total,
  colors,
}) => (
  <div className="space-y-1.5">
    {Object.entries(data).map(([label, count], i) => { // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
      const pct = total > 0 ? (count / total) * 100 : 0; // 声明 pct 变量，保存后续逻辑反复要使用的中间结果。
      return (
        <div key={label} className="flex items-center gap-2">
          <span className="text-[10px] text-gray-500 w-16 text-right shrink-0">
            {label}
          </span>
          <div className="flex-1 h-3 bg-[#eadfcb] rounded-full overflow-hidden">
            <div
              className="h-full rounded-full transition-all duration-500"
              style={{
                width: `${pct}%`,
                backgroundColor: colors[i % colors.length],
              }}
            />
          </div>
          <span className="text-[10px] text-gray-400 font-mono w-12 shrink-0">
            {count}只 {pct.toFixed(0)}%
          </span>
        </div>
      );
    })}
  </div>
);

/** 涨停基因分析面板 */
const GeneAnalysis: React.FC<GeneAnalysisProps> = ({ stocks }) => {
  const dist = useMemo(() => analyzeDistribution(stocks), [stocks]); // 缓存 dist 这份派生结果，避免每次渲染都重复执行相同计算。

  const highlights = useMemo(() => { // 缓存 highlights 这份派生结果，避免每次渲染都重复执行相同计算。
    const items: string[] = []; // 声明 items: string[] 变量，保存后续逻辑反复要使用的中间结果。

    const topPrice = Object.entries(dist.priceRanges).sort( // 按当前比较规则重新排序列表，控制界面最终的展示顺序。
      (a, b) => b[1] - a[1],
    )[0];
    if (topPrice) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      items.push(
        `${topPrice[0]}个股占比 ${((topPrice[1] / dist.total) * 100).toFixed(0)}%`,
      );
    }
    if (dist.subNewCount > 0) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      items.push(`次新股 ${dist.subNewCount} 家`);
    }
    if (dist.stateOwnedCount > 0) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      items.push(`国企 ${dist.stateOwnedCount} 家`);
    }

    const cm20 = dist.limitTypes['20CM'] || 0; // 声明 cm20 变量，保存后续逻辑反复要使用的中间结果。
    if (cm20 > 0) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      items.push(`20CM涨停 ${cm20} 家`);
    }
    return items; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }, [dist]);

  const PRICE_COLORS = ['#22c55e', '#3b82f6', '#f59e0b', '#ef4444']; // 声明 PRICE COLORS 变量，保存后续逻辑反复要使用的中间结果。
  const CAP_COLORS = ['#8b5cf6', '#06b6d4', '#f97316', '#ec4899']; // 声明 CAP COLORS 变量，保存后续逻辑反复要使用的中间结果。
  const BOARD_COLORS = ['#6b7280', '#3b82f6', '#f59e0b', '#ef4444']; // 声明 BOARD COLORS 变量，保存后续逻辑反复要使用的中间结果。

  return (
    <div className="h-full overflow-y-auto custom-scrollbar p-4 space-y-6">

      <div className="bg-[#f8f2e4] border border-[#3b2e21] rounded p-3">
        <div className="text-xs font-bold text-gray-200 mb-2">
          今日涨停基因速览
        </div>
        <div className="flex flex-wrap gap-2">
          {highlights.map((h, i) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
            <span
              key={i}
              className="text-[10px] px-2 py-1 rounded bg-[#eadfcb] border border-[#3b2e21] text-gray-300"
            >
              {h}
            </span>
          ))}
          <span className="text-[10px] px-2 py-1 rounded bg-[#eadfcb] border border-[#3b2e21] text-gray-500">
            共 {dist.total} 只涨停
          </span>
        </div>
      </div>


      <div>
        <div className="text-xs font-bold text-gray-300 mb-2">价格区间分布</div>
        <DistBar data={dist.priceRanges} total={dist.total} colors={PRICE_COLORS} />
      </div>


      <div>
        <div className="text-xs font-bold text-gray-300 mb-2">流通市值分布</div>
        <DistBar data={dist.capRanges} total={dist.total} colors={CAP_COLORS} />
      </div>


      <div>
        <div className="text-xs font-bold text-gray-300 mb-2">连板层级分布</div>
        <DistBar data={dist.boardTypes} total={dist.total} colors={BOARD_COLORS} />
      </div>
    </div>
  );
};

export default GeneAnalysis;

