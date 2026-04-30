/*
 * 文件说明：我的复盘类型定义文件。
 * 作用：集中声明前端业务数据结构，给页面、组件和接口服务提供类型约束。
 */

export interface TradeRecord {  // 定义 TradeRecord 接口，说明对象应该具备哪些字段。
  id: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  date: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  type: 'buy' | 'sell'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  code: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  price: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  quantity: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  reason: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  pnl?: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  createdAt: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface WatchPlan {  // 定义 WatchPlan 接口，说明对象应该具备哪些字段。
  id: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  code: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  currentBoard: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  reason: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  strategy: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  date: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  createdAt: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}
