/*
 * 文件说明：原因分类工具。
 * 作用：提供可复用的纯函数工具，支撑前端格式化、计算、导出和业务判断。
 */

import type { Stock } from '../types/stock'; // 导入 ../types/stock，让本文件能调用对应的函数、类型或组件。

export type ReasonCategory = 'performance' | 'policy' | 'sector' | 'event' | 'technical';  // 定义 ReasonCategory 类型，约束这类数据的字段结构。

export interface ReasonStat {  // 定义 ReasonStat 接口，说明对象应该具备哪些字段。
  category: ReasonCategory; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  label: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  color: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  count: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  stocks: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

const CATEGORIES: { cat: ReasonCategory; label: string; color: string; keywords: string[] }[] = [  // 定义 CATEGORIES，保存当前模块需要的配置、数据或中间结果。
  { cat: 'performance', label: '业绩驱动', color: '#eab308', keywords: ['业绩', '扭亏', '预告', '大增', '盈利', '利润'] }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { cat: 'event',       label: '事件催化', color: '#22c55e', keywords: ['催化', '发布', '春节', '出海', '需求', '订单', '出口', '票房'] }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { cat: 'sector',      label: '板块效应', color: '#ef4444', keywords: ['板块', '概念', '龙头', '补涨', '活跃', '领涨', '产业链'] }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { cat: 'policy',      label: '政策利好', color: '#3b82f6', keywords: ['政策', '国资', '改革', '放松', '投资计划', '补贴', '国企'] }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { cat: 'technical',   label: '技术形态', color: '#6b7280', keywords: ['突破', '加速', '妖股', '次新', '高换手', '接力'] }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
];

/** 对单只个股的 reason 做分类 */
const classifyOne = (reason: string): ReasonCategory => {  // 定义 classifyOne 函数或组件，封装这部分 UI 或业务处理。
  for (const { cat, keywords } of CATEGORIES) {  // 遍历数据集合，逐项执行同一套处理逻辑。
    if (keywords.some((kw) => reason.includes(kw))) return cat;  // 判断 (keywords.some((kw) => reason.includes(kw))) return cat;，决定是否进入这个处理分支。
  }
  return 'sector'; // 默认归为板块效应
};

/** 批量统计涨停驱动力分布 */
export const classifyReasons = (stocks: Stock[]): ReasonStat[] => {  // 定义 classifyReasons 函数或组件，封装这部分 UI 或业务处理。
  const map = new Map<ReasonCategory, string[]>();  // 定义 map，保存当前模块需要的配置、数据或中间结果。
  CATEGORIES.forEach(({ cat }) => map.set(cat, [])); // 遍历集合中的每一项，逐条完成后续处理。

  stocks.forEach((s) => { // 遍历集合中的每一项，逐条完成后续处理。
    const cat = classifyOne(s.reason);  // 定义 cat，保存当前模块需要的配置、数据或中间结果。
    map.get(cat)!.push(s.name); // 调用这行代码对应的处理能力，推进当前业务流程。
  });

  return CATEGORIES.map(({ cat, label, color }) => ({  // 返回当前函数的处理结果或页面要渲染的结构。
    category: cat, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    label, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    color, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    count: map.get(cat)!.length, // 调用这行代码对应的处理能力，推进当前业务流程。
    stocks: map.get(cat)!, // 调用这行代码对应的处理能力，推进当前业务流程。
  })).sort((a, b) => b.count - a.count);  // 对数组排序，决定数据展示或计算的先后顺序。
};
