/*
 * 文件说明：格式化工具。
 * 作用：提供可复用的纯函数工具，支撑前端格式化、计算、导出和业务判断。
 */

export const formatMoney = (value: number): string => {  // 定义 formatMoney 函数或组件，封装这部分 UI 或业务处理。
  if (!Number.isFinite(value)) {  // 判断 (!Number.isFinite(value)) ，决定是否进入这个处理分支。
    return '--';  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  if (value >= 100000000) {  // 判断 (value >= 100000000) ，决定是否进入这个处理分支。
    return `${(value / 100000000).toFixed(2)}亿`;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  if (value >= 10000) {  // 判断 (value >= 10000) ，决定是否进入这个处理分支。
    return `${(value / 10000).toFixed(0)}万`;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return String(Math.round(value));  // 返回当前函数的处理结果或页面要渲染的结构。
};

export const getStockMarket = (code: string): string => {  // 定义 getStockMarket 函数或组件，封装这部分 UI 或业务处理。
  if (code.startsWith('8') || code.startsWith('4')) {  // 判断 (code.startsWith('8') || code.startsWith('4')) ，决定是否进入这个处理分支。
    return 'bj';  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return code.startsWith('6') ? 'sh' : 'sz';  // 返回当前函数的处理结果或页面要渲染的结构。
};
