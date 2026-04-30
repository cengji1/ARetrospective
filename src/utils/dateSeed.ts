/*
 * 文件说明：日期种子工具。
 * 作用：提供可复用的纯函数工具，支撑前端格式化、计算、导出和业务判断。
 */

/**
 * 统一种子函数：基于日期字符串生成确定性伪随机数
 * 同一日期每次调用结果一致
 */
export const dateSeed = (dateStr: string): number =>  // 定义 dateSeed 函数或组件，封装这部分 UI 或业务处理。
  dateStr.split('').reduce((acc, ch) => acc + ch.charCodeAt(0), 0);  // 把数组内多条数据汇总成一个统计结果。

/** 基于种子生成 [min, max) 范围内的确定性整数 */
export const seededInt = (seed: number, min: number, max: number, offset = 0): number => {  // 定义 seededInt 函数或组件，封装这部分 UI 或业务处理。
  const s = ((seed + offset) * 9301 + 49297) % 233280;  // 定义 s，保存当前模块需要的配置、数据或中间结果。
  return min + Math.floor((s / 233280) * (max - min));  // 返回当前函数的处理结果或页面要渲染的结构。
};

/** 基于种子生成 [min, max) 范围内的确定性浮点数 */
export const seededFloat = (seed: number, min: number, max: number, offset = 0): number => {  // 定义 seededFloat 函数或组件，封装这部分 UI 或业务处理。
  const s = ((seed + offset) * 9301 + 49297) % 233280;  // 定义 s，保存当前模块需要的配置、数据或中间结果。
  return min + (s / 233280) * (max - min);  // 返回当前函数的处理结果或页面要渲染的结构。
};

/** 生成某日的情绪分（与日期关联的伪随机） */
export const generateDayScore = (dateStr: string): number => {  // 定义 generateDayScore 函数或组件，封装这部分 UI 或业务处理。
  const seed = dateSeed(dateStr);  // 定义 seed，保存当前模块需要的配置、数据或中间结果。
  return seededInt(seed, 25, 95, 42);  // 返回当前函数的处理结果或页面要渲染的结构。
};
