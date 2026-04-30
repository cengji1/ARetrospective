/*
 * 文件说明：晋级漏斗组件。
 * 作用：服务于首页短线看盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import type { PromotionStat } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface PromotionFunnelProps {
  stats: PromotionStat[];
}

/** 连板晋级漏斗 */
const PromotionFunnel: React.FC<PromotionFunnelProps> = ({ stats }) => {
  return (
    <div className="flex flex-col gap-2 h-full justify-center">
      {stats.map((s) => { // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
        const rateColor =
          s.rate >= 40 ? 'text-red-400' : s.rate >= 20 ? 'text-yellow-400' : 'text-green-400';
        const barColor =
          s.rate >= 40 ? 'bg-red-600' : s.rate >= 20 ? 'bg-yellow-600' : 'bg-green-600';
        const failed = s.total - s.success; // 声明 failed 变量，保存后续逻辑反复要使用的中间结果。

        return (
          <div key={`${s.fromBoard}-${s.toBoard}`} className="flex items-center gap-2">

            <div className="w-14 text-right shrink-0">
              <span className="text-[10px] text-gray-400 font-mono">
                {s.fromBoard}→{s.toBoard}板
              </span>
            </div>


            <div className="flex-1 h-5 bg-[#eadfcb] rounded overflow-hidden flex relative">
              <div
                className={`h-full ${barColor} transition-all duration-700 flex items-center justify-end pr-1`}
                style={{ width: `${s.rate}%` }}
              >
                {s.rate >= 15 && (
                  <span className="text-[9px] text-white font-bold">
                    {s.success}
                  </span>
                )}
              </div>

              <div className="flex items-center pl-1.5">
                <span className="text-[9px] text-gray-600">{failed}淘汰</span>
              </div>
            </div>


            <div className="w-12 text-right shrink-0">
              <span className={`text-xs font-mono font-bold ${rateColor}`}>
                {s.rate.toFixed(1)}%
              </span>
            </div>
          </div>
        );
      })}


      <div className="flex justify-between items-center mt-1 px-1">
        <span className="text-[9px] text-gray-600">晋级率 = 成功晋级 / 拟晋级总数</span>
        <div className="flex gap-2 text-[9px]">
          <span className="flex items-center gap-1">
            <div className="w-2 h-2 rounded-sm bg-red-600" /> &gt;40%
          </span>
          <span className="flex items-center gap-1">
            <div className="w-2 h-2 rounded-sm bg-yellow-600" /> 20-40%
          </span>
          <span className="flex items-center gap-1">
            <div className="w-2 h-2 rounded-sm bg-green-600" /> &lt;20%
          </span>
        </div>
      </div>
    </div>
  );
};

export default PromotionFunnel;

