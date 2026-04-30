/*
 * 文件说明：sectorData模拟数据。
 * 作用：用于本地开发或接口缺失时提供前端页面可展示的占位业务数据。
 */

import type { Stock } from '../types/stock'; // 导入 ../types/stock，让本文件能调用对应的函数、类型或组件。
import { STOCK_DB } from './stockData'; // 导入 ./stockData，让本文件能调用对应的函数、类型或组件。

export interface SectorCatalyst {  // 定义 SectorCatalyst 接口，说明对象应该具备哪些字段。
  sector: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  catalyst: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  logic: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sustainability: 'high' | 'medium' | 'low'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface SectorCapitalFlowData {  // 定义 SectorCapitalFlowData 接口，说明对象应该具备哪些字段。
  sector: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  mainForce: { buy: number; sell: number }; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  retail: { buy: number; sell: number }; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  institution: { buy: number; sell: number }; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  netInflow: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface SectorStats {  // 定义 SectorStats 接口，说明对象应该具备哪些字段。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  limitUpCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  friedCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  totalSealMoney: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sectorChange: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderName: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderBoard: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  stocks: Stock[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

/** 板块催化因素 Mock */
export const SECTOR_CATALYSTS: SectorCatalyst[] = [  // 定义 SECTOR_CATALYSTS，保存当前模块需要的配置、数据或中间结果。
  { sector: '影视', catalyst: '春节档票房预期创新高，多部电影定档引爆市场热情', logic: '春节档历来是影视板块最强催化，票房预售数据超预期', sustainability: 'medium' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { sector: '纺织', catalyst: '出口数据超预期，纺织服装板块受益人民币贬值', logic: '汇率因素+海外补库存需求共振', sustainability: 'low' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { sector: '白酒', catalyst: '春节消费旺季+业绩扭亏个股刺激板块情绪', logic: '消费复苏逻辑，ST摘帽概念叠加', sustainability: 'medium' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { sector: '特高压', catalyst: '国网年度投资计划超预期，特高压建设进入加速期', logic: '电网投资加大，设备需求确定性强，订单兑现期', sustainability: 'high' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { sector: '装修', catalyst: '地产后周期逻辑发酵，装修建材需求回暖信号明确', logic: '房地产政策放松→竣工交付→装修需求链', sustainability: 'medium' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { sector: 'LED', catalyst: '业绩预告大增，专精特新标的受资金追捧', logic: 'LED芯片价格企稳回升+下游需求恢复', sustainability: 'medium' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { sector: '电气设备', catalyst: '输配电设备出海逻辑+国企改革预期', logic: '海外电网建设需求旺盛，国内设备厂商出口订单增长', sustainability: 'high' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { sector: '电缆', catalyst: '电网设备补涨行情，特高压产业链资金溢出', logic: '特高压→电缆→配电设备传导链', sustainability: 'low' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { sector: '房地产', catalyst: '一线城市地产政策放松预期，北京区域个股领涨', logic: '政策底→市场底→销售复苏逻辑', sustainability: 'medium' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { sector: '光伏设备', catalyst: '光伏设备龙头20CM涨停，行业拐点信号', logic: '产能出清+技术迭代（TOPCon/HJT）', sustainability: 'medium' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { sector: 'CPO', catalyst: '海外AI算力需求持续爆发，光模块订单饱满', logic: 'AI训练+推理→算力中心→光模块→CPO技术路线', sustainability: 'high' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { sector: '零售', catalyst: '消费复苏信号+商业百货板块活跃', logic: '线下消费回暖，百货公司客流恢复', sustainability: 'low' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { sector: '变压器', catalyst: '变压器出口需求旺盛，海外订单持续增长', logic: '全球电网改造+新能源并网→变压器需求', sustainability: 'high' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { sector: '储能', catalyst: '储能政策利好+新能源配储需求提升', logic: '新能源装机量增长→配套储能需求', sustainability: 'medium' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { sector: '建材', catalyst: '高端石材需求回暖，装修建材板块联动', logic: '地产竣工→装修→建材需求链', sustainability: 'low' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
];

/** 生成板块资金流向 Mock */
export const generateSectorCapitalFlow = (sectorName: string, stocks: Stock[]): SectorCapitalFlowData => {  // 定义 generateSectorCapitalFlow 函数或组件，封装这部分 UI 或业务处理。
  const totalAmount = stocks.reduce((a, b) => a + b.amount, 0);  // 定义 totalAmount 函数或组件，封装这部分 UI 或业务处理。
  const seed = sectorName.split('').reduce((a, c) => a + c.charCodeAt(0), 0);  // 定义 seed 函数或组件，封装这部分 UI 或业务处理。
  const mainBuy = Math.round(totalAmount * (0.3 + (seed % 20) / 100));  // 定义 mainBuy，保存当前模块需要的配置、数据或中间结果。
  const mainSell = Math.round(mainBuy * (0.4 + (seed % 30) / 100));  // 定义 mainSell，保存当前模块需要的配置、数据或中间结果。
  const instBuy = Math.round(totalAmount * (0.1 + (seed % 15) / 100));  // 定义 instBuy，保存当前模块需要的配置、数据或中间结果。
  const instSell = Math.round(instBuy * (0.5 + (seed % 25) / 100));  // 定义 instSell，保存当前模块需要的配置、数据或中间结果。
  const retailBuy = Math.round(totalAmount * (0.15 + (seed % 10) / 100));  // 定义 retailBuy，保存当前模块需要的配置、数据或中间结果。
  const retailSell = Math.round(retailBuy * (0.6 + (seed % 20) / 100));  // 定义 retailSell，保存当前模块需要的配置、数据或中间结果。

  return {  // 返回当前函数的处理结果或页面要渲染的结构。
    sector: sectorName, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    mainForce: { buy: mainBuy, sell: mainSell }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    retail: { buy: retailBuy, sell: retailSell }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    institution: { buy: instBuy, sell: instSell }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    netInflow: (mainBuy - mainSell) + (instBuy - instSell) + (retailBuy - retailSell), // 执行当前语句，完成该位置对应的数据处理或流程控制。
  };
};

/** 按 STOCK_DB 聚合板块统计 */
export const computeSectorStats = (stocks: Stock[]): SectorStats[] => {  // 定义 computeSectorStats 函数或组件，封装这部分 UI 或业务处理。
  const map = new Map<string, Stock[]>();  // 定义 map，保存当前模块需要的配置、数据或中间结果。
  stocks.forEach((s) => { // 遍历集合中的每一项，逐条完成后续处理。
    const concept = s.concepts[0];  // 定义 concept，保存当前模块需要的配置、数据或中间结果。
    if (concept) {  // 判断 (concept) ，决定是否进入这个处理分支。
      if (!map.has(concept)) map.set(concept, []);  // 判断 (!map.has(concept)) map.set(concept, []);，决定是否进入这个处理分支。
      map.get(concept)!.push(s); // 调用这行代码对应的处理能力，推进当前业务流程。
    }
  });

  return Array.from(map.entries())  // 返回当前函数的处理结果或页面要渲染的结构。
    .map(([name, list]) => {  // 遍历列表数据，把每个元素转换成新数据或页面节点。
      const sorted = list.sort((a, b) => a.sealTime.localeCompare(b.sealTime));  // 定义 sorted 函数或组件，封装这部分 UI 或业务处理。
      const leader = sorted[0];  // 定义 leader，保存当前模块需要的配置、数据或中间结果。
      const seed = name.split('').reduce((a, c) => a + c.charCodeAt(0), 0);  // 定义 seed 函数或组件，封装这部分 UI 或业务处理。
      return {  // 返回当前函数的处理结果或页面要渲染的结构。
        name, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        limitUpCount: list.length, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        friedCount: list.filter((s) => s.openCount >= 3).length,  // 按条件筛选数组，只留下符合页面或业务需要的数据。
        totalSealMoney: list.reduce((a, b) => a + b.sealMoney, 0),  // 把数组内多条数据汇总成一个统计结果。
        sectorChange: `+${(1 + (seed % 50) / 10).toFixed(1)}%`, // 调用这行代码对应的处理能力，推进当前业务流程。
        leaderName: leader.name, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        leaderBoard: leader.board, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        stocks: sorted, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      };
    })
    .sort((a, b) => b.limitUpCount - a.limitUpCount);  // 对数组排序，决定数据展示或计算的先后顺序。
};
