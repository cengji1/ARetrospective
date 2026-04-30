/*
 * 文件说明：日期工具。
 * 作用：提供可复用的纯函数工具，支撑前端格式化、计算、导出和业务判断。
 */

/**
 * 日期工具：使用本地时区，避免 toISOString 带来的跨天偏移
 */

export function formatLocalDate(date: Date = new Date()): string {  // 定义 formatLocalDate 函数，把这段可复用处理逻辑集中封装。
  const y = date.getFullYear();  // 定义 y，保存当前模块需要的配置、数据或中间结果。
  const m = String(date.getMonth() + 1).padStart(2, '0');  // 定义 m，保存当前模块需要的配置、数据或中间结果。
  const d = String(date.getDate()).padStart(2, '0');  // 定义 d，保存当前模块需要的配置、数据或中间结果。
  return `${y}-${m}-${d}`;  // 返回当前函数的处理结果或页面要渲染的结构。
}

export function addLocalDays(dateStr: string, delta: number): string {  // 定义 addLocalDays 函数，把这段可复用处理逻辑集中封装。
  const [year, month, day] = dateStr.split('-').map((part) => Number(part));  // 遍历列表数据，把每个元素转换成新数据或页面节点。
  const next = new Date(year, (month || 1) - 1, day || 1);  // 定义 next，保存当前模块需要的配置、数据或中间结果。
  next.setDate(next.getDate() + delta); // 调用这行代码对应的处理能力，推进当前业务流程。
  return formatLocalDate(next);  // 返回当前函数的处理结果或页面要渲染的结构。
}
