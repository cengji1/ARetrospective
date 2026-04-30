/*
 * 文件说明：板块时间线组件。
 * 作用：服务于涨停复盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import type { Stock } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { formatMoney } from '../../utils/format'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { classifyLimitType } from '../../utils/limitType'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface SectorTimelineProps {
  stocks: Stock[];
  onStockClick?: (stock: Stock) => void;
}

/**
 * 将封板时间转换为时间轴百分比位置
 * 交易时段：09:25~11:30 + 13:00~15:00 = 245分钟
 * 午休 11:30~13:00 压缩为窄条
 */
const timeToPercent = (timeStr: string): number => { // 定义 timeToPercent 这段可复用处理逻辑，集中处理当前组件的业务行为。
  const [h, m] = timeStr.split(':').map(Number); // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
  const mins = h * 60 + m; // 声明 mins 变量，保存后续逻辑反复要使用的中间结果。

  const AM_START = 9 * 60 + 25; // 09:25
  const AM_END = 11 * 60 + 30;  // 11:30
  const PM_START = 13 * 60;     // 13:00
  const PM_END = 15 * 60;       // 15:00

  const AM_LEN = AM_END - AM_START; // 125 min
  const PM_LEN = PM_END - PM_START; // 120 min
  const TOTAL = AM_LEN + PM_LEN;    // 245 min

  if (mins <= AM_START) return 0; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (mins <= AM_END) return ((mins - AM_START) / TOTAL) * 100; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (mins < PM_START) return (AM_LEN / TOTAL) * 100; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (mins <= PM_END) return ((AM_LEN + (mins - PM_START)) / TOTAL) * 100; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  return 100; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
};

const SectorTimeline: React.FC<SectorTimelineProps> = ({ stocks, onStockClick }) => {

  const sorted = [...stocks].sort((a, b) => { // 按当前比较规则重新排序列表，控制界面最终的展示顺序。
    if (a.board !== b.board) return b.board - a.board; // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return a.sealTime.localeCompare(b.sealTime); // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  });

  return (
    <div className="space-y-3">

      <div className="relative h-10 mx-2">
        <div className="absolute top-5 left-0 right-0 h-[3px] rounded-full bg-gradient-to-r from-yellow-600 via-blue-600 to-gray-600" />
        {[
          { t: '09:30', p: timeToPercent('09:30:00'), align: 'left' },
          { t: '10:30', p: timeToPercent('10:30:00'), align: 'center' },
          { t: '午休', p: (timeToPercent('11:30:00') + timeToPercent('13:00:00')) / 2, align: 'center' },
          { t: '14:00', p: timeToPercent('14:00:00'), align: 'center' },
          { t: '15:00', p: 100, align: 'right' },
        ].map(({ t, p, align }) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
          <div
            key={t}
            className={`absolute top-0 ${align === 'left' ? '' : align === 'right' ? '-translate-x-full' : '-translate-x-1/2'}`}
            style={{ left: `${p}%` }}
          >
            <span className="text-[10px] text-gray-500 font-mono">{t}</span>
            <div className="w-[1px] h-3 bg-gray-600 mx-auto mt-0.5" />
          </div>
        ))}

        {sorted.map((stock, idx) => { // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
          const pct = timeToPercent(stock.sealTime); // 声明 pct 变量，保存后续逻辑反复要使用的中间结果。
          const isLeader = idx === 0; // 声明 is Leader 变量，保存后续逻辑反复要使用的中间结果。
          return (
            <div
              key={stock.code}
              className="absolute top-3 w-3 h-3 rounded-full border-2 border-[#f6efdf] -translate-x-1/2 z-10"
              style={{
                left: `${Math.min(98, Math.max(2, pct))}%`,
                backgroundColor: isLeader ? '#eab308' : idx === 1 ? '#3b82f6' : '#6b7280',
                boxShadow: isLeader ? '0 0 8px #eab30880' : 'none',
              }}
              title={`${stock.name} ${stock.sealTime}`}
            />
          );
        })}
      </div>


      {sorted.map((stock, idx) => { // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
        const isLeader = idx === 0; // 声明 is Leader 变量，保存后续逻辑反复要使用的中间结果。
        const isSecond = idx === 1; // 声明 is Second 变量，保存后续逻辑反复要使用的中间结果。
        return (
          <div
            key={stock.code}
            onClick={() => onStockClick?.(stock)}
            className={`group flex items-center gap-3 px-3 py-2.5 rounded-lg border cursor-pointer transition-all duration-200 hover:-translate-y-0.5 hover:shadow-lg ${
              isLeader
                ? 'bg-gradient-to-r from-yellow-900/20 to-[#f8f2e4] border-yellow-800/60 hover:border-yellow-500 hover:shadow-yellow-900/30'
                : isSecond
                  ? 'bg-gradient-to-r from-blue-900/15 to-[#f8f2e4] border-blue-800/40 hover:border-blue-500'
                  : 'bg-[#f8f2e4] border-[#3b2e21] hover:border-gray-500'
            }`}
          >
            <div
              className={`w-11 h-11 rounded-lg flex flex-col items-center justify-center shrink-0 ${
                isLeader
                  ? 'bg-gradient-to-br from-yellow-500 to-red-600 text-white shadow-[0_0_12px_rgba(234,179,8,0.4)]'
                  : isSecond
                    ? 'bg-gradient-to-br from-blue-500 to-blue-700 text-white'
                    : 'bg-[#eadfcb] text-[#6b4f33]'
              }`}
            >
              <span className="text-[8px] leading-none font-bold">
                {sorted.length === 1 ? '独苗' : isLeader ? '龙头' : isSecond ? '龙二' : '跟风'}
              </span>
              <span className="text-sm font-bold font-mono">#{idx + 1}</span>
            </div>

            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 mb-1">
                <span className={`text-sm font-bold ${isLeader ? 'text-yellow-200' : 'text-gray-200'}`}>
                  {stock.name}
                </span>
                <span className="text-[10px] font-mono text-gray-500">{stock.code}</span>
                <span className={`text-[10px] px-1.5 py-0.5 rounded font-bold ${
                  stock.board >= 4 ? 'bg-red-600 text-white' : stock.board === 3 ? 'bg-yellow-600 text-white' : stock.board === 2 ? 'bg-blue-600 text-white' : 'bg-[#eadfcb] text-[#6b4f33]'
                }`}>
                  {stock.board}板
                </span>
                {(() => {
                  const lt = classifyLimitType(stock); // 声明 lt 变量，保存后续逻辑反复要使用的中间结果。
                  return <span className={`text-[8px] px-1 py-0.5 rounded text-white font-bold ${lt.color}`}>{lt.label}</span>; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
                })()}
              </div>
              <div className="flex items-center gap-3 text-[10px]">
                <span className="text-gray-500">封板 <span className={`font-mono ${isLeader ? 'text-yellow-400 font-bold' : 'text-gray-300'}`}>{stock.sealTime}</span></span>
                <span className="text-gray-500">首封 <span className="text-gray-400 font-mono">{stock.firstTime}</span></span>
                <span className="text-gray-500">炸板 <span className={stock.openCount > 0 ? 'text-yellow-500 font-bold' : 'text-gray-600'}>{stock.openCount}次</span></span>
                <span className="text-gray-500">封单 <span className="text-red-400 font-mono font-bold">{formatMoney(stock.sealMoney)}</span></span>
              </div>
              {stock.reason && (
                <div className="mt-1 text-[10px] text-gray-500 truncate">
                  <span className="text-yellow-600 font-bold mr-1">[逻辑]</span>{stock.reason}
                </div>
              )}
            </div>

            <div className="text-right shrink-0">
              <div className={`text-sm font-mono font-bold ${stock.limitPct > 15 ? 'text-purple-400' : 'text-red-500'}`}>
                +{stock.limitPct.toFixed(2)}%
              </div>
              <div className="text-[10px] text-gray-500 font-mono">{stock.price}</div>
            </div>
            <Icons.ArrowUpRight size={14} className="text-[#5f4a37] group-hover:text-[#8e2a1b] shrink-0" />
          </div>
        );
      })}
    </div>
  );
};

export default SectorTimeline;

