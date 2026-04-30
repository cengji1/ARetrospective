/*
 * 文件说明：涨停类型工具。
 * 作用：提供可复用的纯函数工具，支撑前端格式化、计算、导出和业务判断。
 */

import type { Stock } from '../types/stock'; // 导入 ../types/stock，让本文件能调用对应的函数、类型或组件。

export type LimitType = 'lanban' | 'yizi' | 'weipan' | 'Tzi' | 'miaola' | 'huanshou';  // 定义 LimitType 类型，约束这类数据的字段结构。

export interface LimitTypeResult {  // 定义 LimitTypeResult 接口，说明对象应该具备哪些字段。
  type: LimitType; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  label: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  color: string; // Tailwind class
  desc: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

const TYPES: Record<LimitType, Omit<LimitTypeResult, 'type'>> = {  // 定义 TYPES，保存当前模块需要的配置、数据或中间结果。
  lanban: { label: '烂板', color: 'bg-[#7a5d45]', desc: '炸板次数较多，分歧较大' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  yizi: { label: '一字', color: 'bg-[#7446bf]', desc: '竞价或开盘即封，全天未开板' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  weipan: { label: '尾盘', color: 'bg-[#9a6a10]', desc: '尾盘才封住，次日不确定性偏高' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  Tzi: { label: 'T字', color: 'bg-[#2f5f99]', desc: '早盘触板后开板回封，形态近似 T 字' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  miaola: { label: '秒拉', color: 'bg-[#b55a1f]', desc: '开盘后短时间快速封板' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  huanshou: { label: '换手', color: 'bg-[#9a3028]', desc: '经历换手后封板，承接相对充分' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
};

// 阈值统一放在这里，便于后续继续调参。
const OPEN_AUCTION_END = 9 * 3600 + 30 * 60 + 30; // 09:30:30
const MORNING_T_BOARD_END = 11 * 3600; // 11:00:00
const TAIL_BOARD_START = 14 * 3600 + 30 * 60; // 14:30:00
const MIAOLA_WINDOW_END = 10 * 3600; // 10:00:00
const MIAOLA_MAX_SPAN = 2 * 60; // 2 分钟内回封

/** 支持 HH:MM 或 HH:MM:SS */
const toSeconds = (timeStr: string): number | null => {  // 定义 toSeconds 函数或组件，封装这部分 UI 或业务处理。
  if (!timeStr) return null;  // 判断 (!timeStr) return null;，决定是否进入这个处理分支。
  const parts = String(timeStr).trim().split(':').map((v) => Number(v));  // 定义 parts 函数或组件，封装这部分 UI 或业务处理。
  if (parts.length < 2 || parts.some((v) => Number.isNaN(v))) return null;  // 判断 (parts.length < 2 || parts.some((v) => Number.isNaN(v))) return null;，决定是否进入这个处理分支。
  const [h, m, s = 0] = parts; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  return h * 3600 + m * 60 + s;  // 返回当前函数的处理结果或页面要渲染的结构。
};

/**
 * 涨停类型识别（按优先级）
 *
 * 主要修正：
 * 1. 旧规则把大量“午后同分钟封板”的票误判成秒拉；
 * 2. 旧规则把“09:30 首封但午后才回封”的票误判成 T 字板。
 */
export const classifyLimitType = (stock: Stock): LimitTypeResult => {  // 定义 classifyLimitType 函数或组件，封装这部分 UI 或业务处理。
  const firstSec = toSeconds(stock.firstTime);  // 定义 firstSec，保存当前模块需要的配置、数据或中间结果。
  const sealSec = toSeconds(stock.sealTime);  // 定义 sealSec，保存当前模块需要的配置、数据或中间结果。
  const openCount = Number(stock.openCount || 0);  // 定义 openCount，保存当前模块需要的配置、数据或中间结果。
  const turnover = Number(stock.turnover || 0);  // 定义 turnover，保存当前模块需要的配置、数据或中间结果。

  // 1) 烂板：炸板次数高优先。
  if (openCount >= 5) return { type: 'lanban', ...TYPES.lanban };  // 判断 (openCount >= 5) return { type: 'lanban', ...TYPES.lanban };，决定是否进入这个处理分支。

  // 2) 一字板：开盘阶段即封死 + 全天未开板 + 低换手。
  if (  // 判断 (，决定是否进入这个处理分支。
    openCount === 0 &&  // 定义 openCount，保存当前模块需要的配置、数据或中间结果。
    turnover <= 5 && // 执行当前语句，完成该位置对应的数据处理或流程控制。
    firstSec !== null && // 执行当前语句，完成该位置对应的数据处理或流程控制。
    sealSec !== null && // 执行当前语句，完成该位置对应的数据处理或流程控制。
    firstSec <= OPEN_AUCTION_END && // 执行当前语句，完成该位置对应的数据处理或流程控制。
    sealSec <= OPEN_AUCTION_END // 执行当前语句，完成该位置对应的数据处理或流程控制。
  ) { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    return { type: 'yizi', ...TYPES.yizi };  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  // 3) 尾盘板：最终封板时间在 14:30 之后。
  if (sealSec !== null && sealSec >= TAIL_BOARD_START) {  // 判断 (sealSec !== null && sealSec >= TAIL_BOARD_START) ，决定是否进入这个处理分支。
    return { type: 'weipan', ...TYPES.weipan };  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  // 4) T 字板：开盘阶段首封，且上午完成回封（避免把午后回封误判为 T）。
  if (  // 判断 (，决定是否进入这个处理分支。
    firstSec !== null && // 执行当前语句，完成该位置对应的数据处理或流程控制。
    sealSec !== null && // 执行当前语句，完成该位置对应的数据处理或流程控制。
    firstSec <= OPEN_AUCTION_END && // 执行当前语句，完成该位置对应的数据处理或流程控制。
    openCount >= 1 && // 执行当前语句，完成该位置对应的数据处理或流程控制。
    openCount <= 4 && // 执行当前语句，完成该位置对应的数据处理或流程控制。
    sealSec <= MORNING_T_BOARD_END // 执行当前语句，完成该位置对应的数据处理或流程控制。
  ) { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    return { type: 'Tzi', ...TYPES.Tzi };  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  // 5) 秒拉板：开盘后到 10:00 前，2 分钟内快速封板且未开板。
  if (  // 判断 (，决定是否进入这个处理分支。
    firstSec !== null && // 执行当前语句，完成该位置对应的数据处理或流程控制。
    sealSec !== null && // 执行当前语句，完成该位置对应的数据处理或流程控制。
    openCount === 0 &&  // 定义 openCount，保存当前模块需要的配置、数据或中间结果。
    firstSec > OPEN_AUCTION_END && // 执行当前语句，完成该位置对应的数据处理或流程控制。
    firstSec <= MIAOLA_WINDOW_END && // 执行当前语句，完成该位置对应的数据处理或流程控制。
    (sealSec - firstSec) <= MIAOLA_MAX_SPAN // 执行当前语句，完成该位置对应的数据处理或流程控制。
  ) { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    return { type: 'miaola', ...TYPES.miaola };  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  // 6) 其余归为换手板。
  return { type: 'huanshou', ...TYPES.huanshou };  // 返回当前函数的处理结果或页面要渲染的结构。
};

