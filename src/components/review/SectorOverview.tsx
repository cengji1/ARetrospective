/*
 * 文件说明：板块总览组件。
 * 作用：服务于涨停复盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useEffect, useMemo, useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import type { Stock } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import {
  fetchJiuyanAction,
  fetchSectors,
  type JiuyanActionBoard,
  type JiuyanActionSnapshot,
  type JiuyanActionStock,
  type SectorDetail,
} from '../../services/analysisService';
import { shouldUseMock } from '../../services/apiClient'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { formatMoney } from '../../utils/format'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import SectorTimeline from './SectorTimeline'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

type LabelMode = 'raw' | 'canonical';
type BoardSourceLabel = '人工板块' | '本地归并';
type SectorDisplayStock = Stock;

interface SectorOverviewProps {
  date: string;
  stocks: Stock[];
  onStockClick?: (stock: Stock) => void;
}

interface SectorGroup {
  name: string;
  rawNames: string[];
  canonicalKey: string;
  canonicalLabel: string;
  stocks: SectorDisplayStock[];
  totalSeal: number;
  leader: SectorDisplayStock;
  catalyst: string;
  topicReason?: string;
  sourceLabel: BoardSourceLabel;
}

interface ManualSnapshotMeta {
  sourceUrl: string;
  diagramUrl: string;
  fetchedAt: string;
  boardCount: number;
  stockCount: number;
}

function sortStocks(list: SectorDisplayStock[]): SectorDisplayStock[] { // 定义 sortStocks 函数，把当前这段处理逻辑封装成可复用入口。
  return [...list].sort((left, right) => { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    if (left.board !== right.board) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return right.board - left.board; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }
    return left.sealTime.localeCompare(right.sealTime); // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  });
}

function mergeConcepts(left: string[], right: string[]): string[] { // 定义 mergeConcepts 函数，把当前这段处理逻辑封装成可复用入口。
  return Array.from(new Set([...left, ...right].filter(Boolean))); // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function mergeSectorStocks(
  existing: SectorDisplayStock | undefined,
  incoming: SectorDisplayStock,
): SectorDisplayStock {
  if (!existing) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return incoming; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }

  const existingDetailLength =
    (existing.analysis?.length || 0) + (existing.reason?.length || 0);
  const incomingDetailLength =
    (incoming.analysis?.length || 0) + (incoming.reason?.length || 0);
  const preferred = incomingDetailLength >= existingDetailLength ? incoming : existing; // 声明 preferred 变量，保存后续逻辑反复要使用的中间结果。
  const fallback = preferred === incoming ? existing : incoming; // 声明 fallback 变量，保存后续逻辑反复要使用的中间结果。

  return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    ...fallback,
    ...preferred,
    concepts: mergeConcepts(existing.concepts, incoming.concepts),
    analysis: preferred.analysis || fallback.analysis,
    analysisTitle: preferred.analysisTitle || fallback.analysisTitle,
    articleUrl: preferred.articleUrl || fallback.articleUrl,
    boardHint: preferred.boardHint || fallback.boardHint,
    reason:
      preferred.reason.length >= fallback.reason.length
        ? preferred.reason
        : fallback.reason,
  };
}

function buildFallbackSectors(stocks: Stock[]): SectorGroup[] { // 定义 buildFallbackSectors 函数，把当前这段处理逻辑封装成可复用入口。
  const groups = new Map<string, SectorDisplayStock[]>(); // 声明 groups 变量，保存后续逻辑反复要使用的中间结果。

  stocks.forEach((stock) => {
    const concept = stock.concepts[0]; // 声明 concept 变量，保存后续逻辑反复要使用的中间结果。
    if (!concept) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }
    if (!groups.has(concept)) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      groups.set(concept, []);
    }
    groups.get(concept)!.push(stock);
  });

  return Array.from(groups.entries()) // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    .map<SectorGroup>(([name, list]) => {
      const sorted = sortStocks(list); // 声明 sorted 变量，保存后续逻辑反复要使用的中间结果。
      return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
        name,
        rawNames: [name],
        canonicalKey: name,
        canonicalLabel: name,
        stocks: sorted,
        totalSeal: list.reduce((sum, stock) => sum + stock.sealMoney, 0),
        leader: sorted[0]!,
        catalyst: sorted[0]?.reason || '',
        sourceLabel: '本地归并' as const,
      };
    })
    .sort((left, right) => right.stocks.length - left.stocks.length); // 按当前比较规则重新排序列表，控制界面最终的展示顺序。
}

function normalizeSectors(rows: SectorDetail[]): SectorGroup[] { // 定义 normalizeSectors 函数，把当前这段处理逻辑封装成可复用入口。
  return rows // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    .filter((sector) => sector.stocks.length > 0) // 按当前条件过滤列表，只保留后续界面需要展示的那部分数据。
    .map<SectorGroup>((sector) => {
      const sorted = sortStocks(sector.stocks); // 声明 sorted 变量，保存后续逻辑反复要使用的中间结果。
      const rawName = sector.rawName || sector.name; // 声明 raw Name 变量，保存后续逻辑反复要使用的中间结果。
      const canonicalLabel = sector.canonicalLabel || sector.name; // 声明 canonical Label 变量，保存后续逻辑反复要使用的中间结果。
      const sourceLabel: BoardSourceLabel =
        sector.sourceType === 'jiuyan_action' || sector.sourceType === 'jiuyang_action'
          ? '人工板块'
          : '本地归并';
      return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
        name: sector.name,
        rawNames: [rawName],
        canonicalKey: sector.canonicalKey || canonicalLabel,
        canonicalLabel,
        stocks: sorted,
        totalSeal: sector.stocks.reduce((sum, stock) => sum + stock.sealMoney, 0),
        leader: sorted[0]!,
        catalyst: sector.catalyst || sector.logic || sorted[0]?.reason || '',
        topicReason: sector.logic || sector.catalyst || undefined,
        sourceLabel,
      };
    })
    .sort((left, right) => right.stocks.length - left.stocks.length); // 按当前比较规则重新排序列表，控制界面最终的展示顺序。
}

function parseBoardHint(boardHint: string): number { // 定义 parseBoardHint 函数，把当前这段处理逻辑封装成可复用入口。
  if (!boardHint) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return 0; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  if (boardHint.includes('首板')) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return 1; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  const matches = Array.from(boardHint.matchAll(/(\d+)板/g)); // 声明 matches 变量，保存后续逻辑反复要使用的中间结果。
  if (matches.length === 0) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return 0; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  return Number(matches[matches.length - 1][1]); // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function parsePctChange(value: string): number { // 定义 parsePctChange 函数，把当前这段处理逻辑封装成可复用入口。
  const normalized = String(value || '').replace('%', '').trim(); // 声明 normalized 变量，保存后续逻辑反复要使用的中间结果。
  const parsed = Number(normalized); // 声明 parsed 变量，保存后续逻辑反复要使用的中间结果。
  return Number.isFinite(parsed) ? parsed : 0; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function buildReason(row: JiuyanActionStock, fallbackReason = ''): string { // 定义 buildReason 函数，把当前这段处理逻辑封装成可复用入口。
  const merged = [row.analysisTitle, row.analysis].filter(Boolean).join('\n'); // 按当前条件过滤列表，只保留后续界面需要展示的那部分数据。
  return fallbackReason || merged; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function mergeStockWithJiuyan(
  boardName: string,
  row: JiuyanActionStock,
  baseStock?: Stock,
): SectorDisplayStock {
  const mergedReason = buildReason(row, baseStock?.reason || ''); // 声明 merged Reason 变量，保存后续逻辑反复要使用的中间结果。
  const inferredBoard = parseBoardHint(row.boardHint); // 声明 inferred Board 变量，保存后续逻辑反复要使用的中间结果。
  const resolvedTime = row.limitTime || baseStock?.sealTime || '--:--:--'; // 声明 resolved Time 变量，保存后续逻辑反复要使用的中间结果。

  if (!baseStock) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      code: row.code,
      name: row.name,
      limitPct: parsePctChange(row.pctChange),
      price: row.latestPrice || '--',
      amount: 0,
      floatVal: 0,
      totalVal: 0,
      turnover: 0,
      sealMoney: 0,
      firstTime: resolvedTime,
      sealTime: resolvedTime,
      openCount: 0,
      board: inferredBoard,
      concepts: [boardName],
      reason: mergedReason,
      analysisTitle: row.analysisTitle,
      analysis: row.analysis,
      boardHint: row.boardHint,
      articleUrl: row.articleUrl,
    };
  }

  const concepts = baseStock.concepts.includes(boardName)
    ? baseStock.concepts
    : [boardName, ...baseStock.concepts];

  return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    ...baseStock,
    price: row.latestPrice || baseStock.price,
    limitPct: parsePctChange(row.pctChange) || baseStock.limitPct,
    firstTime: baseStock.firstTime || resolvedTime,
    sealTime: resolvedTime,
    board: baseStock.board || inferredBoard,
    concepts,
    reason: mergedReason,
    analysisTitle: row.analysisTitle,
    analysis: row.analysis,
    boardHint: row.boardHint,
    articleUrl: row.articleUrl,
  };
}

function normalizeJiuyanBoards(
  snapshot: JiuyanActionSnapshot,
  stockMap: Map<string, Stock>,
): SectorGroup[] {
  return snapshot.boards // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    .flatMap((board: JiuyanActionBoard): SectorGroup[] => {
      const boardStocks = sortStocks(
        board.stocks.map((row) => // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
          mergeStockWithJiuyan(board.name, row, stockMap.get(row.code)),
        ),
      );
      if (boardStocks.length === 0) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
        return []; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      }
      return [{ // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
        name: board.name,
        rawNames: [board.name],
        canonicalKey: board.canonicalKey || board.name,
        canonicalLabel: board.canonicalLabel || board.name,
        stocks: boardStocks,
        totalSeal: boardStocks.reduce((sum, stock) => sum + stock.sealMoney, 0),
        leader: boardStocks[0]!,
        catalyst:
          board.topicReason ||
          boardStocks[0]?.analysisTitle ||
          boardStocks[0]?.reason ||
          '',
        topicReason: board.topicReason || undefined,
        sourceLabel: '人工板块' as const,
      }];
    })
    .sort((left, right) => right.stocks.length - left.stocks.length); // 按当前比较规则重新排序列表，控制界面最终的展示顺序。
}

function buildMergedTopicReason(group: { // 定义 buildMergedTopicReason 函数，把当前这段处理逻辑封装成可复用入口。
  rawNames: string[];
  topicReasons: string[];
}): string {
  const rawLabel = group.rawNames.join(' / '); // 声明 raw Label 变量，保存后续逻辑反复要使用的中间结果。
  const reasons = group.topicReasons.filter(Boolean); // 按当前条件过滤列表，只保留后续界面需要展示的那部分数据。
  if (reasons.length === 0) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return group.rawNames.length > 1 ? `归并自：${rawLabel}` : ''; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  if (reasons.length === 1) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return group.rawNames.length > 1 ? `归并自：${rawLabel}\n${reasons[0]}` : reasons[0]; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  return `归并自：${rawLabel}\n${reasons.slice(0, 2).join('\n\n')}`; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function mergeSectorGroupsByCanonical(groups: SectorGroup[]): SectorGroup[] { // 定义 mergeSectorGroupsByCanonical 函数，把当前这段处理逻辑封装成可复用入口。
  const merged = new Map<
    string,
    {
      canonicalKey: string;
      canonicalLabel: string;
      rawNames: Set<string>;
      stocks: Map<string, SectorDisplayStock>;
      topicReasons: string[];
      catalysts: string[];
      sourceLabel: BoardSourceLabel;
    }
  >();

  groups.forEach((group) => {
    const key = group.canonicalKey || group.canonicalLabel || group.name; // 声明 key 变量，保存后续逻辑反复要使用的中间结果。
    if (!merged.has(key)) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      merged.set(key, {
        canonicalKey: key,
        canonicalLabel: group.canonicalLabel || group.name,
        rawNames: new Set<string>(),
        stocks: new Map<string, SectorDisplayStock>(),
        topicReasons: [],
        catalysts: [],
        sourceLabel: group.sourceLabel,
      });
    }

    const bucket = merged.get(key)!; // 声明 bucket 变量，保存后续逻辑反复要使用的中间结果。
    group.rawNames.forEach((rawName) => {
      if (rawName) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
        bucket.rawNames.add(rawName);
      }
    });
    group.stocks.forEach((stock) => {
      bucket.stocks.set(
        stock.code,
        mergeSectorStocks(bucket.stocks.get(stock.code), stock),
      );
    });
    if (group.topicReason) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      bucket.topicReasons.push(group.topicReason);
    }
    if (group.catalyst) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      bucket.catalysts.push(group.catalyst);
    }
    if (group.sourceLabel === '人工板块') { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      bucket.sourceLabel = '人工板块';
    }
  });

  return Array.from(merged.values()) // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    .map<SectorGroup>((group) => {
      const mergedStocks = sortStocks(Array.from(group.stocks.values())); // 声明 merged Stocks 变量，保存后续逻辑反复要使用的中间结果。
      const rawNames = Array.from(group.rawNames); // 声明 raw Names 变量，保存后续逻辑反复要使用的中间结果。
      return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
        name: group.canonicalLabel,
        rawNames,
        canonicalKey: group.canonicalKey,
        canonicalLabel: group.canonicalLabel,
        stocks: mergedStocks,
        totalSeal: mergedStocks.reduce((sum, stock) => sum + stock.sealMoney, 0),
        leader: mergedStocks[0]!,
        catalyst: group.catalysts.find(Boolean) || '',
        topicReason: buildMergedTopicReason({
          rawNames,
          topicReasons: Array.from(new Set(group.topicReasons)),
        }),
        sourceLabel: group.sourceLabel,
      };
    })
    .filter((item) => item.stocks.length > 0) // 按当前条件过滤列表，只保留后续界面需要展示的那部分数据。
    .sort((left, right) => right.stocks.length - left.stocks.length); // 按当前比较规则重新排序列表，控制界面最终的展示顺序。
}

function formatFetchedAt(value: string): string { // 定义 formatFetchedAt 函数，把当前这段处理逻辑封装成可复用入口。
  if (!value) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return '--'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  const date = new Date(value); // 声明 date 变量，保存后续逻辑反复要使用的中间结果。
  if (Number.isNaN(date.getTime())) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return value; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  const month = `${date.getMonth() + 1}`.padStart(2, '0'); // 声明 month 变量，保存后续逻辑反复要使用的中间结果。
  const day = `${date.getDate()}`.padStart(2, '0'); // 声明 day 变量，保存后续逻辑反复要使用的中间结果。
  const hours = `${date.getHours()}`.padStart(2, '0'); // 声明 hours 变量，保存后续逻辑反复要使用的中间结果。
  const minutes = `${date.getMinutes()}`.padStart(2, '0'); // 声明 minutes 变量，保存后续逻辑反复要使用的中间结果。
  return `${month}-${day} ${hours}:${minutes}`; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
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
      className={`rounded-full border px-3 py-1 text-[11px] transition-colors ${
        props.active
          ? 'border-[#8e2a1b] bg-[#fff1e6] text-[#8e2a1b]'
          : 'border-[#d9ccb7] bg-[#fbf6ed] text-[#7a6958] hover:border-[#c29b6c]'
      }`}
    >
      {props.label}
    </button>
  );
}

const SectorOverview: React.FC<SectorOverviewProps> = ({
  date,
  stocks,
  onStockClick,
}) => {
  const [expandedSector, setExpandedSector] = useState<string | null>(null); // 声明 expandedSector 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [remoteSectors, setRemoteSectors] = useState<SectorGroup[]>([]); // 声明 remoteSectors 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [loading, setLoading] = useState(false); // 声明 loading 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [error, setError] = useState(''); // 声明 error 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [labelMode, setLabelMode] = useState<LabelMode>('raw'); // 声明 labelMode 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [manualMeta, setManualMeta] = useState<ManualSnapshotMeta | null>(null); // 声明 manualMeta 状态，用来驱动当前组件对应的界面数据和交互结果。

  const fallbackSectors = useMemo(() => buildFallbackSectors(stocks), [stocks]); // 缓存 fallbackSectors 这份派生结果，避免每次渲染都重复执行相同计算。
  const stockMap = useMemo( // 缓存 stockMap 这份派生结果，避免每次渲染都重复执行相同计算。
    () => new Map(stocks.map((stock) => [stock.code, stock])), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
    [stocks],
  );

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    let disposed = false; // 声明 disposed 变量，用来在后续分支处理中逐步更新这份临时结果。

    setError(''); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setManualMeta(null); // 更新 Manual Meta 对应的组件状态，驱动界面内容或交互反馈同步变化。

    if (shouldUseMock()) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      setRemoteSectors(fallbackSectors); // 更新 Remote Sectors 对应的组件状态，驱动界面内容或交互反馈同步变化。
      return () => {
        disposed = true;
      };
    }

    const load = async () => { // 定义异步函数 load，负责请求数据或执行当前交互对应的业务流程。
      setLoading(true); // 更新 Loading 对应的组件状态，驱动界面内容或交互反馈同步变化。

      try {
        const manual = await fetchJiuyanAction(date); // 等待这一步异步处理完成后，再继续执行后续逻辑。
        if (!disposed && (manual.boards.length > 0 || manual.diagramUrl)) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setManualMeta({ // 更新 Manual Meta 对应的组件状态，驱动界面内容或交互反馈同步变化。
            sourceUrl: manual.sourceUrl,
            diagramUrl: manual.diagramUrl,
            fetchedAt: manual.fetchedAt,
            boardCount: manual.boardCount,
            stockCount: manual.stockCount,
          });
          if (manual.boards.length > 0) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
            setRemoteSectors(normalizeJiuyanBoards(manual, stockMap)); // 更新 Remote Sectors 对应的组件状态，驱动界面内容或交互反馈同步变化。
            return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
          }
        }
      } catch (err) { // 捕获上方异步请求或业务处理过程中抛出的异常。
        if (!disposed) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setError(err instanceof Error ? err.message : '人工板块加载失败'); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      }

      try {
        const rows = await fetchSectors(date); // 等待这一步异步处理完成后，再继续执行后续逻辑。
        if (!disposed) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setRemoteSectors(normalizeSectors(rows)); // 更新 Remote Sectors 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      } catch (err) { // 捕获上方异步请求或业务处理过程中抛出的异常。
        if (!disposed) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setError(err instanceof Error ? err.message : '板块总览加载失败'); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
          setRemoteSectors(fallbackSectors); // 更新 Remote Sectors 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      } finally { // 无论前面的成功或失败结果如何，都在这里收尾清理状态。
        if (!disposed) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setLoading(false); // 更新 Loading 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      }
    };

    void load();

    return () => {
      disposed = true;
    };
  }, [date, fallbackSectors, stockMap]);

  const sourceSectors = remoteSectors.length ? remoteSectors : fallbackSectors; // 声明 source Sectors 变量，保存后续逻辑反复要使用的中间结果。
  const displaySectors = useMemo( // 缓存 displaySectors 这份派生结果，避免每次渲染都重复执行相同计算。
    () =>
      labelMode === 'canonical'
        ? mergeSectorGroupsByCanonical(sourceSectors)
        : sourceSectors,
    [labelMode, sourceSectors],
  );

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (expandedSector && !displaySectors.some((item) => item.name === expandedSector)) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      setExpandedSector(null); // 更新 Expanded Sector 对应的组件状态，驱动界面内容或交互反馈同步变化。
    }
  }, [displaySectors, expandedSector]);

  const headerLabel = manualMeta ? '人工板块优先' : '本地归并回退'; // 声明 header Label 变量，保存后续逻辑反复要使用的中间结果。
  const headerDetail = manualMeta
    ? `韭研公社 ${manualMeta.boardCount} 个板块 / ${manualMeta.stockCount} 只，抓取时间 ${formatFetchedAt(
        manualMeta.fetchedAt,
      )}${manualMeta.diagramUrl ? '，含涨停简图' : ''}`
    : `当前展示 ${displaySectors.length} 个聚合板块`;

  return (
    <div className="h-full space-y-3 overflow-y-auto custom-scrollbar p-4">
      <div className="rounded-[20px] border border-[#d9ccb7] bg-[#fbf6ed] px-4 py-4 shadow-[0_12px_28px_rgba(56,35,20,0.06)]">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2 text-[12px] font-semibold text-[#5f4a37]">
              <Icons.Zap size={14} className="text-[#8e2a1b]" />
              <span>{headerLabel}</span>
              {manualMeta ? (
                <span className="rounded-full border border-[#d3b590] bg-[#fff1e6] px-2 py-0.5 text-[10px] text-[#8f3013]">
                  韭研公社
                </span>
              ) : null}
            </div>
            <div className="text-[12px] leading-5 text-[#6d5844]">{headerDetail}</div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-[11px] text-[#7a6958]">显示方式</span>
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

          {manualMeta?.sourceUrl ? (
            <a
              href={manualMeta.sourceUrl}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 rounded-full border border-[#d9ccb7] px-3 py-1 text-[11px] text-[#7a6958] transition-colors hover:border-[#8e2a1b] hover:text-[#8e2a1b]"
            >
              查看来源
              <Icons.ArrowUpRight size={12} />
            </a>
          ) : null}
        </div>

        {loading ? (
          <div className="mt-3 text-[11px] text-[#7a6958]">正在刷新 {date} 板块...</div>
        ) : null}

        {error ? (
          <div className="mt-3 rounded-xl border border-[#f5c2c7] bg-[#fff5f5] px-3 py-2 text-[11px] text-[#b42318]">
            {manualMeta
              ? `人工板块加载存在告警：${error}`
              : `已回退到本地归并：${error}`}
          </div>
        ) : null}
      </div>

      {manualMeta?.diagramUrl ? (
        <div className="overflow-hidden rounded-[20px] border border-[#d9ccb7] bg-[#fbf6ed] shadow-[0_12px_28px_rgba(56,35,20,0.06)]">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#eadfcb] px-4 py-3">
            <div>
              <div className="text-[13px] font-semibold text-[#5f4a37]">韭研公社涨停简图</div>
              <div className="mt-1 text-[11px] text-[#7a6958]">
                保留在原 review 子界面里查看，不单独拆页面。
              </div>
            </div>
            <a
              href={manualMeta.diagramUrl}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 rounded-full border border-[#d9ccb7] px-3 py-1 text-[11px] text-[#7a6958] transition-colors hover:border-[#8e2a1b] hover:text-[#8e2a1b]"
            >
              打开原图
              <Icons.ArrowUpRight size={12} />
            </a>
          </div>
          <div className="bg-[#f8f2e4] p-3">
            <img
              src={manualMeta.diagramUrl}
              alt={`${date} 韭研公社涨停简图`}
              className="w-full rounded-[16px] border border-[#eadfcb] bg-white object-contain"
              loading="lazy"
            />
          </div>
        </div>
      ) : null}

      {displaySectors.map((sector) => { // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
        const isExpanded = expandedSector === sector.name; // 声明 is Expanded 变量，保存后续逻辑反复要使用的中间结果。
        const displayReason = sector.topicReason || sector.catalyst; // 声明 display Reason 变量，保存后续逻辑反复要使用的中间结果。

        return (
          <div key={`${labelMode}:${sector.name}`}>
            <div
              onClick={() => setExpandedSector(isExpanded ? null : sector.name)} // 更新 Expanded Sector 对应的组件状态，驱动界面内容或交互反馈同步变化。
              className={`cursor-pointer rounded-[18px] border px-4 py-3 transition-all ${
                isExpanded
                  ? 'border-[#c29b6c] bg-[#efe2cf] shadow-[0_10px_24px_rgba(56,35,20,0.08)]'
                  : 'border-[#dbc8ad] bg-[#f8f2e4] hover:border-[#c29b6c] hover:bg-[#f2e7d6]'
              }`}
            >
              <div className="flex items-center gap-3">
                <div className={`transition-transform ${isExpanded ? 'rotate-90' : ''}`}>
                  <Icons.ChevronDown size={14} className="text-[#8e2a1b]" />
                </div>
                <span className="text-[18px] font-semibold text-[#2f2318]">
                  {sector.name}
                </span>
                <span className="rounded-full border border-[#efb18f] bg-[#fff1e6] px-2 py-0.5 text-[11px] font-semibold text-[#8f3013]">
                  {sector.stocks.length} 只涨停
                </span>
                <span
                  className={`rounded-full border px-2 py-0.5 text-[10px] ${
                    sector.sourceLabel === '人工板块'
                      ? 'border-[#d3b590] bg-[#fff7ea] text-[#8f3013]'
                      : 'border-[#cbb89d] bg-[#eadfcb] text-[#6b4f33]'
                  }`}
                >
                  {sector.sourceLabel}
                </span>
                <span className="text-[11px] text-[#7a6958]">
                  封单 <span className="font-semibold text-[#b42318]">{formatMoney(sector.totalSeal)}</span>
                </span>
                <span className="ml-auto text-[11px] text-[#7a6958]">
                  龙头 <span className="font-semibold text-[#2f2318]">{sector.leader.name}</span>
                </span>
              </div>

              {labelMode === 'canonical' && sector.rawNames.length > 0 ? (
                <div className="ml-7 mt-2 flex flex-wrap items-center gap-2">
                  <span className="text-[11px] text-[#7a6958]">归并自</span>
                  {sector.rawNames.map((rawName) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                    <span
                      key={`${sector.name}-${rawName}`}
                      className="rounded-full border border-[#d9ccb7] bg-[#fbf6ed] px-2 py-0.5 text-[10px] text-[#6d5844]"
                    >
                      {rawName}
                    </span>
                  ))}
                </div>
              ) : null}

              {displayReason ? (
                <div className="ml-7 mt-2 text-[12px] leading-5 text-[#6d5844]">
                  <span className="mr-2 font-semibold text-[#8f3013]">
                    {sector.topicReason ? '板块综述' : '驱动'}
                  </span>
                  {displayReason}
                </div>
              ) : null}
            </div>

            {isExpanded ? (
              <div className="mt-2 rounded-[18px] border border-[#dbc8ad] bg-[#f8f2e4] p-4 shadow-[0_10px_22px_rgba(56,35,20,0.06)]">
                {sector.topicReason ? (
                  <div className="mb-4 rounded-[16px] border border-[#d9ccb7] bg-[#fffaf1] px-4 py-3">
                    <div className="text-[11px] font-semibold tracking-[0.18em] text-[#a38363]">
                      板块解析
                    </div>
                    <div className="mt-2 whitespace-pre-line text-[13px] leading-6 text-[#5a4634]">
                      {sector.topicReason}
                    </div>
                  </div>
                ) : null}

                <div className="rounded-[16px] border border-[#dbc8ad] bg-[#fbf6ed] px-3 py-3">
                  <div className="mb-3 flex items-center justify-between gap-3 border-b border-[#eadfcb] pb-2">
                    <div className="flex items-center gap-2 text-[12px] font-semibold text-[#5f4a37]">
                      <Icons.Clock size={13} className="text-[#8e2a1b]" />
                      <span>{sector.name} 封板时间轴</span>
                    </div>
                    <span className="text-[11px] text-[#7a6958]">{sector.sourceLabel}</span>
                  </div>

                  <SectorTimeline
                    stocks={sector.stocks}
                    onStockClick={(stock) => onStockClick?.(stock)}
                  />

                  <div className="mt-3 rounded-[14px] border border-dashed border-[#d9ccb7] bg-[#fffaf1] px-3 py-2 text-[11px] leading-5 text-[#6d5844]">
                    点击时间轴中的个股，弹窗会直接展示该股的完整解析、交易结构和原文入口。
                  </div>
                </div>
              </div>
            ) : null}
          </div>
        );
      })}
    </div>
  );
};

export default SectorOverview;
