/*
 * 文件说明：图表快照接口服务。
 * 作用：封装前端到后端 API 的请求方法，统一处理该业务模块的数据读写。
 */

export type StockChartType = 'min' | 'daily';  // 定义 StockChartType 类型，约束这类数据的字段结构。

function buildChartUrl(path: string, params: Record<string, string>): string {  // 定义 buildChartUrl 函数，把这段可复用处理逻辑集中封装。
  const base = import.meta.env.VITE_API_BASE || '';  // 定义 base，保存当前模块需要的配置、数据或中间结果。
  const url = new URL(path, base || window.location.origin);  // 定义 url，保存当前模块需要的配置、数据或中间结果。
  Object.entries(params).forEach(([key, value]) => { // 遍历集合中的每一项，逐条完成后续处理。
    if (value) {  // 判断 (value) ，决定是否进入这个处理分支。
      url.searchParams.set(key, value); // 调用这行代码对应的处理能力，推进当前业务流程。
    }
  });
  return url.toString();  // 返回当前函数的处理结果或页面要渲染的结构。
}

export function buildStockChartUrl(  // 定义 buildStockChartUrl 函数，把这段可复用处理逻辑集中封装。
  code: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  date: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  type: StockChartType, // 执行当前语句，完成该位置对应的数据处理或流程控制。
): string { // 执行当前语句，完成该位置对应的数据处理或流程控制。
  return buildChartUrl(`/api/charts/stock/${type}`, { code, date });  // 返回当前函数的处理结果或页面要渲染的结构。
}
