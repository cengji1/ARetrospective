/*
 * 文件说明：板块摘要组件。
 * 作用：服务于深度分析模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useMemo } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import { formatMoney } from '../../utils/format'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import type { SectorDetail } from '../../services/analysisService'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface SectorSummaryProps {
  sector: SectorDetail;
}

const SUSTAIN_STYLE: Record<string, { label: string; color: string }> = {
  high: { label: '强', color: 'text-red-400 bg-red-900/30 border-red-800' },
  medium: { label: '中', color: 'text-yellow-400 bg-yellow-900/30 border-yellow-800' },
  low: { label: '弱', color: 'text-gray-400 bg-gray-800 border-gray-700' },
};

const SectorSummary: React.FC<SectorSummaryProps> = ({ sector }) => {
  const leader = useMemo(() => { // 缓存 leader 这份派生结果，避免每次渲染都重复执行相同计算。
    const sorted = [...sector.stocks].sort((a, b) => { // 按当前比较规则重新排序列表，控制界面最终的展示顺序。
      if (b.board !== a.board) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
        return b.board - a.board; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      }
      return b.sealMoney - a.sealMoney; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    });
    return sorted[0]; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }, [sector.stocks]);

  const sustainKey = (sector.sustainability || 'medium').toLowerCase(); // 声明 sustain Key 变量，保存后续逻辑反复要使用的中间结果。
  const sustain = SUSTAIN_STYLE[sustainKey] || SUSTAIN_STYLE.medium; // 声明 sustain 变量，保存后续逻辑反复要使用的中间结果。

  return (
    <div className="space-y-3">
      <div className="bg-gradient-to-r from-[#f8f2e4] to-[#f6efdf] rounded-lg border border-[#3b2e21] p-4">
        <div className="flex items-center gap-3 mb-3">
          <h3 className="text-lg font-bold text-gray-100">{sector.name}</h3>
          {sector.canonicalLabel && sector.canonicalLabel !== sector.name ? (
            <span className="text-[10px] rounded-full border border-[#d3b590] bg-[#fff1e6] px-2 py-0.5 text-[#8f3013]">
              统一归并：{sector.canonicalLabel}
            </span>
          ) : null}
          {sector.sourceType ? (
            <span className="text-[10px] rounded-full border border-[#d9ccb7] bg-[#fbf6ed] px-2 py-0.5 text-[#7a6958]">
                  {sector.sourceType === 'jiuyan_action' ? '人工板块' : '系统归并'}
            </span>
          ) : null}
          <span className="text-sm font-mono font-bold text-red-500">{sector.sectorChange}</span>
        </div>
        <div className="grid grid-cols-4 gap-3">
          <div className="bg-[#f6efdf] rounded border border-[#eadfcb] p-2 text-center">
            <div className="text-[9px] text-gray-500">涨停</div>
            <div className="text-lg font-mono font-bold text-red-400">{sector.limitUpCount}</div>
          </div>
          <div className="bg-[#f6efdf] rounded border border-[#eadfcb] p-2 text-center">
            <div className="text-[9px] text-gray-500">炸板</div>
            <div className="text-lg font-mono font-bold text-yellow-400">{sector.friedCount}</div>
          </div>
          <div className="bg-[#f6efdf] rounded border border-[#eadfcb] p-2 text-center">
            <div className="text-[9px] text-gray-500">总封板</div>
            <div className="text-sm font-mono font-bold text-red-400">{formatMoney(sector.totalSealMoney)}</div>
          </div>
          <div className="bg-[#f6efdf] rounded border border-[#eadfcb] p-2 text-center">
            <div className="text-[9px] text-gray-500">龙头</div>
            <div className="text-sm font-bold text-yellow-400">{leader?.name || '--'}</div>
            <div className="text-[9px] text-gray-500">{leader ? `${leader.board}板` : '--'}</div>
          </div>
        </div>
      </div>

      {(sector.catalyst || sector.logic) && (
        <div className="bg-[#f8f2e4] rounded-lg border border-[#3b2e21] p-4">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-bold text-gray-200 flex items-center gap-2">
              <Icons.Zap size={12} className="text-yellow-500" /> 板块催化 & 逻辑
            </span>
            <span className={`text-[9px] px-2 py-0.5 rounded border ${sustain.color}`}>
              持续性：{sustain.label}
            </span>
          </div>
          {sector.catalyst && (
            <div className="text-xs text-gray-300 leading-relaxed mb-1">
              <span className="text-yellow-600 font-bold mr-1">[催化]</span>
              {sector.catalyst}
            </div>
          )}
          {sector.logic && (
            <div className="text-xs text-gray-400 leading-relaxed">
              <span className="text-blue-400 font-bold mr-1">[逻辑]</span>
              {sector.logic}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default SectorSummary;

