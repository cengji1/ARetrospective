/*
 * 文件说明：席位表格组件。
 * 作用：服务于龙虎榜模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import type { DragonSeat } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { formatMoney } from '../../utils/format'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface SeatTableProps {
  title: string;
  type: 'buy' | 'sell';
  seats: DragonSeat[];
  selectedSeatName: string | null;
  onSeatClick: (seat: DragonSeat) => void;
}

/** 席位详情表（买入/卖出） */
const SeatTable: React.FC<SeatTableProps> = ({
  title,
  type,
  seats,
  selectedSeatName,
  onSeatClick,
}) => {
  const isBuy = type === 'buy'; // 声明 is Buy 变量，保存后续逻辑反复要使用的中间结果。
  const palette = isBuy
    ? {
        titleText: 'text-[#8e2a1b]',
        rankBadge: 'bg-[#b72914] text-[#fff4e8]',
        amountText: 'text-[#8e2a1b]',
        progressBar: 'bg-[#d96a55]',
      }
    : {
        titleText: 'text-[#1f6a45]',
        rankBadge: 'bg-[#2f7a57] text-[#f0fff6]',
        amountText: 'text-[#1f6a45]',
        progressBar: 'bg-[#5aa37f]',
      };
  const icon = isBuy ? (
    <Icons.TrendingUp size={14} />
  ) : (
    <Icons.ArrowDownRight size={14} />
  );
  const maxAmount = seats.length > 0 ? Math.max(seats[0].amount, 1) : 1; // 声明 max Amount 变量，保存后续逻辑反复要使用的中间结果。

  return (
    <div className="bg-[#f6efdf] border border-[#3b2e21] rounded p-4">
      <div className="flex justify-between items-center mb-4 pb-2 border-b border-[#3b2e21]">
        <span className={`text-sm font-bold ${palette.titleText} flex items-center gap-2`}>
          {icon} {title}
        </span>
        <span className="text-xs text-gray-500">
          合计: {formatMoney(seats.reduce((a, b) => a + b.amount, 0))}
        </span>
      </div>
      <div className="space-y-3">
        {seats.map((seat, i) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
          <div
            key={i}
            onClick={() => onSeatClick(seat)}
            className={`flex flex-col gap-1 p-1 rounded cursor-pointer transition-colors ${
              selectedSeatName === seat.name
                ? 'bg-[#efe3cf] border border-[#8e2a1b]/50'
                : 'hover:bg-[#f1e7d4] border border-transparent'
            }`}
          >
            <div className="flex justify-between text-xs items-center">
              <div className="flex items-center gap-2 flex-1 min-w-0">
                <span
                  className={`w-4 h-4 flex items-center justify-center rounded text-[9px] font-bold shrink-0 ${
                    i === 0
                      ? palette.rankBadge
                      : 'bg-[#eadfcb] text-gray-500'
                  }`}
                >
                  {i + 1}
                </span>
                <span
                  className={`truncate font-medium ${
                    selectedSeatName === seat.name
                      ? 'text-[#8e2a1b]'
                      : 'text-gray-300'
                  }`}
                  title={seat.name}
                >
                  {seat.name}
                </span>
                {seat.tag ? (
                  <span
                    className="truncate text-[10px] text-[#8e2a1b]"
                    title={seat.tag}
                  >
                    {seat.tag}
                  </span>
                ) : null}
              </div>
              <span
                className={`font-mono ${palette.amountText} shrink-0 ml-2`}
              >
                {formatMoney(seat.amount)}
              </span>
            </div>
            <div className="w-full h-1 bg-[#eadfcb] rounded-full overflow-hidden">
              <div
                className={`h-full ${palette.progressBar}`}
                style={{
                  width: `${(seat.amount / maxAmount) * 100}%`,
                }}
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default SeatTable;

