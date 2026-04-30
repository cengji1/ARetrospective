/*
 * 文件说明：报告生成工具。
 * 作用：提供可复用的纯函数工具，支撑前端格式化、计算、导出和业务判断。
 */

import type { // 开始从 ../types/stock 批量导入成员，下面每一行都是本文件要直接使用的函数、类型或常量。
  FriedStock, // 导入 FriedStock，供当前文件在业务逻辑或界面渲染中直接引用。
  HomeMarket, // 导入 HomeMarket，供当前文件在业务逻辑或界面渲染中直接引用。
  LadderTier, // 导入 LadderTier，供当前文件在业务逻辑或界面渲染中直接引用。
  NewsItem, // 导入 NewsItem，供当前文件在业务逻辑或界面渲染中直接引用。
  PromotionStat, // 导入 PromotionStat，供当前文件在业务逻辑或界面渲染中直接引用。
  Stock, // 导入 Stock，供当前文件在业务逻辑或界面渲染中直接引用。
} from '../types/stock'; // 完成从 ../types/stock 的多成员导入。

interface CycleResultInput {  // 定义 CycleResultInput 接口，说明对象应该具备哪些字段。
  phase: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  label: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  description: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  suggestion: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  color: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  confidence: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

interface DragonDigestInput {  // 定义 DragonDigestInput 接口，说明对象应该具备哪些字段。
  code: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

interface ReportInput {  // 定义 ReportInput 接口，说明对象应该具备哪些字段。
  market: HomeMarket; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  ladder: LadderTier[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  stocks: Stock[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  friedStocks?: FriedStock[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  promotionStats?: PromotionStat[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  cycleResult?: CycleResultInput | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  newsFeed?: NewsItem[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  dragonRows?: DragonDigestInput[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  date?: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  requestedDate?: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  marketDataAvailable?: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

interface DerivedSector {  // 定义 DerivedSector 接口，说明对象应该具备哪些字段。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  limitUpCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  totalSealMoney: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderName: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderBoard: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

function formatAmountYi(amount: number): string {  // 定义 formatAmountYi 函数，把这段可复用处理逻辑集中封装。
  return `${(amount / 100000000).toFixed(2)}\u4ebf`;  // 返回当前函数的处理结果或页面要渲染的结构。
}

function parsePercent(value: string): number {  // 定义 parsePercent 函数，把这段可复用处理逻辑集中封装。
  const normalized = String(value || '').replace('%', '').trim();  // 定义 normalized，保存当前模块需要的配置、数据或中间结果。
  const parsed = Number(normalized);  // 定义 parsed，保存当前模块需要的配置、数据或中间结果。
  return Number.isFinite(parsed) ? parsed : 0;  // 返回当前函数的处理结果或页面要渲染的结构。
}

function joinNames(items: string[]): string {  // 定义 joinNames 函数，把这段可复用处理逻辑集中封装。
  return items.filter(Boolean).join('\u3001');  // 返回当前函数的处理结果或页面要渲染的结构。
}

function deriveSectors(stocks: Stock[]): DerivedSector[] {  // 定义 deriveSectors 函数，把这段可复用处理逻辑集中封装。
  const map = new Map<string, Stock[]>();  // 定义 map，保存当前模块需要的配置、数据或中间结果。

  for (const stock of stocks) {  // 遍历数据集合，逐项执行同一套处理逻辑。
    const sector = stock.concepts[0] || '\u5176\u4ed6';  // 定义 sector，保存当前模块需要的配置、数据或中间结果。
    if (!map.has(sector)) {  // 判断 (!map.has(sector)) ，决定是否进入这个处理分支。
      map.set(sector, []); // 调用这行代码对应的处理能力，推进当前业务流程。
    }
    map.get(sector)!.push(stock); // 调用这行代码对应的处理能力，推进当前业务流程。
  }

  const sectors: DerivedSector[] = [];  // 定义 sectors，保存当前模块需要的配置、数据或中间结果。
  map.forEach((rows, name) => { // 遍历集合中的每一项，逐条完成后续处理。
    const leader = [...rows].sort((a, b) => {  // 定义 leader 函数或组件，封装这部分 UI 或业务处理。
      if (a.board !== b.board) {  // 判断 (a.board !== b.board) ，决定是否进入这个处理分支。
        return b.board - a.board;  // 返回当前函数的处理结果或页面要渲染的结构。
      }
      return b.sealMoney - a.sealMoney;  // 返回当前函数的处理结果或页面要渲染的结构。
    })[0]; // 执行当前语句，完成该位置对应的数据处理或流程控制。

    sectors.push({ // 调用这行代码对应的处理能力，推进当前业务流程。
      name, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      limitUpCount: rows.length, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      totalSealMoney: rows.reduce((sum, item) => sum + item.sealMoney, 0),  // 把数组内多条数据汇总成一个统计结果。
      leaderName: leader?.name || '--', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      leaderBoard: leader?.board || 0, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    });
  });

  return sectors.sort((a, b) => {  // 返回当前函数的处理结果或页面要渲染的结构。
    if (a.limitUpCount !== b.limitUpCount) {  // 判断 (a.limitUpCount !== b.limitUpCount) ，决定是否进入这个处理分支。
      return b.limitUpCount - a.limitUpCount;  // 返回当前函数的处理结果或页面要渲染的结构。
    }
    return b.totalSealMoney - a.totalSealMoney;  // 返回当前函数的处理结果或页面要渲染的结构。
  });
}

function inferCycleFromScore(score: number): CycleResultInput {  // 定义 inferCycleFromScore 函数，把这段可复用处理逻辑集中封装。
  if (score >= 80) {  // 判断 (score >= 80) ，决定是否进入这个处理分支。
    return {  // 返回当前函数的处理结果或页面要渲染的结构。
      phase: 'climax', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      label: '\u9ad8\u6f6e\u671f', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      description: // 执行当前语句，完成该位置对应的数据处理或流程控制。
        '\u60c5\u7eea\u5904\u4e8e\u9ad8\u4f4d\uff0c\u8d5a\u94b1\u6548\u5e94\u504f\u5f3a\uff0c\u4f46\u6b21\u65e5\u5206\u6b67\u98ce\u9669\u4e5f\u5728\u540c\u6b65\u63d0\u5347\u3002', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      suggestion: // 执行当前语句，完成该位置对应的数据处理或流程控制。
        '\u64cd\u4f5c\u4e0a\u91cd\u5728\u53bb\u5f31\u7559\u5f3a\uff0c\u907f\u514d\u5728\u540e\u6392\u52a0\u901f\u6bb5\u76f2\u76ee\u8ffd\u9ad8\u3002', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      color: '#ef4444', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      confidence: 60, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    };
  }

  if (score >= 65) {  // 判断 (score >= 65) ，决定是否进入这个处理分支。
    return {  // 返回当前函数的处理结果或页面要渲染的结构。
      phase: 'consensus', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      label: '\u4e00\u81f4\u671f', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      description: // 执行当前语句，完成该位置对应的数据处理或流程控制。
        '\u4e3b\u7ebf\u805a\u7126\u5ea6\u8f83\u9ad8\uff0c\u524d\u6392\u6807\u7684\u8bc6\u522b\u5ea6\u548c\u627f\u63a5\u5ea6\u66f4\u597d\u3002', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      suggestion: // 执行当前语句，完成该位置对应的数据处理或流程控制。
        '\u4f18\u5148\u56f4\u7ed5\u4e3b\u7ebf\u524d\u6392\u89c2\u5bdf\u5f3a\u5f31\u5207\u6362\uff0c\u4e0d\u8981\u91cd\u4ed3\u53bb\u535a\u8fb9\u89d2\u8865\u6da8\u3002', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      color: '#3b82f6', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      confidence: 56, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    };
  }

  if (score >= 50) {  // 判断 (score >= 50) ，决定是否进入这个处理分支。
    return {  // 返回当前函数的处理结果或页面要渲染的结构。
      phase: 'brewing', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      label: '\u53d1\u9175\u671f', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      description: // 执行当前语句，完成该位置对应的数据处理或流程控制。
        '\u60c5\u7eea\u5904\u4e8e\u4fee\u590d\u8fc7\u7a0b\uff0c\u4e3b\u7ebf\u6b63\u5728\u5f62\u6210\uff0c\u8f6e\u52a8\u8282\u594f\u4ecd\u7136\u8f83\u5feb\u3002', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      suggestion: // 执行当前语句，完成该位置对应的数据处理或流程控制。
        '\u64cd\u4f5c\u4e0a\u4f18\u5148\u89c2\u5bdf\u5148\u52a0\u5f3a\u9898\u6750\u548c\u4f4e\u4f4d\u524d\u6392\uff0c\u800c\u4e0d\u662f\u5168\u9762\u626b\u677f\u5757\u3002', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      color: '#22c55e', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      confidence: 52, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    };
  }

  if (score >= 35) {  // 判断 (score >= 35) ，决定是否进入这个处理分支。
    return {  // 返回当前函数的处理结果或页面要渲染的结构。
      phase: 'chaos', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      label: '\u6df7\u6c8c\u671f', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      description: // 执行当前语句，完成该位置对应的数据处理或流程控制。
        '\u65b9\u5411\u5c1a\u4e0d\u7a33\u5b9a\uff0c\u677f\u5757\u8f6e\u52a8\u504f\u5feb\uff0c\u8d44\u91d1\u6ca1\u6709\u5f62\u6210\u8db3\u591f\u6e05\u6670\u7684\u5408\u529b\u3002', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      suggestion: // 执行当前语句，完成该位置对应的数据处理或流程控制。
        '\u5148\u63a7\u5236\u51fa\u624b\u9891\u7387\uff0c\u7b49\u5f85\u4e3b\u7ebf\u66f4\u660e\u786e\u540e\u518d\u63d0\u5347\u53c2\u4e0e\u5ea6\u3002', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      color: '#8b5cf6', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      confidence: 48, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    };
  }

  return {  // 返回当前函数的处理结果或页面要渲染的结构。
    phase: 'freezing', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    label: '\u51b0\u70b9\u671f', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    description: // 执行当前语句，完成该位置对应的数据处理或流程控制。
      '\u4e8f\u94b1\u6548\u5e94\u8f83\u91cd\uff0c\u60c5\u7eea\u57fa\u7840\u8fd8\u6bd4\u8f83\u8106\u5f31\uff0c\u8d44\u91d1\u98ce\u9669\u504f\u597d\u4e0d\u9ad8\u3002', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    suggestion: // 执行当前语句，完成该位置对应的数据处理或流程控制。
      '\u4ee5\u89c2\u5bdf\u548c\u9632\u5b88\u4e3a\u4e3b\uff0c\u7b49\u5f85\u60c5\u7eea\u4fee\u590d\u4fe1\u53f7\u66f4\u6e05\u6670\u3002', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    color: '#6b7280', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    confidence: 50, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  };
}

function buildPromotionLine(promotionStats: PromotionStat[]): string {  // 定义 buildPromotionLine 函数，把这段可复用处理逻辑集中封装。
  if (promotionStats.length === 0) {  // 判断 (promotionStats.length === 0) ，决定是否进入这个处理分支。
    return '\u8fde\u677f\u664b\u7ea7\u6570\u636e\u6682\u4e0d\u5b8c\u6574\u3002';  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  return promotionStats  // 返回当前函数的处理结果或页面要渲染的结构。
    .map(  // 遍历列表数据，把每个元素转换成新数据或页面节点。
      (item) => // 执行当前语句，完成该位置对应的数据处理或流程控制。
        `${item.fromBoard}\u8fdb${item.toBoard}: ${item.success}/${item.total}, \u6210\u529f\u7387 ${item.rate}%`, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    )
    .join(' | '); // 调用这行代码对应的处理能力，推进当前业务流程。
}

function buildWatchPoints(params: {  // 定义 buildWatchPoints 函数，把这段可复用处理逻辑集中封装。
  maxBoard: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  topSectors: DerivedSector[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  friedRate: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  limitDownCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  dragonRows: DragonDigestInput[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}): string[] { // 执行当前语句，完成该位置对应的数据处理或流程控制。
  const { maxBoard, topSectors, friedRate, limitDownCount, dragonRows } = params; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  const points: string[] = [];  // 定义 points，保存当前模块需要的配置、数据或中间结果。

  if (maxBoard >= 5) {  // 判断 (maxBoard >= 5) ，决定是否进入这个处理分支。
    points.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      `\u5148\u770b ${maxBoard} \u677f\u9ad8\u6807\u6b21\u65e5\u662f\u8d70\u52a0\u901f\u8fd8\u662f\u5206\u6b67\uff0c\u8fd9\u51b3\u5b9a\u60c5\u7eea\u80fd\u4e0d\u80fd\u7ee7\u7eed\u5f80\u4e0a\u63a8\u3002`, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  } else if (maxBoard >= 3) { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    points.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      `\u770b ${maxBoard} \u677f\u7a7a\u95f4\u80a1\u80fd\u5426\u7ee7\u7eed\u6253\u9ad8\uff0c\u82e5\u4e0d\u80fd\u6253\u5f00\u7a7a\u95f4\uff0c\u77ed\u7ebf\u9898\u6750\u5bb9\u6613\u518d\u5ea6\u8f6e\u52a8\u3002`, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  } else { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    points.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      '\u5f53\u524d\u9ad8\u5ea6\u4e0d\u8db3\uff0c\u6b21\u65e5\u66f4\u8981\u770b\u4f4e\u4f4d\u65b0\u65b9\u5411\u80fd\u5426\u8d70\u51fa\u7b2c\u4e00\u6279\u524d\u6392\u3002', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  }

  if (topSectors.length > 0) {  // 判断 (topSectors.length > 0) ，决定是否进入这个处理分支。
    points.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      `\u4e3b\u7ebf\u91cd\u70b9\u89c2\u5bdf ${joinNames( // 调用这行代码对应的处理能力，推进当前业务流程。
        topSectors.slice(0, 2).map((item) => item.name),  // 遍历列表数据，把每个元素转换成新数据或页面节点。
      )} \u662f\u5426\u4ece\u524d\u6392\u5411\u4e2d\u540e\u6392\u6269\u6563\u3002`, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  }

  if (friedRate >= 20) {  // 判断 (friedRate >= 20) ，决定是否进入这个处理分支。
    points.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      `\u70b8\u677f\u7387 ${friedRate.toFixed( // 调用这行代码对应的处理能力，推进当前业务流程。
        1, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      )}% \u504f\u9ad8\uff0c\u6b21\u65e5\u4e0d\u5b9c\u8ffd\u540e\u6392\u52a0\u901f\uff0c\u66f4\u9002\u5408\u7b49\u524d\u6392\u7ed9\u4f4e\u5438\u6216\u56de\u5c01\u673a\u4f1a\u3002`, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  }

  if (limitDownCount >= 5) {  // 判断 (limitDownCount >= 5) ，决定是否进入这个处理分支。
    points.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      `\u8dcc\u505c\u5bb6\u6570 ${limitDownCount} \u5bb6\uff0c\u4e8f\u94b1\u6548\u5e94\u8fd8\u6ca1\u51fa\u6e05\uff0c\u9ad8\u4f4d\u6807\u7684\u9700\u8981\u63d0\u9632\u8865\u8dcc\u3002`, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  }

  if (dragonRows.length > 0) {  // 判断 (dragonRows.length > 0) ，决定是否进入这个处理分支。
    points.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      `\u8ddf\u8e2a ${joinNames( // 调用这行代码对应的处理能力，推进当前业务流程。
        dragonRows.slice(0, 3).map((item) => item.name),  // 遍历列表数据，把每个元素转换成新数据或页面节点。
      )} \u662f\u5426\u7ee7\u7eed\u5438\u5f15\u8d44\u91d1\u56de\u6d41\uff0c\u8fd9\u80fd\u5e2e\u52a9\u5224\u65ad\u4e3b\u7ebf\u662f\u7ee7\u7eed\u62b1\u56e2\u8fd8\u662f\u5f00\u59cb\u677e\u52a8\u3002`, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  }

  return points.slice(0, 4);  // 返回当前函数的处理结果或页面要渲染的结构。
}

function resolveOverviewTemperature(score: number): string {  // 定义 resolveOverviewTemperature 函数，把这段可复用处理逻辑集中封装。
  if (score >= 80) {  // 判断 (score >= 80) ，决定是否进入这个处理分支。
    return '\u9ad8\u70ed';  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  if (score >= 60) {  // 判断 (score >= 60) ，决定是否进入这个处理分支。
    return '\u504f\u70ed';  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  if (score >= 40) {  // 判断 (score >= 40) ，决定是否进入这个处理分支。
    return '\u4e2d\u6027';  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return '\u504f\u51b7';  // 返回当前函数的处理结果或页面要渲染的结构。
}

function resolveMarketTone(score: number, premium: number, friedRate: number): string {  // 定义 resolveMarketTone 函数，把这段可复用处理逻辑集中封装。
  if (score >= 75 && premium > 2 && friedRate < 18) {  // 判断 (score >= 75 && premium > 2 && friedRate < 18) ，决定是否进入这个处理分支。
    return '\u76d8\u9762\u504f\u5f3a\uff0c\u8d44\u91d1\u66f4\u613f\u610f\u5728\u524d\u6392\u6838\u5fc3\u4e0a\u7ee7\u7eed\u505a\u6ea2\u4ef7\u3002';  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  if (score >= 60 && friedRate < 22) {  // 判断 (score >= 60 && friedRate < 22) ，决定是否进入这个处理分支。
    return '\u76d8\u9762\u4ee5\u4e3b\u7ebf\u6297\u8dcc\u548c\u524d\u6392\u627f\u63a5\u4e3a\u4e3b\uff0c\u6574\u4f53\u7ed3\u6784\u6bd4\u8f83\u6e05\u6670\u3002';  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  if (score >= 45) {  // 判断 (score >= 45) ，决定是否进入这个处理分支。
    return '\u76d8\u9762\u4ee5\u8f6e\u52a8\u548c\u8bd5\u9519\u4e3a\u4e3b\uff0c\u8d44\u91d1\u505a\u591a\u610f\u613f\u8fd8\u5728\uff0c\u4f46\u4e00\u81f4\u6027\u4e0d\u7b97\u5f3a\u3002';  // 返回当前函数的处理结果或页面要渲染的结构。
  }
  return '\u76d8\u9762\u504f\u9632\u5b88\uff0c\u8d44\u91d1\u98ce\u9669\u504f\u597d\u4e0d\u9ad8\uff0c\u4ea4\u6613\u4e3b\u8981\u56f4\u7ed5\u5c11\u6570\u6d3b\u53e3\u53cd\u590d\u535a\u5f08\u3002';  // 返回当前函数的处理结果或页面要渲染的结构。
}

function buildSectorReview(topSectors: DerivedSector[]): string {  // 定义 buildSectorReview 函数，把这段可复用处理逻辑集中封装。
  if (topSectors.length === 0) {  // 判断 (topSectors.length === 0) ，决定是否进入这个处理分支。
    return '\u4eca\u65e5\u672a\u5f62\u6210\u6e05\u6670\u4e3b\u7ebf\uff0c\u66f4\u50cf\u662f\u677f\u5757\u4e4b\u95f4\u7684\u5feb\u901f\u8f6e\u52a8\u4e0e\u8bd5\u9519\u3002';  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  const leader = topSectors[0];  // 定义 leader，保存当前模块需要的配置、数据或中间结果。
  const secondary = topSectors[1];  // 定义 secondary，保存当前模块需要的配置、数据或中间结果。
  const third = topSectors[2];  // 定义 third，保存当前模块需要的配置、数据或中间结果。
  const parts = [  // 定义 parts，保存当前模块需要的配置、数据或中间结果。
    `${leader.name}\u662f\u4eca\u65e5\u76d8\u9762\u4e3b\u8981\u805a\u7126\u65b9\u5411\uff0c\u677f\u5757\u5185\u6709 ${leader.limitUpCount} \u53ea\u6da8\u505c\uff0c\u9f99\u5934 ${leader.leaderName}${leader.leaderBoard}\u677f\uff0c\u5c01\u5355\u91d1\u989d ${formatAmountYi(leader.totalSealMoney)}\u3002`, // 调用这行代码对应的处理能力，推进当前业务流程。
  ];

  if (secondary) {  // 判断 (secondary) ，决定是否进入这个处理分支。
    parts.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      `${secondary.name} \u4f5c\u4e3a\u7b2c\u4e8c\u68af\u961f\uff0c\u66f4\u50cf\u662f\u5bf9\u4e3b\u7ebf\u7684\u52a9\u653b\u6216\u8f6e\u52a8\u8865\u5145\u3002`, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  }

  if (third) {  // 判断 (third) ，决定是否进入这个处理分支。
    parts.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      `${third.name} \u4ecd\u6709\u70ed\u5ea6\uff0c\u4f46\u73b0\u9636\u6bb5\u66f4\u9700\u8981\u89c2\u5bdf\u6301\u7eed\u6027\uff0c\u4e0d\u9002\u5408\u76f4\u63a5\u89c6\u4e3a\u65b0\u4e3b\u5347\u3002`, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  }

  return parts.join('');  // 返回当前函数的处理结果或页面要渲染的结构。
}

function buildCapitalReview(  // 定义 buildCapitalReview 函数，把这段可复用处理逻辑集中封装。
  topSealStocks: Stock[], // 执行当前语句，完成该位置对应的数据处理或流程控制。
  dragonRows: DragonDigestInput[], // 执行当前语句，完成该位置对应的数据处理或流程控制。
  cycle: CycleResultInput, // 执行当前语句，完成该位置对应的数据处理或流程控制。
): string { // 执行当前语句，完成该位置对应的数据处理或流程控制。
  if (topSealStocks.length === 0 && dragonRows.length === 0) {  // 判断 (topSealStocks.length === 0 && dragonRows.length === 0) ，决定是否进入这个处理分支。
    return '\u8d44\u91d1\u7126\u70b9\u4e0d\u591f\u96c6\u4e2d\uff0c\u4eca\u65e5\u66f4\u50cf\u662f\u96f6\u6563\u8bd5\u9519\u3002';  // 返回当前函数的处理结果或页面要渲染的结构。
  }

  const focusStocks = topSealStocks.slice(0, 3).map((item) => item.name);  // 定义 focusStocks 函数或组件，封装这部分 UI 或业务处理。
  const seatStocks = dragonRows.slice(0, 3).map((item) => item.name);  // 定义 seatStocks 函数或组件，封装这部分 UI 或业务处理。
  const parts: string[] = [];  // 定义 parts，保存当前模块需要的配置、数据或中间结果。

  if (focusStocks.length > 0) {  // 判断 (focusStocks.length > 0) ，决定是否进入这个处理分支。
    parts.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      `\u4ece\u5c01\u5355\u548c\u9ad8\u5ea6\u770b\uff0c\u8d44\u91d1\u4eca\u65e5\u660e\u663e\u66f4\u805a\u7126 ${joinNames( // 调用这行代码对应的处理能力，推进当前业务流程。
        focusStocks, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      )} \u8fd9\u6279\u524d\u6392\u6807\u7684\u3002`, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  }

  if (seatStocks.length > 0) {  // 判断 (seatStocks.length > 0) ，决定是否进入这个处理分支。
    parts.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      `\u9f99\u864e\u699c\u6d3b\u8dc3\u4e2a\u80a1\u96c6\u4e2d\u5728 ${joinNames( // 调用这行代码对应的处理能力，推进当前业务流程。
        seatStocks, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      )}\uff0c\u8bf4\u660e\u8d44\u91d1\u8fd8\u662f\u5728\u56f4\u7ed5\u6709\u8bc6\u522b\u5ea6\u7684\u6807\u7684\u53cd\u590d\u4ea4\u6613\u3002`, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  }

  if (cycle.phase === 'climax' || cycle.phase === 'consensus') {  // 判断 (cycle.phase === 'climax' || cycle.phase === 'consensus') ，决定是否进入这个处理分支。
    parts.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      '\u8fd9\u79cd\u8d44\u91d1\u914d\u7f6e\u66f4\u50cf\u662f\u56f4\u7ed5\u9f99\u5934\u548c\u524d\u6392\u505a\u96c6\u4e2d\u4ea4\u6613\uff0c\u540e\u6392\u6807\u7684\u6027\u4ef7\u6bd4\u53cd\u800c\u5728\u4e0b\u964d\u3002', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  } else { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    parts.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      '\u4f46\u76ee\u524d\u8d44\u91d1\u66f4\u50cf\u662f\u5feb\u8fdb\u5feb\u51fa\uff0c\u82e5\u524d\u6392\u4e0d\u80fd\u7ee7\u7eed\u6253\u51fa\u793a\u8303\uff0c\u677f\u5757\u5bb9\u6613\u518d\u6b21\u6563\u6389\u3002', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  }

  return parts.join('');  // 返回当前函数的处理结果或页面要渲染的结构。
}

function buildTradeFeedback(  // 定义 buildTradeFeedback 函数，把这段可复用处理逻辑集中封装。
  premium: number, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  friedRate: number, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  limitDownCount: number, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  effectiveFriedStocks: FriedStock[], // 执行当前语句，完成该位置对应的数据处理或流程控制。
): string { // 执行当前语句，完成该位置对应的数据处理或流程控制。
  const parts: string[] = [];  // 定义 parts，保存当前模块需要的配置、数据或中间结果。

  if (premium >= 2) {  // 判断 (premium >= 2) ，决定是否进入这个处理分支。
    parts.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      '\u6628\u65e5\u6da8\u505c\u6ea2\u4ef7\u4e3a\u6b63\uff0c\u8bf4\u660e\u524d\u4e00\u65e5\u505a\u5bf9\u4e3b\u7ebf\u548c\u524d\u6392\u7684\u8d44\u91d1\uff0c\u4eca\u5929\u4ecd\u80fd\u62ff\u5230\u6b63\u53cd\u9988\u3002', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  } else if (premium <= 0) { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    parts.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      '\u6628\u65e5\u6da8\u505c\u6ea2\u4ef7\u504f\u5f31\uff0c\u8bf4\u660e\u76d8\u9762\u5bf9\u8ffd\u9ad8\u7684\u5bb9\u9519\u7387\u4e0d\u9ad8\uff0c\u9694\u65e5\u4ea4\u6613\u96be\u5ea6\u4ecd\u7136\u504f\u5927\u3002', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  } else { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    parts.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      '\u6628\u65e5\u6da8\u505c\u6ea2\u4ef7\u4e00\u822c\uff0c\u8bf4\u660e\u76d8\u9762\u80fd\u7ed9\u7684\u5956\u52b1\u6709\u9650\uff0c\u64cd\u4f5c\u4e0a\u66f4\u4f9d\u8d56\u4e70\u70b9\u3002', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  }

  if (friedRate >= 20) {  // 判断 (friedRate >= 20) ，决定是否进入这个处理分支。
    parts.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      `\u540c\u65f6\u70b8\u677f\u7387 ${friedRate.toFixed( // 调用这行代码对应的处理能力，推进当前业务流程。
        1, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      )}% \u504f\u9ad8\uff0c\u8bf4\u660e\u76d8\u4e2d\u4e00\u81f4\u6027\u4e0d\u591f\uff0c\u60c5\u7eea\u7a0d\u6709\u4e0d\u7a33\u5c31\u5bb9\u6613\u51fa\u73b0\u62a2\u8dd1\u3002`, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  } else { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    parts.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      '\u70b8\u677f\u7387\u53ef\u63a7\uff0c\u8bf4\u660e\u76d8\u4e2d\u6838\u5fc3\u6807\u7684\u5c01\u677f\u8d28\u91cf\u6574\u4f53\u8fd8\u53ef\u4ee5\u3002', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  }

  if (limitDownCount >= 5) {  // 判断 (limitDownCount >= 5) ，决定是否进入这个处理分支。
    parts.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      `\u8dcc\u505c\u5bb6\u6570 ${limitDownCount} \u5bb6\uff0c\u4e8f\u94b1\u6548\u5e94\u8fd8\u5728\uff0c\u8fd9\u610f\u5473\u7740\u60c5\u7eea\u4fee\u590d\u5e76\u4e0d\u7a33\u56fa\u3002`, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  }

  if (effectiveFriedStocks.length > 0) {  // 判断 (effectiveFriedStocks.length > 0) ，决定是否进入这个处理分支。
    parts.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      `\u9700\u8981\u8b66\u60d5\u7684\u70b8\u677f\u6807\u7684\u4e3b\u8981\u6709 ${joinNames( // 调用这行代码对应的处理能力，推进当前业务流程。
        effectiveFriedStocks.slice(0, 5).map((item) => item.name),  // 遍历列表数据，把每个元素转换成新数据或页面节点。
      )}\uff0c\u8fd9\u4e9b\u6807\u7684\u5f80\u5f80\u4ee3\u8868\u4eca\u65e5\u65e5\u5185\u8d44\u91d1\u6700\u5bb9\u6613\u51fa\u73b0\u5206\u6b67\u7684\u4f4d\u7f6e\u3002`, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  }

  return parts.join('');  // 返回当前函数的处理结果或页面要渲染的结构。
}

export const generateDailyReport = ({  // 定义 generateDailyReport，保存当前模块需要的配置、数据或中间结果。
  market, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  ladder, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  stocks, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  friedStocks = [],  // 定义 friedStocks，保存当前模块需要的配置、数据或中间结果。
  promotionStats = [],  // 定义 promotionStats，保存当前模块需要的配置、数据或中间结果。
  cycleResult, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  newsFeed = [],  // 定义 newsFeed，保存当前模块需要的配置、数据或中间结果。
  dragonRows = [],  // 定义 dragonRows，保存当前模块需要的配置、数据或中间结果。
  date, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  requestedDate, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  marketDataAvailable = true,  // 定义 marketDataAvailable，保存当前模块需要的配置、数据或中间结果。
}: ReportInput): string => { // 执行当前语句，完成该位置对应的数据处理或流程控制。
  const dateStr =  // 定义 dateStr，保存当前模块需要的配置、数据或中间结果。
    date || // 执行当前语句，完成该位置对应的数据处理或流程控制。
    new Date().toLocaleDateString('zh-CN', { month: 'long', day: 'numeric' }); // 调用这行代码对应的处理能力，推进当前业务流程。
  const cycle = cycleResult || inferCycleFromScore(market.sentiment.score);  // 定义 cycle，保存当前模块需要的配置、数据或中间结果。
  const topSectors = deriveSectors(stocks).slice(0, 3);  // 定义 topSectors，保存当前模块需要的配置、数据或中间结果。
  const topSealStocks = [...stocks]  // 定义 topSealStocks，保存当前模块需要的配置、数据或中间结果。
    .sort((a, b) => b.sealMoney - a.sealMoney)  // 对数组排序，决定数据展示或计算的先后顺序。
    .slice(0, 3); // 调用这行代码对应的处理能力，推进当前业务流程。
  const highestLadder = ladder[0];  // 定义 highestLadder，保存当前模块需要的配置、数据或中间结果。
  const maxBoard = highestLadder?.board || 0;  // 定义 maxBoard，保存当前模块需要的配置、数据或中间结果。
  const highestNames =  // 定义 highestNames，保存当前模块需要的配置、数据或中间结果。
    highestLadder?.stocks?.map((item) => item.name).filter(Boolean).join(' / ') ||  // 遍历列表数据，把每个元素转换成新数据或页面节点。
    '\u6682\u65e0'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  const friedRate = parsePercent(market.sentiment.friedRate);  // 定义 friedRate，保存当前模块需要的配置、数据或中间结果。
  const premium = parsePercent(market.sentiment.yesterdayPremium);  // 定义 premium，保存当前模块需要的配置、数据或中间结果。
  const effectiveFriedStocks =  // 定义 effectiveFriedStocks，保存当前模块需要的配置、数据或中间结果。
    friedStocks.length > 0 // 执行当前语句，完成该位置对应的数据处理或流程控制。
      ? friedStocks // 执行当前语句，完成该位置对应的数据处理或流程控制。
      : stocks // 执行当前语句，完成该位置对应的数据处理或流程控制。
          .filter((item) => item.openCount >= 3)  // 按条件筛选数组，只留下符合页面或业务需要的数据。
          .map((item) => ({  // 遍历列表数据，把每个元素转换成新数据或页面节点。
            ...item, // 执行当前语句，完成该位置对应的数据处理或流程控制。
            maxLimitPct: item.limitPct, // 执行当前语句，完成该位置对应的数据处理或流程控制。
            breakTime: item.sealTime, // 执行当前语句，完成该位置对应的数据处理或流程控制。
          }));

  const watchPoints = buildWatchPoints({  // 定义 watchPoints，保存当前模块需要的配置、数据或中间结果。
    maxBoard, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    topSectors, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    friedRate, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    limitDownCount: market.sentiment.limitDownCount, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    dragonRows, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  });

  const lines: string[] = [`# ${dateStr} AI \u667a\u80fd\u4ea4\u6613\u590d\u76d8`, ''];  // 定义 lines，保存当前模块需要的配置、数据或中间结果。

  if (requestedDate && date && requestedDate !== date) {  // 判断 (requestedDate && date && requestedDate !== date) ，决定是否进入这个处理分支。
    lines.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      `> \u8bf7\u6c42\u65e5\u671f\u4e3a ${requestedDate}\uff0c\u5f53\u524d\u5b9e\u9645\u5c55\u793a\u7684\u662f\u6700\u8fd1\u6709\u6570\u636e\u7684\u4ea4\u6613\u65e5 ${date}\u3002`, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      '', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  }

  if (!marketDataAvailable) {  // 判断 (!marketDataAvailable) ，决定是否进入这个处理分支。
    lines.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      '> \u5f53\u65e5\u6307\u6570\u4e0e\u60c5\u7eea\u6570\u636e\u672a\u5b8c\u5168\u66f4\u65b0\uff0c\u4ee5\u4e0b\u7ed3\u8bba\u4f18\u5148\u57fa\u4e8e\u5df2\u843d\u5e93\u7684\u6da8\u505c\u3001\u70b8\u677f\u3001\u8fde\u677f\u3001\u9f99\u864e\u699c\u548c\u5feb\u8baf\u6570\u636e\u3002', // 执行当前语句，完成该位置对应的数据处理或流程控制。
      '', // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  }

  lines.push('## \u76d8\u9762\u5b9a\u6027'); // 调用这行代码对应的处理能力，推进当前业务流程。
  lines.push( // 调用这行代码对应的处理能力，推进当前业务流程。
    `\u4eca\u65e5\u5e02\u573a\u5904\u5728${cycle.label}\uff0c\u60c5\u7eea\u6e29\u5ea6${resolveOverviewTemperature( // 调用这行代码对应的处理能力，推进当前业务流程。
      market.sentiment.score, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    )}\u3002${resolveMarketTone(market.sentiment.score, premium, friedRate)}`, // 调用这行代码对应的处理能力，推进当前业务流程。
  );
  lines.push( // 调用这行代码对应的处理能力，推进当前业务流程。
    `\u6570\u636e\u4e0a\u770b\uff0c\u6da8\u505c ${market.sentiment.limitUpCount} \u5bb6\uff0c\u8dcc\u505c ${market.sentiment.limitDownCount} \u5bb6\uff0c\u70b8\u677f\u7387 ${market.sentiment.friedRate}\uff0c\u6628\u65e5\u6da8\u505c\u6ea2\u4ef7 ${market.sentiment.yesterdayPremium}\u3002\u6700\u9ad8\u7a7a\u95f4\u6253\u5230 ${maxBoard} \u677f\uff0c\u4ee3\u8868\u6807\u7684\u662f ${highestNames}\u3002`, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    '', // 执行当前语句，完成该位置对应的数据处理或流程控制。
  );

  lines.push('## \u4e3b\u7ebf\u62c6\u89e3'); // 调用这行代码对应的处理能力，推进当前业务流程。
  lines.push(buildSectorReview(topSectors)); // 调用这行代码对应的处理能力，推进当前业务流程。
  if (topSectors.length > 0) {  // 判断 (topSectors.length > 0) ，决定是否进入这个处理分支。
    topSectors.forEach((sector, index) => { // 遍历集合中的每一项，逐条完成后续处理。
      lines.push( // 调用这行代码对应的处理能力，推进当前业务流程。
        `${index + 1}. ${sector.name}\uff1a\u6da8\u505c ${sector.limitUpCount} \u53ea\uff0c\u5c01\u5355\u989d ${formatAmountYi( // 调用这行代码对应的处理能力，推进当前业务流程。
          sector.totalSealMoney, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        )}\uff0c\u9f99\u5934 ${sector.leaderName} ${sector.leaderBoard}\u677f\u3002`, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      );
    });
  }
  lines.push(''); // 调用这行代码对应的处理能力，推进当前业务流程。

  lines.push('## \u8d44\u91d1\u9009\u62e9'); // 调用这行代码对应的处理能力，推进当前业务流程。
  lines.push(buildCapitalReview(topSealStocks, dragonRows, cycle)); // 调用这行代码对应的处理能力，推进当前业务流程。
  if (topSealStocks.length > 0) {  // 判断 (topSealStocks.length > 0) ，决定是否进入这个处理分支。
    topSealStocks.forEach((stock) => { // 遍历集合中的每一项，逐条完成后续处理。
      const reasonSuffix = stock.reason  // 定义 reasonSuffix，保存当前模块需要的配置、数据或中间结果。
        ? `\uff0c\u4ea4\u6613\u903b\u8f91 ${stock.reason}` // 执行当前语句，完成该位置对应的数据处理或流程控制。
        : ''; // 执行当前语句，完成该位置对应的数据处理或流程控制。
      lines.push( // 调用这行代码对应的处理能力，推进当前业务流程。
        `- ${stock.name}\uff1a${stock.board}\u677f\uff0c\u5c01\u5355 ${formatAmountYi( // 调用这行代码对应的处理能力，推进当前业务流程。
          stock.sealMoney, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        )}\uff0c\u6362\u624b ${stock.turnover}%${reasonSuffix}`, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      );
    });
  }
  if (dragonRows.length > 0) {  // 判断 (dragonRows.length > 0) ，决定是否进入这个处理分支。
    lines.push( // 调用这行代码对应的处理能力，推进当前业务流程。
      `- \u9f99\u864e\u699c\u6d3b\u8dc3\u4e2a\u80a1\uff1a${joinNames( // 调用这行代码对应的处理能力，推进当前业务流程。
        dragonRows.slice(0, 5).map((item) => item.name),  // 遍历列表数据，把每个元素转换成新数据或页面节点。
      )}`, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    );
  }
  lines.push(''); // 调用这行代码对应的处理能力，推进当前业务流程。

  lines.push('## \u4ea4\u6613\u53cd\u9988'); // 调用这行代码对应的处理能力，推进当前业务流程。
  lines.push(buildTradeFeedback( // 调用这行代码对应的处理能力，推进当前业务流程。
    premium, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    friedRate, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    market.sentiment.limitDownCount, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    effectiveFriedStocks, // 执行当前语句，完成该位置对应的数据处理或流程控制。
  ));
  lines.push(`\u8fde\u677f\u664b\u7ea7\u60c5\u51b5\uff1a${buildPromotionLine(promotionStats)}`, ''); // 调用这行代码对应的处理能力，推进当前业务流程。

  lines.push('## \u6b21\u65e5\u9884\u6848'); // 调用这行代码对应的处理能力，推进当前业务流程。
  if (watchPoints.length === 0) {  // 判断 (watchPoints.length === 0) ，决定是否进入这个处理分支。
    lines.push('- \u6682\u65e0\u660e\u786e\u9884\u6848\uff0c\u4ee5\u76d8\u4e2d\u65b0\u51fa\u73b0\u7684\u524d\u6392\u5f02\u52a8\u4e3a\u51c6\u3002'); // 调用这行代码对应的处理能力，推进当前业务流程。
  } else { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    watchPoints.forEach((item) => lines.push(`- ${item}`)); // 遍历集合中的每一项，逐条完成后续处理。
  }
  lines.push(`- ${cycle.suggestion}`, ''); // 调用这行代码对应的处理能力，推进当前业务流程。

  if (newsFeed.length > 0) {  // 判断 (newsFeed.length > 0) ，决定是否进入这个处理分支。
    lines.push('## \u76d8\u540e\u50ac\u5316'); // 调用这行代码对应的处理能力，推进当前业务流程。
    newsFeed.slice(0, 3).forEach((item) => { // 遍历集合中的每一项，逐条完成后续处理。
      lines.push(`- ${item.time} ${item.title}`); // 调用这行代码对应的处理能力，推进当前业务流程。
    });
    lines.push(''); // 调用这行代码对应的处理能力，推进当前业务流程。
  }

  lines.push('## \u7ed3\u8bba'); // 调用这行代码对应的处理能力，推进当前业务流程。
  lines.push( // 调用这行代码对应的处理能力，推进当前业务流程。
    `${cycle.description}${ // 执行当前语句，完成该位置对应的数据处理或流程控制。
      topSectors.length > 0 // 执行当前语句，完成该位置对应的数据处理或流程控制。
        ? ` \u5c31\u76ee\u524d\u7ed3\u6784\u800c\u8a00\uff0c${joinNames( // 调用这行代码对应的处理能力，推进当前业务流程。
            topSectors.slice(0, 2).map((item) => item.name),  // 遍历列表数据，把每个元素转换成新数据或页面节点。
          )}\u4ecd\u662f\u6700\u503c\u5f97\u8ddf\u8e2a\u7684\u4e3b\u8981\u65b9\u5411\u3002` // 执行当前语句，完成该位置对应的数据处理或流程控制。
        : ' \u76ee\u524d\u8fd8\u6ca1\u51fa\u73b0\u8db3\u591f\u6e05\u6670\u7684\u4e3b\u7ebf\uff0c\u7ee7\u7eed\u4ee5\u63a7\u98ce\u9669\u548c\u7b49\u786e\u8ba4\u4e3a\u4e3b\u3002' // 执行当前语句，完成该位置对应的数据处理或流程控制。
    }`, // 执行当前语句，完成该位置对应的数据处理或流程控制。
    '', // 执行当前语句，完成该位置对应的数据处理或流程控制。
  );

  lines.push('---'); // 调用这行代码对应的处理能力，推进当前业务流程。
  lines.push( // 调用这行代码对应的处理能力，推进当前业务流程。
    '\u672c\u590d\u76d8\u57fa\u4e8e\u9996\u9875\u5df2\u52a0\u8f7d\u7684\u4ea4\u6613\u6570\u636e\u81ea\u52a8\u751f\u6210\uff0c\u4ec5\u7528\u4e8e\u76d8\u540e\u89c2\u5bdf\u4e0e\u4ea4\u6613\u590d\u76d8\u3002', // 执行当前语句，完成该位置对应的数据处理或流程控制。
  );

  return lines.join('\n');  // 返回当前函数的处理结果或页面要渲染的结构。
};
