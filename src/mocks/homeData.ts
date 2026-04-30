/*
 * 文件说明：homeData模拟数据。
 * 作用：用于本地开发或接口缺失时提供前端页面可展示的占位业务数据。
 */

import type { // 开始从 ../types/stock 批量导入成员，下面每一行都是本文件要直接使用的函数、类型或常量。
  HomeMarket, // 导入 HomeMarket，供当前文件在业务逻辑或界面渲染中直接引用。
  LadderTier, // 导入 LadderTier，供当前文件在业务逻辑或界面渲染中直接引用。
  SectorHeatmap, // 导入 SectorHeatmap，供当前文件在业务逻辑或界面渲染中直接引用。
  NewsItem, // 导入 NewsItem，供当前文件在业务逻辑或界面渲染中直接引用。
} from '../types/stock'; // 完成从 ../types/stock 的多成员导入。

export const HOME_MARKET: HomeMarket = {  // 定义 HOME_MARKET，保存当前模块需要的配置、数据或中间结果。
  indices: [ // 执行当前语句，完成该位置对应的数据处理或流程控制。
    { name: '上证指数', value: '2865.90', change: '+1.25%', amount: '4500亿', status: 'up' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    { name: '深证成指', value: '8845.32', change: '+2.10%', amount: '5600亿', status: 'up' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    { name: '创业板指', value: '1755.00', change: '+2.55%', amount: '2300亿', status: 'up' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    { name: '北向资金', value: '+85.4亿', change: '流入', amount: '', status: 'up' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  ],
  sentiment: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    score: 82, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    temperature: '过热', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    limitUpCount: 69, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    limitDownCount: 2, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    friedRate: '18%', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    yesterdayPremium: '+3.5%', // 执行当前语句，完成该位置对应的数据处理或流程控制。
  },
  distribution: { up: 3800, down: 1200, flat: 150 }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
};

export const HOME_LADDER: LadderTier[] = [  // 定义 HOME_LADDER，保存当前模块需要的配置、数据或中间结果。
  { board: 5, stocks: [{ code: '603103', name: '横店影视', concept: '影视传媒' }] }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { board: 4, stocks: [{ code: '603172', name: '万丰股份', concept: '纺织' }, { code: '000995', name: '皇台酒业', concept: '白酒' }] }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { board: 3, stocks: [{ code: '603618', name: '杭电股份', concept: '特高压' }, { code: '002830', name: '名雕股份', concept: '装修' }, { code: '002XXX', name: '模拟数据', concept: '数据' }] }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { board: 2, stocks: [{ code: '301362', name: '民爆光电', concept: 'LED' }, { code: '000533', name: '顺钠股份', concept: '电网' }, { code: '002471', name: '中超控股', concept: '特高压' }, { code: '600785', name: '新华百货', concept: '零售' }, { code: '002112', name: '三变科技', concept: '变压器' }] }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
];

export const HOME_SECTOR_HEATMAP: SectorHeatmap[] = [  // 定义 HOME_SECTOR_HEATMAP，保存当前模块需要的配置、数据或中间结果。
  { name: 'CPO概念', change: '+5.4%', flow: '15.2亿', strength: 95 }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { name: 'PEEK材料', change: '+4.2%', flow: '8.5亿', strength: 88 }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { name: 'Sora概念', change: '+3.8%', flow: '22.1亿', strength: 82 }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { name: '减肥药', change: '-1.2%', flow: '-5.4亿', strength: 30 }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { name: '房地产', change: '+0.5%', flow: '-2.1亿', strength: 45 }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { name: '银行', change: '+0.2%', flow: '1.2亿', strength: 50 }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
];

export const NEWS_FEED: NewsItem[] = [  // 定义 NEWS_FEED，保存当前模块需要的配置、数据或中间结果。
  { time: '14:35', title: '【盘中异动】CPO板块持续走高，中际旭创创历史新高', type: 'red' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { time: '14:10', title: '北向资金净流入超80亿元', type: 'red' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { time: '13:45', title: '部分高位股出现筹码松动，注意炸板风险', type: 'warn' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { time: '11:30', title: '午间休盘：三大指数集体大涨，成交额突破6000亿', type: 'normal' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  { time: '10:15', title: '半导体板块探底回升', type: 'normal' }, // 执行当前语句，完成该位置对应的数据处理或流程控制。
];
