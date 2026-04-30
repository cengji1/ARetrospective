/*
 * 文件说明：题材基因工具。
 * 作用：提供可复用的纯函数工具，支撑前端格式化、计算、导出和业务判断。
 */

import type { Stock } from '../types/stock'; // 导入 ../types/stock，让本文件能调用对应的函数、类型或组件。

/**
 * 涨停基因标签
 */
export interface StockGene {  // 定义 StockGene 接口，说明对象应该具备哪些字段。
  priceRange: '5元以下' | '5-10元' | '10-30元' | '30元以上'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  capRange: '20亿以下' | '20-50亿' | '50-100亿' | '100亿以上'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  isSubNew: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  isStateOwned: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  boardType: '首板' | '2连板' | '3连板' | '高标(4+)'; // 调用这行代码对应的处理能力，推进当前业务流程。
  limitType: '10CM' | '20CM'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

/**
 * 为个股生成基因标签
 */
export const analyzeGene = (stock: Stock): StockGene => {  // 定义 analyzeGene 函数或组件，封装这部分 UI 或业务处理。
  const price = parseFloat(stock.price);  // 定义 price，保存当前模块需要的配置、数据或中间结果。
  const capYi = stock.floatVal / 100000000;  // 定义 capYi，保存当前模块需要的配置、数据或中间结果。

  // 价格区间
  const priceRange: StockGene['priceRange'] =  // 定义 priceRange，保存当前模块需要的配置、数据或中间结果。
    price < 5 ? '5元以下' : price < 10 ? '5-10元' : price < 30 ? '10-30元' : '30元以上'; // 执行当前语句，完成该位置对应的数据处理或流程控制。

  // 市值区间
  const capRange: StockGene['capRange'] =  // 定义 capRange，保存当前模块需要的配置、数据或中间结果。
    capYi < 20 ? '20亿以下' : capYi < 50 ? '20-50亿' : capYi < 100 ? '50-100亿' : '100亿以上'; // 执行当前语句，完成该位置对应的数据处理或流程控制。

  // 次新股判断：代码以 30/68 开头且市值小
  const isSubNew =  // 定义 isSubNew，保存当前模块需要的配置、数据或中间结果。
    (stock.code.startsWith('30') || stock.code.startsWith('68')) && capYi < 50; // 调用这行代码对应的处理能力，推进当前业务流程。

  // 国企判断：简单规则 - 60 开头且名称含关键字
  const stateKeywords = ['发展', '建设', '控股', '股份', '百货', '科技'];  // 定义 stateKeywords，保存当前模块需要的配置、数据或中间结果。
  const isStateOwned =  // 定义 isStateOwned，保存当前模块需要的配置、数据或中间结果。
    stock.code.startsWith('6') && // 调用这行代码对应的处理能力，推进当前业务流程。
    stateKeywords.some((k) => stock.name.includes(k)); // 调用这行代码对应的处理能力，推进当前业务流程。

  // 连板类型
  const boardType: StockGene['boardType'] =  // 定义 boardType，保存当前模块需要的配置、数据或中间结果。
    stock.board >= 4 ? '高标(4+)' : stock.board === 3 ? '3连板' : stock.board === 2 ? '2连板' : '首板'; // 调用这行代码对应的处理能力，推进当前业务流程。

  // 涨停类型
  const limitType: StockGene['limitType'] = stock.limitPct > 15 ? '20CM' : '10CM';  // 定义 limitType，保存当前模块需要的配置、数据或中间结果。

  return { priceRange, capRange, isSubNew, isStateOwned, boardType, limitType };  // 返回当前函数的处理结果或页面要渲染的结构。
};

/**
 * 批量分析并统计各维度分布
 */
export interface GeneDistribution {  // 定义 GeneDistribution 接口，说明对象应该具备哪些字段。
  priceRanges: Record<string, number>;  // 渲染 <string> 元素或组件，组成当前页面的一部分界面。
  capRanges: Record<string, number>;  // 渲染 <string> 元素或组件，组成当前页面的一部分界面。
  boardTypes: Record<string, number>;  // 渲染 <string> 元素或组件，组成当前页面的一部分界面。
  limitTypes: Record<string, number>;  // 渲染 <string> 元素或组件，组成当前页面的一部分界面。
  subNewCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  stateOwnedCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  total: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export const analyzeDistribution = (stocks: Stock[]): GeneDistribution => {  // 定义 analyzeDistribution 函数或组件，封装这部分 UI 或业务处理。
  const dist: GeneDistribution = {  // 定义 dist，保存当前模块需要的配置、数据或中间结果。
    priceRanges: {}, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    capRanges: {}, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    boardTypes: {}, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    limitTypes: {}, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    subNewCount: 0, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    stateOwnedCount: 0, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    total: stocks.length, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  };

  stocks.forEach((s) => { // 遍历集合中的每一项，逐条完成后续处理。
    const gene = analyzeGene(s);  // 定义 gene，保存当前模块需要的配置、数据或中间结果。
    dist.priceRanges[gene.priceRange] = (dist.priceRanges[gene.priceRange] || 0) + 1; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    dist.capRanges[gene.capRange] = (dist.capRanges[gene.capRange] || 0) + 1; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    dist.boardTypes[gene.boardType] = (dist.boardTypes[gene.boardType] || 0) + 1; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    dist.limitTypes[gene.limitType] = (dist.limitTypes[gene.limitType] || 0) + 1; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    if (gene.isSubNew) dist.subNewCount++;  // 判断 (gene.isSubNew) dist.subNewCount++;，决定是否进入这个处理分支。
    if (gene.isStateOwned) dist.stateOwnedCount++;  // 判断 (gene.isStateOwned) dist.stateOwnedCount++;，决定是否进入这个处理分支。
  });

  return dist;  // 返回当前函数的处理结果或页面要渲染的结构。
};
