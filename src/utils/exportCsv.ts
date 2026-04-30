/*
 * 文件说明：CSV 导出工具。
 * 作用：提供可复用的纯函数工具，支撑前端格式化、计算、导出和业务判断。
 */

/**
 * 纯前端 CSV 导出（UTF-8 BOM，Excel 兼容中文）
 */
const escapeField = (val: string): string => {  // 定义 escapeField 函数或组件，封装这部分 UI 或业务处理。
  // 包含逗号、换行或双引号的字段用双引号包裹
  if (val.includes(',') || val.includes('\n') || val.includes('"')) {  // 判断 (val.includes(',') || val.includes('\n') || val.includes('"')) ，决定是否进入这个处理分支。
    return `"${val.replace(/"/g, '""')}"`;  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return `"${val}"`;  // 返回当前函数的处理结果或页面要渲染的结构。
};

export function exportToCsv(  // 定义 exportToCsv 函数，把这段可复用处理逻辑集中封装。
  filename: string, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  headers: string[], // 执行当前语句，完成该位置对应的数据处理或流程控制。
  rows: string[][], // 执行当前语句，完成该位置对应的数据处理或流程控制。
): void { // 执行当前语句，完成该位置对应的数据处理或流程控制。
  const BOM = '\uFEFF';  // 定义 BOM，保存当前模块需要的配置、数据或中间结果。
  const headerLine = headers.map(escapeField).join(',');  // 定义 headerLine，保存当前模块需要的配置、数据或中间结果。
  const dataLines = rows.map((r) => r.map(escapeField).join(','));  // 定义 dataLines 函数或组件，封装这部分 UI 或业务处理。
  const csv = BOM + [headerLine, ...dataLines].join('\n');  // 定义 csv，保存当前模块需要的配置、数据或中间结果。

  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' });  // 定义 blob，保存当前模块需要的配置、数据或中间结果。
  const url = URL.createObjectURL(blob);  // 定义 url，保存当前模块需要的配置、数据或中间结果。
  const a = document.createElement('a');  // 定义 a，保存当前模块需要的配置、数据或中间结果。
  a.href = url; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  a.download = filename; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  document.body.appendChild(a); // 调用这行代码对应的处理能力，推进当前业务流程。
  a.click(); // 调用这行代码对应的处理能力，推进当前业务流程。
  document.body.removeChild(a); // 调用这行代码对应的处理能力，推进当前业务流程。
  URL.revokeObjectURL(url); // 调用这行代码对应的处理能力，推进当前业务流程。
}
