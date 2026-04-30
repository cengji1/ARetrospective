/*
 * 文件说明：股票表格组件。
 * 作用：服务于涨停复盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import type { Stock, SortConfig } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { formatMoney } from '../../utils/format'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { classifyLimitType } from '../../utils/limitType'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface StockTableProps {
  stocks: Stock[];
  selectedCode: string | null;
  sortConfig: SortConfig;
  onSelect: (stock: Stock) => void;
  onSort: (field: keyof Stock) => void;
  watchlist?: string[];
  onToggleWatch?: (code: string) => void;
}

/** 排序指示器 */
const SortIndicator: React.FC<{ field: string; sortConfig: SortConfig }> = ({
  field,
  sortConfig,
}) => {
  if (sortConfig.field !== field) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return <span className="text-gray-700 ml-0.5">⇅</span>; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  return sortConfig.order === 'desc' ? ( // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    <Icons.ChevronDown size={10} className="inline ml-0.5 text-blue-400" />
  ) : (
    <Icons.ChevronUp size={10} className="inline ml-0.5 text-blue-400" />
  );
};

const COLUMNS: { key: keyof Stock | 'index' | 'conceptReason'; label: string; w: string; align: string; sortable: boolean }[] = [
  { key: 'index', label: '序', w: 'min-w-[44px]', align: 'text-center', sortable: false },
  { key: 'code', label: '代码', w: 'min-w-[88px]', align: 'text-center', sortable: false },
  { key: 'name', label: '名称', w: 'min-w-[128px]', align: 'text-left pl-3', sortable: false },
  { key: 'limitPct', label: '涨幅', w: 'min-w-[78px]', align: 'text-right', sortable: true },
  { key: 'price', label: '现价', w: 'min-w-[76px]', align: 'text-right', sortable: false },
  { key: 'amount', label: '成交额', w: 'min-w-[98px]', align: 'text-right', sortable: true },
  { key: 'floatVal', label: '流通值', w: 'min-w-[106px]', align: 'text-right', sortable: true },
  { key: 'turnover', label: '换手', w: 'min-w-[70px]', align: 'text-right', sortable: true },
  { key: 'sealMoney', label: '封板额', w: 'min-w-[96px]', align: 'text-right', sortable: true },
  { key: 'firstTime', label: '首封', w: 'min-w-[72px]', align: 'text-center', sortable: true },
  { key: 'sealTime', label: '末封', w: 'min-w-[72px]', align: 'text-center', sortable: true },
  { key: 'openCount', label: '炸', w: 'min-w-[56px]', align: 'text-center', sortable: true },
  { key: 'board', label: '连板', w: 'min-w-[64px]', align: 'text-center', sortable: true },
  { key: 'conceptReason', label: '概念 / 原因', w: 'min-w-[420px]', align: 'pl-3', sortable: false },
];

const StockTable: React.FC<StockTableProps> = ({
  stocks,
  selectedCode,
  sortConfig,
  onSelect,
  onSort,
  watchlist = [],
  onToggleWatch,
}) => {
  return (
    <div className="flex-1 overflow-auto custom-scrollbar">
      <table className="min-w-[1540px] w-max border-collapse text-left table-auto">
        <thead className="bg-[#f8f2e4] text-[12px] text-gray-500 font-medium sticky top-0 z-10">
          <tr>
            {COLUMNS.map((col) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
              <th
                key={col.key}
                className={`px-2 py-1.5 border-b border-[#3b2e21] ${col.w} ${col.align} font-normal ${col.sortable ? 'cursor-pointer hover:text-gray-300 select-none' : ''}`}
                onClick={() => col.sortable && col.key !== 'index' && col.key !== 'conceptReason' && onSort(col.key as keyof Stock)}
              >
                {col.label}
                {col.sortable && col.key !== 'index' && col.key !== 'conceptReason' && (
                  <SortIndicator field={col.key} sortConfig={sortConfig} />
                )}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-[#eadfcb] text-xs">
          {stocks.map((stock, idx) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
            <tr
              key={stock.code}
              onClick={() => onSelect(stock)}
              className={`cursor-pointer transition-colors group ${
                selectedCode === stock.code
                  ? 'bg-[#eadfcb] bg-opacity-80'
                  : 'hover:bg-[#f1e7d4]'
              }`}
            >
              <td className="px-2 py-2.5 text-center text-gray-600 font-mono text-[11px]">
                {idx + 1}
              </td>
              <td className="px-2 py-2.5 text-center font-mono text-yellow-600/90 text-[11px]">
                {stock.code}
              </td>
              <td className="px-2 py-2.5 text-left pl-3 font-semibold text-gray-200 group-hover:text-blue-400 transition-colors text-[12px]">
                <span className="inline-flex items-center gap-1">
                  {onToggleWatch && (
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        onToggleWatch(stock.code);
                      }}
                      className="shrink-0 hover:scale-125 transition-transform"
                      title={watchlist.includes(stock.code) ? '取消关注' : '加入自选'}
                    >
                      <Icons.Sparkles
                        size={12}
                        className={
                          watchlist.includes(stock.code)
                            ? 'text-yellow-400'
                            : 'text-gray-700 hover:text-gray-500'
                        }
                      />
                    </button>
                  )}
                  {stock.name}
                  {(() => {
                    const lt = classifyLimitType(stock); // 声明 lt 变量，保存后续逻辑反复要使用的中间结果。
                    return (
                      <span className={`ml-1 text-[8px] px-1 py-0.5 rounded text-white font-bold ${lt.color}`} title={lt.desc}>
                        {lt.label}
                      </span>
                    );
                  })()}
                </span>
              </td>
              <td
                className={`px-2 py-2.5 text-right font-mono font-bold text-[12px] ${
                  stock.limitPct > 15 ? 'text-purple-400' : 'text-red-500'
                }`}
              >
                {stock.limitPct.toFixed(2)}%
              </td>
              <td className="px-2 py-2.5 text-right font-mono text-gray-300">
                {stock.price}
              </td>
              <td className="px-2 py-2.5 text-right font-mono text-gray-400 text-[11px]">
                {formatMoney(stock.amount)}
              </td>
              <td className="px-2 py-2.5 text-right font-mono text-gray-500 text-[11px]">
                {formatMoney(stock.floatVal)}
              </td>
              <td className="px-2 py-2.5 text-right font-mono text-gray-400">
                {stock.turnover}%
              </td>
              <td className="px-2 py-2.5 text-right font-mono text-red-400 font-bold text-[11px]">
                {formatMoney(stock.sealMoney)}
              </td>
              <td className="px-2 py-2.5 text-center font-mono text-gray-500 text-[11px] scale-95">
                {stock.firstTime}
              </td>
              <td className="px-2 py-2.5 text-center font-mono text-gray-400 text-[11px] scale-95">
                {stock.sealTime}
              </td>
              <td
                className={`px-2 py-2.5 text-center font-mono font-bold ${
                  stock.openCount > 0 ? 'text-yellow-600' : 'text-gray-700'
                }`}
              >
                {stock.openCount > 0 ? stock.openCount : '-'}
              </td>
              <td className="px-2 py-2.5 text-center">
                <span
                  className={`px-1.5 py-0.5 rounded text-[10px] font-bold shadow-sm inline-block min-w-[36px] ${
                    stock.board >= 4
                      ? 'bg-red-600 text-white'
                      : stock.board === 3
                        ? 'bg-yellow-600 text-white'
                        : 'bg-blue-600 text-white'
                  }`}
                >
                  {stock.board}连板
                </span>
              </td>
              <td className="px-2 py-2.5 pl-3 max-w-[560px]">
                <div className="flex items-center gap-1.5 overflow-hidden">
                  {stock.concepts.slice(0, 2).map((c) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                    <span
                      key={c}
                      className="text-[10px] text-blue-400 border border-blue-900/50 px-1 rounded bg-[#f6efdf] whitespace-nowrap"
                    >
                      {c}
                    </span>
                  ))}
                  <span
                    className="text-gray-500 text-[10px] truncate max-w-[340px]"
                    title={stock.reason}
                  >
                    {stock.reason}
                  </span>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

export default StockTable;

