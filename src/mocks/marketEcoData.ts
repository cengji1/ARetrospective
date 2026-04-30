/*
 * 文件说明：marketEcoData模拟数据。
 * 作用：用于本地开发或接口缺失时提供前端页面可展示的占位业务数据。
 */

import type { PromotionStat, YesterdayLimitUpStats, StockDiagnosis, Stock } from '../types/stock'; // 导入 ../types/stock，让本文件能调用对应的函数、类型或组件。

/** 连板晋级率（与 HOME_LADDER 逻辑关联） */
export const PROMOTION_STATS: PromotionStat[] = [  // 定义 PROMOTION_STATS，保存当前模块需要的配置、数据或中间结果。
  { fromBoard: 1, toBoard: 2, total: 57, success: 12, rate: 21.1 }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { fromBoard: 2, toBoard: 3, total: 12, success: 5, rate: 41.7 }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { fromBoard: 3, toBoard: 4, total: 5, success: 2, rate: 40.0 }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { fromBoard: 4, toBoard: 5, total: 2, success: 1, rate: 50.0 }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
];

/** 昨日涨停池表现（与今日情绪分 82 保持正相关） */
export const YESTERDAY_STATS: YesterdayLimitUpStats = {  // 定义 YESTERDAY_STATS，保存当前模块需要的配置、数据或中间结果。
  date: '02-06', // 执行当前语句，完成该位置对应的数据处理或流程控制。
  totalCount: 57, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  avgPct: 3.5, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  successRate: 21.1, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  failRate: 12.3, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  greenRate: 8.8, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  profitEffect: 'Strong', // 执行当前语句，完成该位置对应的数据处理或流程控制。
};

/** 生成个股诊断（基于规则） */
export const generateDiagnosis = (stock: Stock): StockDiagnosis => {  // 定义 generateDiagnosis 函数或组件，封装这部分 UI 或业务处理。
  const emotion = Math.min(100, stock.board * 20 + (stock.openCount === 0 ? 10 : -5));  // 定义 emotion，保存当前模块需要的配置、数据或中间结果。
  const money = Math.min(100, Math.round((stock.sealMoney / 500000000) * 100));  // 定义 money，保存当前模块需要的配置、数据或中间结果。
  const trend = stock.limitPct > 15 ? 85 : stock.limitPct > 9.9 ? 70 : 50;  // 定义 trend，保存当前模块需要的配置、数据或中间结果。
  const sector = stock.concepts.length >= 2 ? 80 : 60;  // 定义 sector，保存当前模块需要的配置、数据或中间结果。
  const hotspot = stock.board >= 3 ? 90 : stock.board === 2 ? 70 : 50;  // 定义 hotspot，保存当前模块需要的配置、数据或中间结果。
  const position = stock.board >= 4 ? 95 : stock.board === 3 ? 75 : stock.board === 2 ? 60 : 40;  // 定义 position，保存当前模块需要的配置、数据或中间结果。

  const score = Math.round((emotion + money + trend + sector + hotspot + position) / 6);  // 定义 score，保存当前模块需要的配置、数据或中间结果。

  const comments: string[] = [];  // 定义 comments，保存当前模块需要的配置、数据或中间结果。
  if (stock.board >= 4) comments.push(`${stock.board}连板高标股，市场辨识度极高`);  // 判断 (stock.board >= 4) comments.push(`${stock.board}连板高标股，市场辨识度极高`);，决定是否进入这个处理分支。
  else if (stock.board >= 2) comments.push(`${stock.board}连板，处于加速阶段`);  // 处理上一个条件不成立时的备用逻辑。
  else comments.push('首板涨停，需观察次日溢价');  // 处理上一个条件不成立时的备用逻辑。

  if (stock.openCount === 0) comments.push('一封到底，筹码锁定好');  // 判断 (stock.openCount === 0) comments.push('一封到底，筹码锁定好');，决定是否进入这个处理分支。
  else if (stock.openCount >= 3) comments.push(`炸板${stock.openCount}次，分歧较大需谨慎`);  // 处理上一个条件不成立时的备用逻辑。

  if (stock.sealMoney > 200000000) comments.push('封单超2亿，资金认可度高');  // 判断 (stock.sealMoney > 200000000) comments.push('封单超2亿，资金认可度高');，决定是否进入这个处理分支。
  if (stock.turnover > 30) comments.push('换手率偏高，短线博弈激烈');  // 判断 (stock.turnover > 30) comments.push('换手率偏高，短线博弈激烈');，决定是否进入这个处理分支。

  return {  // 返回当前函数的处理结果或页面要渲染的结构。
    code: stock.code, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    score, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    dimensions: { emotion, money, trend, sector, hotspot, position }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    comment: comments.join('；') + '。', // 调用这行代码对应的处理能力，推进当前业务流程。
  };
};
