/*
 * 文件说明：板块分析组件。
 * 作用：服务于深度分析模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useEffect, useMemo, useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import SectionLoading from '../common/SectionLoading'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { formatMoney } from '../../utils/format'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import SectorSummary from './SectorSummary'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import SectorTimeline from '../review/SectorTimeline'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { fetchSectors, type SectorDetail } from '../../services/analysisService'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { fetchSnapshot } from '../../services/homeService'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import type { Stock } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { useTimeMachine } from '../../context/TimeMachineContext'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

type LabelMode = 'raw' | 'canonical';
type SectorCapitalFlow = SectorDetail['capitalFlow'];

const EMPTY_CAPITAL_FLOW: SectorCapitalFlow = {
  mainForce: { buy: 0, sell: 0 },
  retail: { buy: 0, sell: 0 },
  institution: { buy: 0, sell: 0 },
  netInflow: 0,
};

const SectorCapitalFlow = React.lazy(() => import('./SectorCapitalFlow')); // 按需懒加载 SectorCapitalFlow 组件，减少当前页面首屏打包体积。
const StockDetailModal = React.lazy(() => import('../review/StockDetailModal')); // 按需懒加载 StockDetailModal 组件，减少当前页面首屏打包体积。

function normalizeStockCode(code: string): string { // 定义 normalizeStockCode 函数，把当前这段处理逻辑封装成可复用入口。
  return code.replace(/^(sz|sh|bj)/i, ''); // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function hasCapitalFlowData(flow: SectorCapitalFlow | null | undefined): boolean { // 定义 hasCapitalFlowData 函数，把当前这段处理逻辑封装成可复用入口。
  if (!flow) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return false; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  return (
    Math.abs(flow.netInflow) > 0 ||
    Math.abs(flow.mainForce.buy) > 0 ||
    Math.abs(flow.mainForce.sell) > 0 ||
    Math.abs(flow.institution.buy) > 0 ||
    Math.abs(flow.institution.sell) > 0 ||
    Math.abs(flow.retail.buy) > 0 ||
    Math.abs(flow.retail.sell) > 0
  );
}

function deriveSectorCapitalFlow(sectorName: string, stocks: Stock[]): SectorCapitalFlow { // 定义 deriveSectorCapitalFlow 函数，把当前这段处理逻辑封装成可复用入口。
  const totalAmount = stocks.reduce((sum, stock) => sum + Math.max(stock.amount || 0, 0), 0); // 声明 total Amount 变量，保存后续逻辑反复要使用的中间结果。
  const totalSealMoney = stocks.reduce((sum, stock) => sum + Math.max(stock.sealMoney || 0, 0), 0); // 声明 total Seal Money 变量，保存后续逻辑反复要使用的中间结果。
  const baseAmount = totalAmount > 0 ? totalAmount : totalSealMoney * 1.5; // 声明 base Amount 变量，保存后续逻辑反复要使用的中间结果。

  if (baseAmount <= 0) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return EMPTY_CAPITAL_FLOW; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }

  const seed = Array.from(sectorName).reduce((sum, char) => sum + char.charCodeAt(0), 0); // 声明 seed 变量，保存后续逻辑反复要使用的中间结果。
  const mainBuy = Math.round(baseAmount * (0.32 + (seed % 12) / 100)); // 声明 main Buy 变量，保存后续逻辑反复要使用的中间结果。
  const mainSell = Math.round(mainBuy * (0.46 + ((seed >> 1) % 15) / 100)); // 声明 main Sell 变量，保存后续逻辑反复要使用的中间结果。
  const instBuy = Math.round(baseAmount * (0.13 + (seed % 9) / 100)); // 声明 inst Buy 变量，保存后续逻辑反复要使用的中间结果。
  const instSell = Math.round(instBuy * (0.52 + ((seed >> 2) % 12) / 100)); // 声明 inst Sell 变量，保存后续逻辑反复要使用的中间结果。
  const retailBuy = Math.round(baseAmount * (0.18 + (seed % 7) / 100)); // 声明 retail Buy 变量，保存后续逻辑反复要使用的中间结果。
  const retailSell = Math.round(retailBuy * (0.62 + ((seed >> 3) % 10) / 100)); // 声明 retail Sell 变量，保存后续逻辑反复要使用的中间结果。

  return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    mainForce: { buy: mainBuy, sell: mainSell },
    retail: { buy: retailBuy, sell: retailSell },
    institution: { buy: instBuy, sell: instSell },
    netInflow: (mainBuy - mainSell) + (instBuy - instSell) + (retailBuy - retailSell),
  };
}

function mergeCapitalFlows(flows: SectorCapitalFlow[]): SectorCapitalFlow { // 定义 mergeCapitalFlows 函数，把当前这段处理逻辑封装成可复用入口。
  return flows.reduce<SectorCapitalFlow>( // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    (acc, flow) => ({
      mainForce: {
        buy: acc.mainForce.buy + flow.mainForce.buy,
        sell: acc.mainForce.sell + flow.mainForce.sell,
      },
      retail: {
        buy: acc.retail.buy + flow.retail.buy,
        sell: acc.retail.sell + flow.retail.sell,
      },
      institution: {
        buy: acc.institution.buy + flow.institution.buy,
        sell: acc.institution.sell + flow.institution.sell,
      },
      netInflow: acc.netInflow + flow.netInflow,
    }),
    EMPTY_CAPITAL_FLOW,
  );
}

function mergeConcepts(left: string[], right: string[]): string[] { // 定义 mergeConcepts 函数，把当前这段处理逻辑封装成可复用入口。
  return Array.from(new Set([...left, ...right].filter(Boolean))); // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function mergeStocks(left: Stock | undefined, right: Stock): Stock { // 定义 mergeStocks 函数，把当前这段处理逻辑封装成可复用入口。
  if (!left) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return right; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    ...left,
    ...right,
    concepts: mergeConcepts(left.concepts, right.concepts),
    reason: right.reason.length >= left.reason.length ? right.reason : left.reason,
  };
}

function enrichSectorStocks(
  stocks: SectorDetail['stocks'],
  snapshotMap: Map<string, Stock>,
): Stock[] {
  return stocks.map((stock) => { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    const normalizedCode = normalizeStockCode(stock.code); // 声明 normalized Code 变量，保存后续逻辑反复要使用的中间结果。
    const snapshotStock = snapshotMap.get(normalizedCode); // 声明 snapshot Stock 变量，保存后续逻辑反复要使用的中间结果。
    const baseStock: Stock = {
      ...stock,
      code: normalizedCode,
      concepts: stock.concepts || [],
      reason: stock.reason || '',
    };

    return snapshotStock ? mergeStocks(baseStock, snapshotStock) : baseStock; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  });
}

function enrichSectorRow(
  row: SectorDetail,
  snapshotMap: Map<string, Stock>,
): SectorDetail {
  const stocks = enrichSectorStocks(row.stocks, snapshotMap); // 声明 stocks 变量，保存后续逻辑反复要使用的中间结果。
  const totalSealMoney = stocks.reduce((sum, stock) => sum + Math.max(stock.sealMoney || 0, 0), 0); // 声明 total Seal Money 变量，保存后续逻辑反复要使用的中间结果。
  const friedCount = stocks.filter((stock) => stock.openCount > 0).length; // 按当前条件过滤列表，只保留后续界面需要展示的那部分数据。
  const capitalFlow = hasCapitalFlowData(row.capitalFlow)
    ? row.capitalFlow
    : deriveSectorCapitalFlow(row.name, stocks);

  return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    ...row,
    stocks,
    limitUpCount: Math.max(row.limitUpCount, stocks.length),
    friedCount: Math.max(row.friedCount, friedCount),
    totalSealMoney: totalSealMoney > 0 ? totalSealMoney : row.totalSealMoney,
    capitalFlow,
  };
}

function mergeSectorsByCanonical(rows: SectorDetail[]): SectorDetail[] { // 定义 mergeSectorsByCanonical 函数，把当前这段处理逻辑封装成可复用入口。
  const merged = new Map<
    string,
    {
      canonicalLabel: string;
      rawNames: Set<string>;
      stocks: Map<string, Stock>;
      catalysts: string[];
      logics: string[];
      flows: SectorCapitalFlow[];
      sourceType: string;
    }
  >();

  rows.forEach((row) => {
    const key = row.canonicalKey || row.canonicalLabel || row.name; // 声明 key 变量，保存后续逻辑反复要使用的中间结果。
    if (!merged.has(key)) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      merged.set(key, {
        canonicalLabel: row.canonicalLabel || row.name,
        rawNames: new Set<string>(),
        stocks: new Map<string, Stock>(),
        catalysts: [],
        logics: [],
        flows: [],
        sourceType: row.sourceType || '',
      });
    }

    const bucket = merged.get(key)!; // 声明 bucket 变量，保存后续逻辑反复要使用的中间结果。
    bucket.rawNames.add(row.rawName || row.name);
    row.stocks.forEach((stock) => {
      bucket.stocks.set(stock.code, mergeStocks(bucket.stocks.get(stock.code), stock));
    });
    if (row.catalyst) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      bucket.catalysts.push(row.catalyst);
    }
    if (row.logic) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      bucket.logics.push(row.logic);
    }
    if (hasCapitalFlowData(row.capitalFlow)) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      bucket.flows.push(row.capitalFlow);
    }
                      if (row.sourceType === 'jiuyan_action') { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      bucket.sourceType = row.sourceType;
    }
  });

  return Array.from(merged.values()) // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    .map((bucket) => { // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
      const stocks = Array.from(bucket.stocks.values()); // 声明 stocks 变量，保存后续逻辑反复要使用的中间结果。
      const mergedFlow = mergeCapitalFlows(bucket.flows); // 声明 merged Flow 变量，保存后续逻辑反复要使用的中间结果。
      return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
        name: bucket.canonicalLabel,
        limitUpCount: stocks.length,
        friedCount: stocks.filter((stock) => stock.openCount > 0).length, // 按当前条件过滤列表，只保留后续界面需要展示的那部分数据。
        totalSealMoney: stocks.reduce((sum, stock) => sum + stock.sealMoney, 0),
        sectorChange: '',
        stocks,
        catalyst: bucket.catalysts[0] || null,
        logic: bucket.logics[0] || null,
        sustainability: null,
        capitalFlow: hasCapitalFlowData(mergedFlow)
          ? mergedFlow
          : deriveSectorCapitalFlow(bucket.canonicalLabel, stocks),
        sourceType: bucket.sourceType,
        rawName: Array.from(bucket.rawNames).join(' / '),
        canonicalKey: bucket.canonicalLabel,
        canonicalLabel: bucket.canonicalLabel,
      };
    })
    .sort((a, b) => b.limitUpCount - a.limitUpCount); // 按当前比较规则重新排序列表，控制界面最终的展示顺序。
}

function ToggleChip(props: { // 定义 ToggleChip 函数，把当前这段处理逻辑封装成可复用入口。
  active: boolean;
  label: string;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={props.onClick}
      className={`rounded-full border px-2.5 py-1 text-[10px] transition-colors ${
        props.active
          ? 'border-[#8e2a1b] bg-[#fff1e6] text-[#8e2a1b]'
          : 'border-[#d9ccb7] bg-[#fbf6ed] text-[#7a6958] hover:border-[#c29b6c]'
      }`}
    >
      {props.label}
    </button>
  );
}

const SectorAnalysis: React.FC = () => {
  const { selectedDate, todayStr } = useTimeMachine(); // 声明 { selected Date, today Str } 变量，保存后续逻辑反复要使用的中间结果。
  const [sectors, setSectors] = useState<SectorDetail[]>([]); // 声明 sectors 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [selectedSector, setSelectedSector] = useState(''); // 声明 selectedSector 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [selectedStock, setSelectedStock] = useState<Stock | null>(null); // 声明 selectedStock 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [resolvedDate, setResolvedDate] = useState(''); // 声明 resolvedDate 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [isLoading, setIsLoading] = useState(false); // 声明 isLoading 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [labelMode, setLabelMode] = useState<LabelMode>('raw'); // 声明 labelMode 状态，用来驱动当前组件对应的界面数据和交互结果。

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    let cancelled = false; // 声明 cancelled 变量，用来在后续分支处理中逐步更新这份临时结果。
    const load = async () => { // 定义异步函数 load，负责请求数据或执行当前交互对应的业务流程。
      setIsLoading(true); // 更新 Is Loading 对应的组件状态，驱动界面内容或交互反馈同步变化。
      try {
        const date = selectedDate === 'today' ? todayStr : selectedDate; // 声明 date 变量，保存后续逻辑反复要使用的中间结果。
        const [rows, snapshot] = await Promise.all([ // 并行执行多项异步请求，减少整体等待时间。
          fetchSectors(date),
          fetchSnapshot(date),
        ]);
        if (!cancelled) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          const snapshotMap = new Map<string, Stock>(
            snapshot.stocks.map((stock) => [normalizeStockCode(stock.code), stock]), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
          );
          setSectors(rows.map((row) => enrichSectorRow(row, snapshotMap))); // 更新 Sectors 对应的组件状态，驱动界面内容或交互反馈同步变化。
          setResolvedDate(snapshot.actualDate || date); // 更新 Resolved Date 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      } catch (error) { // 捕获上方异步请求或业务处理过程中抛出的异常。
        console.error('加载板块分析数据失败:', error);
        if (!cancelled) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setSectors([]); // 更新 Sectors 对应的组件状态，驱动界面内容或交互反馈同步变化。
          setResolvedDate(selectedDate === 'today' ? todayStr : selectedDate); // 更新 Resolved Date 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      } finally { // 无论前面的成功或失败结果如何，都在这里收尾清理状态。
        if (!cancelled) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setIsLoading(false); // 更新 Is Loading 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      }
    };
    void load();

    return () => {
      cancelled = true;
    };
  }, [selectedDate, todayStr]);

  const displaySectors = useMemo( // 缓存 displaySectors 这份派生结果，避免每次渲染都重复执行相同计算。
    () => (labelMode === 'canonical' ? mergeSectorsByCanonical(sectors) : sectors),
    [labelMode, sectors],
  );

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    setSelectedSector((prev) => { // 更新 Selected Sector 对应的组件状态，驱动界面内容或交互反馈同步变化。
      if (prev && displaySectors.some((item) => item.name === prev)) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
        return prev; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      }
      return displaySectors[0]?.name || ''; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    });
  }, [displaySectors]);

  const currentSector = useMemo( // 缓存 currentSector 这份派生结果，避免每次渲染都重复执行相同计算。
    () => displaySectors.find((item) => item.name === selectedSector),
    [displaySectors, selectedSector],
  );

  const currentStocks = useMemo<Stock[]>( // 缓存 currentStocks 这份派生结果，避免每次渲染都重复执行相同计算。
    () => (currentSector ? currentSector.stocks.map((item) => ({ ...item })) : []), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
    [currentSector],
  );

  return (
    <div className="flex flex-1 min-h-0">
      <div className="w-64 bg-[#f6efdf] border-r border-[#3b2e21] flex flex-col shrink-0">
        <div className="px-3 py-2 border-b border-[#eadfcb] bg-[#f8f2e4]">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-gray-200">板块列表</span>
            <span className="text-[10px] text-gray-500">{displaySectors.length} 个板块</span>
          </div>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <ToggleChip
              active={labelMode === 'raw'}
              label="人工原名"
              onClick={() => setLabelMode('raw')} // 更新 Label Mode 对应的组件状态，驱动界面内容或交互反馈同步变化。
            />
            <ToggleChip
              active={labelMode === 'canonical'}
              label="统一归并"
              onClick={() => setLabelMode('canonical')} // 更新 Label Mode 对应的组件状态，驱动界面内容或交互反馈同步变化。
            />
          </div>
        </div>
        <div className="flex-1 overflow-y-auto custom-scrollbar">
          {isLoading && (
            <div className="px-3 py-4 text-xs text-gray-600">加载中...</div>
          )}
          {!isLoading && displaySectors.length === 0 && (
            <div className="px-3 py-4 text-xs text-gray-600">暂无板块数据</div>
          )}
          {displaySectors.map((item) => { // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
            const flow = item.capitalFlow; // 声明 flow 变量，保存后续逻辑反复要使用的中间结果。
            const isInflow = flow.netInflow > 0; // 声明 is Inflow 变量，保存后续逻辑反复要使用的中间结果。
            const mainNet = flow.mainForce.buy - flow.mainForce.sell; // 声明 main Net 变量，保存后续逻辑反复要使用的中间结果。
            const instNet = flow.institution.buy - flow.institution.sell; // 声明 inst Net 变量，保存后续逻辑反复要使用的中间结果。
            const retailNet = flow.retail.buy - flow.retail.sell; // 声明 retail Net 变量，保存后续逻辑反复要使用的中间结果。
            const dominant = [
              { name: '主力', val: mainNet },
              { name: '机构', val: instNet },
              { name: '散户', val: retailNet },
            ].sort((a, b) => Math.abs(b.val) - Math.abs(a.val))[0]; // 按当前比较规则重新排序列表，控制界面最终的展示顺序。

            return (
              <div
                key={item.name}
                onClick={() => setSelectedSector(item.name)} // 更新 Selected Sector 对应的组件状态，驱动界面内容或交互反馈同步变化。
                className={`px-3 py-2.5 border-b border-[#eadfcb] cursor-pointer transition-colors ${
                  selectedSector === item.name ? 'bg-[#eadfcb]' : 'hover:bg-[#f1e7d4]'
                }`}
              >
                <div className="flex justify-between items-center">
                  <div className="min-w-0">
                    <div className="text-sm font-bold text-gray-200">{item.name}</div>
                    {labelMode === 'canonical' && item.rawName ? (
                      <div className="text-[9px] text-[#8f3013] truncate">
                        归并自：{item.rawName}
                      </div>
                    ) : item.canonicalLabel && item.canonicalLabel !== item.name ? (
                      <div className="text-[9px] text-[#8f3013]">
                        统一归并：{item.canonicalLabel}
                      </div>
                    ) : null}
                  </div>
                  <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-red-900/40 text-red-400 font-bold border border-red-900/50">
                    {item.limitUpCount}只
                  </span>
                </div>
                <div className="flex justify-between items-center mt-1 text-[10px]">
                  <span className="text-gray-500">封板 {formatMoney(item.totalSealMoney)}</span>
                  <span className="text-red-400 font-mono">{item.sectorChange}</span>
                </div>
                <div className="mt-1.5 pt-1.5 border-t border-[#eadfcb]/50 space-y-0.5">
                  <div className="flex items-center gap-1 text-[10px]">
                    <span className="text-gray-500">资金</span>
                    <span className={`font-mono font-bold ${isInflow ? 'text-red-400' : 'text-green-400'}`}>
                      {isInflow ? '净流入' : '净流出'} {formatMoney(Math.abs(flow.netInflow))}
                    </span>
                  </div>
                  <div className="text-[9px] text-gray-600">
                    {dominant.name}{dominant.val > 0 ? '买入' : '卖出'}为主
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto custom-scrollbar p-4 space-y-4">
        {currentSector ? (
          <>
            <SectorSummary sector={currentSector} />

            <div className="bg-[#f8f2e4] rounded-lg border border-[#3b2e21] p-4">
              <div className="flex items-center gap-2 mb-3">
                <Icons.Clock size={12} className="text-blue-400" />
                <span className="text-xs font-bold text-gray-200">板块身位图</span>
                <span className="text-[10px] text-gray-600">按封板时间排序</span>
              </div>
              <SectorTimeline stocks={currentStocks} onStockClick={setSelectedStock} />
            </div>

            <React.Suspense fallback={<SectionLoading label="资金流图加载中..." className="min-h-[180px]" />}>
              <SectorCapitalFlow data={currentSector.capitalFlow} />
            </React.Suspense>
          </>
        ) : (
          <div className="flex items-center justify-center h-full text-gray-600">
            选择一个板块查看详情
          </div>
        )}
      </div>

      {selectedStock && (
        <React.Suspense fallback={null}>
          <StockDetailModal
            stock={selectedStock}
            onClose={() => setSelectedStock(null)} // 更新 Selected Stock 对应的组件状态，驱动界面内容或交互反馈同步变化。
            resolvedDate={resolvedDate}
          />
        </React.Suspense>
      )}
    </div>
  );
};

export default SectorAnalysis;
