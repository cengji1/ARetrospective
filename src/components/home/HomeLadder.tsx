/*
 * 文件说明：首页连板天梯组件。
 * 作用：服务于首页短线看盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import { useNavigate } from 'react-router-dom'; // 引入路由能力，处理跳转、参数和页面定位。
import type { LadderTier } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface HomeLadderProps {
  ladder: LadderTier[];
}

/** 首页连板天梯 */
const HomeLadder: React.FC<HomeLadderProps> = ({ ladder }) => {
  const navigate = useNavigate(); // 声明 navigate 变量，保存后续逻辑反复要使用的中间结果。

  return (
  <div className="flex flex-col gap-2 h-full justify-end pb-4">
    {ladder.map((tier) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
      <div
        key={tier.board}
        className="flex flex-col items-center animate-fade-in-up"
      >
        <div className="mb-1 text-[10px] text-gray-500 font-mono">
          {tier.board}连板
        </div>
        <div className="flex gap-1 flex-wrap justify-center max-w-full">
          {tier.stocks.map((stock) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
            <div
              key={stock.code}
              onClick={() => navigate(`/review?code=${stock.code}`)}
              className={`relative group cursor-pointer border border-gray-700 bg-[#eadfcb] hover:bg-[#e5d6bf] hover:border-red-500 transition-all px-3 py-1.5 rounded-sm min-w-[80px] text-center ${
                tier.board >= 4
                  ? 'bg-[#d9c1b2] border-[#9b6a54] text-[#5f2418] shadow-[0_2px_8px_rgba(109,66,46,0.18)]'
                  : 'text-gray-300'
              }`}
            >
              <div className="text-xs font-bold">{stock.name}</div>
              <div className={`text-[10px] ${tier.board >= 4 ? 'text-[#7a5b45] group-hover:text-[#8e2a1b]' : 'text-gray-500 group-hover:text-red-300'}`}>
                {stock.concept}
              </div>
            </div>
          ))}
        </div>
      </div>
    ))}
  </div>
  );
};

export default HomeLadder;

