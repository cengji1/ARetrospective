/*
 * 文件说明：日期筛选器组件。
 * 作用：服务于龙虎榜模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface CalendarFilterProps {
  selectedDate: string;
  dates: string[];
  onDateChange: (date: string) => void;
}

/** Date switcher for latest listing dates */
const CalendarFilter: React.FC<CalendarFilterProps> = ({
  selectedDate,
  dates,
  onDateChange,
}) => {
  return (
    <div className="mt-2 flex items-center gap-2 text-xs">
      {dates.map((d) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
        <button
          key={d}
          onClick={() => onDateChange(d)}
          className={`rounded border px-2 py-1 transition-colors ${
            selectedDate === d
              ? 'border-[#8e2a1b] bg-[#f3ddd6] text-[#8e2a1b] shadow-sm'
              : 'border-[#8c7a64] bg-[#f8f2e4] text-gray-500 hover:border-[#8e2a1b] hover:text-[#8e2a1b]'
          }`}
        >
          <Icons.Clock size={10} className="-mt-0.5 mr-1 inline" />
          {d}
        </button>
      ))}
    </div>
  );
};

export default CalendarFilter;

