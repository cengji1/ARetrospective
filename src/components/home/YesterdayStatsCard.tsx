/*
 * 文件说明：昨日表现卡片组件。
 * 作用：服务于首页短线看盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import type { YesterdayLimitUpStats } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface YesterdayStatsCardProps {
  stats: YesterdayLimitUpStats;
}

const EFFECT_STYLE: Record<YesterdayLimitUpStats['profitEffect'], { label: string; color: string }> = {
  Strong: { label: '强', color: 'text-red-400' },
  Neutral: { label: '中', color: 'text-yellow-400' },
  Weak: { label: '弱', color: 'text-green-400' },
};

/** 昨日涨停池表现卡片 */
const YesterdayStatsCard: React.FC<YesterdayStatsCardProps> = ({ stats }) => {
  const effect = EFFECT_STYLE[stats.profitEffect]; // 声明 effect 变量，保存后续逻辑反复要使用的中间结果。

  return (
    <div className="flex flex-col gap-3 h-full justify-center">

      <div className="flex items-center justify-between bg-[#f6efdf] rounded border border-[#eadfcb] px-3 py-2">
        <div>
          <div className="text-[9px] text-gray-500">昨日涨停 {stats.date}</div>
          <div className="text-lg font-mono font-bold text-gray-200">
            {stats.totalCount} <span className="text-xs font-normal text-gray-500">家</span>
          </div>
        </div>
        <div className="text-right">
          <div className="text-[9px] text-gray-500">赚钱效应</div>
          <div className={`text-xl font-bold ${effect.color}`}>{effect.label}</div>
        </div>
      </div>


      <div className="grid grid-cols-2 gap-2">
        <div className="bg-[#f6efdf] rounded border border-[#eadfcb] p-2 text-center">
          <div className="text-[9px] text-gray-500">平均涨幅</div>
          <div className={`text-sm font-mono font-bold ${stats.avgPct > 0 ? 'text-red-400' : 'text-green-400'}`}>
            {stats.avgPct > 0 ? '+' : ''}{stats.avgPct}%
          </div>
        </div>
        <div className="bg-[#f6efdf] rounded border border-[#eadfcb] p-2 text-center">
          <div className="text-[9px] text-gray-500">连板成功率</div>
          <div className="text-sm font-mono font-bold text-red-400">
            {stats.successRate}%
          </div>
        </div>
        <div className="bg-[#f6efdf] rounded border border-[#eadfcb] p-2 text-center">
          <div className="text-[9px] text-gray-500">炸板率</div>
          <div className="text-sm font-mono font-bold text-yellow-400">
            {stats.failRate}%
          </div>
        </div>
        <div className="bg-[#f6efdf] rounded border border-[#eadfcb] p-2 text-center">
          <div className="text-[9px] text-gray-500">翻绿率</div>
          <div className="text-sm font-mono font-bold text-green-400">
            {stats.greenRate}%
          </div>
        </div>
      </div>

      <div className="text-[9px] text-gray-600 text-center">
        {stats.avgPct > 2
          ? '昨日涨停股今日整体溢价强，市场接力意愿高'
          : stats.avgPct > 0
            ? '昨日涨停股今日表现平淡，注意分化风险'
            : '昨日涨停股今日大幅亏损，亏钱效应扩散'}
      </div>
    </div>
  );
};

export default YesterdayStatsCard;

