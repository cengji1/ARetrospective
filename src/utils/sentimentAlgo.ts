/*
 * 文件说明：情绪算法工具。
 * 作用：提供可复用的纯函数工具，支撑前端格式化、计算、导出和业务判断。
 */

/**
 * 情绪周期定位引擎 v2
 * 基于近 N 日趋势进行阶段判定，含置信度
 */

import type { SentimentHistoryItem } from '../mocks/sentimentHistory'; // 导入 ../mocks/sentimentHistory，让本文件能调用对应的函数、类型或组件。

export type CyclePhase = 'freezing' | 'chaos' | 'brewing' | 'consensus' | 'climax' | 'ebb';  // 定义 CyclePhase 类型，约束这类数据的字段结构。

export interface CycleResult {  // 定义 CycleResult 接口，说明对象应该具备哪些字段。
  phase: CyclePhase; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  label: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  description: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  suggestion: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  color: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  confidence: number; // 0~100
}

const PHASE_META: Record<CyclePhase, Omit<CycleResult, 'confidence'>> = {  // 定义 PHASE_META，保存当前模块需要的配置、数据或中间结果。
  freezing: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    phase: 'freezing', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    label: '冰点期', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    description: '市场极度低迷，连板高度塌陷，亏钱效应弥漫。情绪已达冰点，但机会往往孕育于绝望之中。', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    suggestion: '空仓观望，耐心等待转折信号（如龙头首板放量涨停）', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    color: '#6b7280', // 执行当前语句，完成该位置对应的数据处理或流程控制。
  },
  chaos: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    phase: 'chaos', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    label: '混沌期', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    description: '市场方向不明，题材轮动散乱，赚钱效应和亏钱效应交替出现。', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    suggestion: '极小仓试错，只做确定性最高的辨识度龙头', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    color: '#8b5cf6', // 执行当前语句，完成该位置对应的数据处理或流程控制。
  },
  brewing: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    phase: 'brewing', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    label: '发酵期', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    description: '主线初现端倪，核心个股开始晋级，情绪从低位逐步回升。分歧中蕴含机会。', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    suggestion: '弱转强低吸龙头首阴，关注晋级确认信号', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    color: '#22c55e', // 执行当前语句，完成该位置对应的数据处理或流程控制。
  },
  consensus: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    phase: 'consensus', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    label: '一致期', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    description: '市场形成一致预期，主线明确，赚钱效应扩散，连板高度不断刷新。', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    suggestion: '排板打板顺势加仓，重点关注主线龙头', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    color: '#3b82f6', // 执行当前语句，完成该位置对应的数据处理或流程控制。
  },
  climax: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    phase: 'climax', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    label: '高潮期', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    description: '情绪极度亢奋，涨停遍地开花。高潮之后必有分化，物极必反。', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    suggestion: '持股兑现利润，不追高接力，警惕次日分歧', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    color: '#ef4444', // 执行当前语句，完成该位置对应的数据处理或流程控制。
  },
  ebb: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    phase: 'ebb', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    label: '退潮期', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    description: '高位股集体崩塌，昨日涨停今日大面，亏钱效应急剧扩大。', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    suggestion: '果断清仓离场，严格止损，等待冰点后的新周期', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    color: '#f97316', // 执行当前语句，完成该位置对应的数据处理或流程控制。
  },
};

/**
 * 基于近 N 日情绪历史判定周期阶段
 */
export const detectCyclePhase = (history: SentimentHistoryItem[]): CycleResult => {  // 定义 detectCyclePhase 函数或组件，封装这部分 UI 或业务处理。
  if (history.length < 3) {  // 判断 (history.length < 3) ，决定是否进入这个处理分支。
    return { ...PHASE_META.chaos, confidence: 30 };  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  const recent3 = history.slice(-3);  // 定义 recent3，保存当前模块需要的配置、数据或中间结果。
  const recent5 = history.slice(-5);  // 定义 recent5，保存当前模块需要的配置、数据或中间结果。
  const latest = history[history.length - 1];  // 定义 latest，保存当前模块需要的配置、数据或中间结果。
  const prev = history[history.length - 2];  // 定义 prev，保存当前模块需要的配置、数据或中间结果。

  // 趋势方向：最近 3 日
  const trend3 = recent3[2].score - recent3[0].score;  // 定义 trend3，保存当前模块需要的配置、数据或中间结果。
  // 最近 3 日平均分
  const avg3 = recent3.reduce((a, b) => a + b.score, 0) / 3;  // 定义 avg3 函数或组件，封装这部分 UI 或业务处理。
  // 最近 5 日平均分
  const avg5 = recent5.reduce((a, b) => a + b.score, 0) / recent5.length;  // 定义 avg5 函数或组件，封装这部分 UI 或业务处理。
  // 是否连续上升/下降
  const allRising3 = recent3.every((_, i) => i === 0 || recent3[i].score >= recent3[i - 1].score);  // 定义 allRising3 函数或组件，封装这部分 UI 或业务处理。
  const allFalling3 = recent3.every((_, i) => i === 0 || recent3[i].score <= recent3[i - 1].score);  // 定义 allFalling3 函数或组件，封装这部分 UI 或业务处理。

  let phase: CyclePhase;  // 定义可变变量 phase，后续逻辑会根据情况更新它。
  let confidence: number;  // 定义可变变量 confidence，后续逻辑会根据情况更新它。

  // 冰点：连续低分
  if (avg3 < 30 && latest.score < 35) {  // 判断 (avg3 < 30 && latest.score < 35) ，决定是否进入这个处理分支。
    phase = 'freezing';  // 定义 phase，保存当前模块需要的配置、数据或中间结果。
    confidence = latest.score < 25 ? 90 : 70;  // 定义 confidence，保存当前模块需要的配置、数据或中间结果。
  }
  // 退潮：高位连跌
  else if (allFalling3 && trend3 < -15 && prev.score > 60) {  // 处理上一个条件不成立时的备用逻辑。
    phase = 'ebb';  // 定义 phase，保存当前模块需要的配置、数据或中间结果。
    confidence = Math.min(95, Math.abs(trend3) * 3);  // 定义 confidence，保存当前模块需要的配置、数据或中间结果。
  }
  // 高潮：高分且炸板率低
  else if (latest.score > 80 && latest.friedRate < 20) {  // 处理上一个条件不成立时的备用逻辑。
    phase = 'climax';  // 定义 phase，保存当前模块需要的配置、数据或中间结果。
    confidence = latest.score > 85 ? 90 : 75;  // 定义 confidence，保存当前模块需要的配置、数据或中间结果。
  }
  // 一致：连续上升且高于60
  else if (allRising3 && avg3 > 60 && latest.score > 65) {  // 处理上一个条件不成立时的备用逻辑。
    phase = 'consensus';  // 定义 phase，保存当前模块需要的配置、数据或中间结果。
    confidence = allRising3 ? 85 : 65;  // 定义 confidence，保存当前模块需要的配置、数据或中间结果。
  }
  // 发酵：从低位上升
  else if (trend3 > 10 && avg5 < 60 && latest.score > prev.score) {  // 处理上一个条件不成立时的备用逻辑。
    phase = 'brewing';  // 定义 phase，保存当前模块需要的配置、数据或中间结果。
    confidence = trend3 > 20 ? 80 : 60;  // 定义 confidence，保存当前模块需要的配置、数据或中间结果。
  }
  // 混沌：其他
  else {  // 处理上一个条件不成立时的备用逻辑。
    phase = 'chaos';  // 定义 phase，保存当前模块需要的配置、数据或中间结果。
    confidence = Math.abs(trend3) < 5 ? 70 : 50;  // 定义 confidence，保存当前模块需要的配置、数据或中间结果。
  }

  return { ...PHASE_META[phase], confidence };  // 返回当前函数的处理结果或页面要渲染的结构。
};

/** 兼容旧版：单点判定（用于无历史数据场景） */
export const detectCycleFromScore = (  // 定义 detectCycleFromScore，保存当前模块需要的配置、数据或中间结果。
  score: number, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  ladderHeight: number, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  friedRate: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
): CycleResult => { // 执行当前语句，完成该位置对应的数据处理或流程控制。
  const friedNum = parseFloat(friedRate) || 0;  // 定义 friedNum，保存当前模块需要的配置、数据或中间结果。

  let phase: CyclePhase;  // 定义可变变量 phase，后续逻辑会根据情况更新它。
  let confidence: number;  // 定义可变变量 confidence，后续逻辑会根据情况更新它。

  if (score < 30) { phase = 'freezing'; confidence = 80; }  // 判断 (score < 30) { phase = 'freezing'; confidence = 80; }，决定是否进入这个处理分支。
  else if (score < 50 && ladderHeight <= 2 && friedNum > 30) { phase = 'ebb'; confidence = 65; }  // 处理上一个条件不成立时的备用逻辑。
  else if (score < 50) { phase = 'chaos'; confidence = 60; }  // 处理上一个条件不成立时的备用逻辑。
  else if (score < 65) { phase = 'brewing'; confidence = 55; }  // 处理上一个条件不成立时的备用逻辑。
  else if (score < 80) { phase = 'consensus'; confidence = 70; }  // 处理上一个条件不成立时的备用逻辑。
  else if (friedNum > 25) { phase = 'ebb'; confidence = 60; }  // 处理上一个条件不成立时的备用逻辑。
  else { phase = 'climax'; confidence = 75; }  // 处理上一个条件不成立时的备用逻辑。

  return { ...PHASE_META[phase], confidence };  // 返回当前函数的处理结果或页面要渲染的结构。
};
