/*
 * 文件说明：历史回测组件。
 * 作用：服务于龙虎榜模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface BacktestRecord {
  date: string;
  name?: string;
  type: string;
  nextOpen: number;
  nextClose: number;
}

interface HistoryBacktestProps {
  title: string;
  stats: { winRate: number; avgPremium: number | string };
  records: BacktestRecord[];
  mode: 'stock' | 'seat';
}

/** 历史回测模块 */
const HistoryBacktest: React.FC<HistoryBacktestProps> = ({
  title,
  stats,
  records,
  mode,
}) => (
  <div className="bg-[#f6efdf] border border-[#3b2e21] rounded p-4 mb-6">
    <div className="flex justify-between items-center mb-3 pb-2 border-b border-[#3b2e21]">
      <span className="text-sm font-bold text-gray-200 flex items-center gap-2">
        <Icons.History size={14} className="text-blue-400" /> {title}
      </span>
      <div className="flex gap-3 text-xs">
        <span className="text-gray-500">
          胜率:{' '}
          <span className="text-red-400 font-bold">{stats.winRate}%</span>
        </span>
        <span className="text-gray-500">
          平均溢价:{' '}
          <span className="text-red-400 font-bold">
            {Number(stats.avgPremium) > 0 ? '+' : ''}
            {stats.avgPremium}%
          </span>
        </span>
      </div>
    </div>
    <div className="space-y-1">
      <div
        className={`grid ${mode === 'seat' ? 'grid-cols-5' : 'grid-cols-4'} text-[10px] text-gray-500 px-2 pb-1`}
      >
        <span>日期</span>
        {mode === 'seat' && <span>股票名称</span>}
        <span>{mode === 'seat' ? '操作类型' : '触发类型'}</span>
        <span className="text-right">次日竞价</span>
        <span className="text-right">次日收盘</span>
      </div>
      {records.length > 0 ? (
        records.map((rec, idx) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
          <div
            key={idx}
            className={`grid ${mode === 'seat' ? 'grid-cols-5' : 'grid-cols-4'} text-xs px-2 py-1.5 bg-[#f8f2e4] rounded border border-[#eadfcb]`}
          >
            <span className="text-gray-400 font-mono">{rec.date}</span>
            {mode === 'seat' && (
              <span className="text-yellow-500 font-bold truncate pr-2">
                {rec.name}
              </span>
            )}
            <span className="text-blue-400 truncate">{rec.type}</span>
            <span
              className={`text-right font-mono ${rec.nextOpen > 0 ? 'text-red-500' : 'text-green-500'}`}
            >
              {rec.nextOpen > 0 ? '+' : ''}
              {rec.nextOpen}%
            </span>
            <span
              className={`text-right font-mono ${rec.nextClose > 0 ? 'text-red-500' : 'text-green-500'}`}
            >
              {rec.nextClose > 0 ? '+' : ''}
              {rec.nextClose}%
            </span>
          </div>
        ))
      ) : (
        <div className="text-xs text-gray-500 px-2 py-3 bg-[#f8f2e4] rounded border border-[#eadfcb]">
          暂无可用历史回测数据
        </div>
      )}
    </div>
  </div>
);

export default HistoryBacktest;

