/*
 * 文件说明：题材看板视图组件。
 * 作用：服务于涨停复盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useEffect, useMemo, useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import type {
  Stock,
  StockThemeBattle,
  StockThemeBattleLeg,
  StockThemeBoardGroup,
  StockThemeBoardSnapshot,
  StockThemeBoardStock,
} from '../../types/stock';
import { fetchStockThemeBoard } from '../../services/themeAnalysisService'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { shouldUseMock } from '../../services/apiClient'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface StockThemeBoardViewProps {
  date: string;
  stocks: Stock[];
  onStockClick: (stock: Stock) => void;
}

interface BattleThemeLayout {
  battle: StockThemeBattle;
  leadGroups: StockThemeBoardGroup[];
  diffusionGroups: StockThemeBoardGroup[];
  parallelGroups: StockThemeBoardGroup[];
}

interface ThemeSectionConfig {
  title: string;
  groups: StockThemeBoardGroup[];
  summary: string;
  emptyText: string;
}

const T = {
  title: '\u0041\u0049\u677f\u5757\u5206\u6790',
  subtitle: '\u5148\u770b\u4eca\u65e5\u7ed3\u8bba\uff0c\u518d\u805a\u7126\u4e00\u4e2a\u70ed\u70b9\u65b9\u5411\u5c55\u5f00\u590d\u76d8\u3002',
  noLeader: '\u6682\u65e0\u660e\u786e\u9f99\u5934',
  noDirection: '\u5f53\u5929\u6682\u65e0\u660e\u786e\u70ed\u70b9\u65b9\u5411\uff0c\u53ef\u4ee5\u5148\u770b\u53f3\u4fa7\u8865\u5145\u89c2\u5bdf\u3002',
  focusDirection: '\u6700\u5f3a\u65b9\u5411',
  focusLeader: '\u9f99\u5934\u4ee3\u8868\u80a1',
  dayTopology: '\u65e5\u5185\u683c\u5c40',
  highestBoard: '\u6700\u9ad8\u677f',
  pendingStocks: '\u5f85\u786e\u8ba4\u7968',
  directionNav: '\u65b9\u5411\u5bfc\u822a',
  sidePanel: '\u8865\u5145\u89c2\u5bdf',
  events: '\u4e8b\u4ef6\u9a71\u52a8',
  looseThemes: '\u72ec\u7acb\u4e3b\u9898',
  uncertainStocks: '\u5f85\u786e\u8ba4\u4e2a\u80a1',
  lead: '\u4e3b\u653b\u5206\u652f',
  diffusion: '\u6269\u6563\u5206\u652f',
  parallel: '\u5e76\u884c\u5206\u652f',
  noLead: '\u6682\u65e0\u660e\u786e\u4e3b\u653b\u5206\u652f',
  noDiffusion: '\u6682\u65e0\u660e\u786e\u6269\u6563\u5206\u652f',
  noParallel: '\u6682\u65e0\u660e\u663e\u5e76\u884c\u5206\u652f',
  known: '\u5df2\u786e\u8ba4',
  emerging: '\u65b0\u5174',
  uncertain: '\u5f85\u786e\u8ba4',
  leader: '\u9f99\u5934',
  core: '\u4e2d\u519b',
  elastic: '\u5f39\u6027',
  lateFollower: '\u540e\u6392',
  isolated: '\u72ec\u7acb\u5f02\u52a8',
  pureMainline: '\u7eaf\u4e3b\u7ebf',
  linked: '\u8054\u52a8',
  event: '\u4e8b\u4ef6',
  firstSeal: '\u9996\u5c01',
  dealAmount: '\u6210\u4ea4\u989d',
  firstBoard: '\u9996\u677f',
  manualBoardSource: '\u4eba\u5de5\u677f\u5757\u6e90',
  manualBoardReason: '\u677f\u5757\u50ac\u5316',
  sourceLayer: '\u6536\u76d8\u4e8b\u5b9e\u5c42',
  footer: '\u70ed\u70b9\u65b9\u5411\u3001\u4e3b\u9898\u5f52\u56e0\u548c\u5f85\u786e\u8ba4\u7968\u5747\u53ea\u4f7f\u7528\u6536\u76d8\u540e\u4e8b\u5b9e\u5c42\u6570\u636e\u3002',
  orderFallback: '\u6392\u5e8f\u53e3\u5f84\u5f85\u786e\u8ba4',
};

const ROLE_LABELS: Record<string, string> = {
  leader: T.leader,
  core: T.core,
  elastic: T.elastic,
  late_follower: T.lateFollower,
  isolated: T.isolated,
};

const MEMBER_LABELS: Record<string, string> = {
  pure_mainline: T.pureMainline,
  linked: T.linked,
  event: T.event,
};

function formatAmount(value: number): string { // 定义 formatAmount 函数，把当前这段处理逻辑封装成可复用入口。
  if (!Number.isFinite(value) || value <= 0) return '--'; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  return `${value.toFixed(value >= 100 ? 0 : 2)}\u4ebf`; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function formatYi(value: number): string { // 定义 formatYi 函数，把当前这段处理逻辑封装成可复用入口。
  if (!Number.isFinite(value) || value <= 0) return '--'; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  const yi = value / 100000000; // 声明 yi 变量，保存后续逻辑反复要使用的中间结果。
  return `${yi.toFixed(yi >= 10 ? 1 : 2)}\u4ebf`; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function truncate(value: string, max = 72): string { // 定义 truncate 函数，把当前这段处理逻辑封装成可复用入口。
  const text = String(value || '').trim(); // 声明 text 变量，保存后续逻辑反复要使用的中间结果。
  return text.length <= max ? text : `${text.slice(0, max)}...`; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function statusText(status: string): string { // 定义 statusText 函数，把当前这段处理逻辑封装成可复用入口。
  if (status === 'known') return T.known; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (status === 'emerging') return T.emerging; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  return T.uncertain; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function statusClassName(status: string): string { // 定义 statusClassName 函数，把当前这段处理逻辑封装成可复用入口。
  if (status === 'known') return 'bg-[#eefaf7] text-[#0f766e]'; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (status === 'emerging') return 'bg-[#fff7df] text-[#9a6700]'; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  return 'bg-[#f2f4f7] text-[#4b5563]'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function lensClassName(value: string): string { // 定义 lensClassName 函数，把当前这段处理逻辑封装成可复用入口。
  if (value === '\u53d9\u4e8b\u5165\u53e3') return 'bg-[#fff1e6] text-[#8f3013]'; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (value === '\u8d44\u4ea7\u627f\u8f7d\u6bb5') return 'bg-[#eef4ff] text-[#355da8]'; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (value === '\u53d9\u4e8b\u6536\u655b') return 'bg-[#eefaf7] text-[#0f766e]'; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (value === '\u8868\u5c42\u8054\u52a8') return 'bg-[#fff7df] text-[#9a6700]'; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  return 'bg-[#f2f4f7] text-[#4b5563]'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function manualBoardSourceLabel(value: string): string { // 定义 manualBoardSourceLabel 函数，把当前这段处理逻辑封装成可复用入口。
  if (value === 'jiuyan_action') return '\u97ed\u7814\u516c\u793e'; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  return value || '--'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function preferredThemeReason(theme: StockThemeBoardGroup): string { // 定义 preferredThemeReason 函数，把当前这段处理逻辑封装成可复用入口。
  return theme.manualBoardReason || theme.catalystSummary || '\u6682\u65e0\u50ac\u5316\u8bf4\u660e\u3002'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function preferredBattleReason(battle: StockThemeBattle): string { // 定义 preferredBattleReason 函数，把当前这段处理逻辑封装成可复用入口。
  return battle.manualBoardReason || battle.summarySentence || '\u6682\u65e0\u65b9\u5411\u603b\u7ed3\u3002'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function collectThemeKeysFromLeg(leg: StockThemeBattleLeg | null): string[] { // 定义 collectThemeKeysFromLeg 函数，把当前这段处理逻辑封装成可复用入口。
  return leg?.themeKeys || []; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function collectThemeKeysFromLegs(legs: StockThemeBattleLeg[]): string[] { // 定义 collectThemeKeysFromLegs 函数，把当前这段处理逻辑封装成可复用入口。
  return legs.flatMap((leg) => leg.themeKeys || []); // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function buildBattleThemeLayouts(snapshot: StockThemeBoardSnapshot): { layouts: BattleThemeLayout[]; unassignedThemes: StockThemeBoardGroup[] } { // 定义 buildBattleThemeLayouts 函数，把当前这段处理逻辑封装成可复用入口。
  const themeMap = new Map(snapshot.themes.map((theme) => [theme.themeKey, theme])); // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
  const assigned = new Set<string>(); // 声明 assigned 变量，保存后续逻辑反复要使用的中间结果。
  const resolve = (keys: string[]) => keys.flatMap((key) => { // 定义 resolve 这段可复用处理逻辑，集中处理当前组件的业务行为。
    if (!key || assigned.has(key)) return []; // 判断当前条件是否成立，再决定是否进入后续处理分支。
    const group = themeMap.get(key); // 声明 group 变量，保存后续逻辑反复要使用的中间结果。
    if (!group) return []; // 判断当前条件是否成立，再决定是否进入后续处理分支。
    assigned.add(key);
    return [group]; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  });
  const layouts = snapshot.battles.map((battle) => ({ // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
    battle,
    leadGroups: resolve(collectThemeKeysFromLeg(battle.leadLeg)),
    diffusionGroups: resolve(collectThemeKeysFromLegs(battle.diffusionLegs)),
    parallelGroups: resolve(collectThemeKeysFromLegs(battle.parallelLegs)),
  }));
  return { layouts, unassignedThemes: snapshot.themes.filter((theme) => !assigned.has(theme.themeKey)) }; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function buildMockSnapshot(date: string, stocks: Stock[]): StockThemeBoardSnapshot { // 定义 buildMockSnapshot 函数，把当前这段处理逻辑封装成可复用入口。
  const rows: StockThemeBoardStock[] = stocks.slice(0, Math.min(6, stocks.length)).map((stock, index) => ({ // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
    code: stock.code,
    name: stock.name,
    board: stock.board,
    amount: stock.amount,
    floatVal: stock.floatVal,
    firstTime: stock.firstTime,
    sealTime: stock.sealTime,
    openCount: stock.openCount,
    reason: stock.reason,
    concepts: stock.concepts,
    themeStatus: 'known',
    primaryThemeKey: 'mock_theme',
    primaryThemeLabel: stock.concepts[0] || '\u6837\u4f8b\u65b9\u5411',
    parentThemeKey: '',
    parentThemeLabel: '',
    confidence: 0.7,
    timingRole: ['leader', 'core', 'elastic', 'late_follower', 'isolated'][Math.min(index, 4)],
    leaderStatus: 'clear_leader',
    leaderCode: stocks[0]?.code || '',
    leaderName: stocks[0]?.name || '',
    leaderFirstTime: stocks[0]?.firstTime || '',
    coreEligible: index < 3,
    companyEvidenceScore: 70,
    marketConfirmationScore: 74,
    themeAlignmentScore: 72,
    themeNote: stock.reason || '\u6837\u4f8b\u5f52\u56e0\u8bf4\u660e',
    displayThemeKey: 'mock_theme',
    displayThemeLabel: stock.concepts[0] || '\u6837\u4f8b\u65b9\u5411',
    memberTier: index < 4 ? 'pure_mainline' : 'linked',
    driverEvidence: [],
  }));
  const label = rows[0]?.displayThemeLabel || '\u6837\u4f8b\u65b9\u5411'; // 声明 label 变量，保存后续逻辑反复要使用的中间结果。
  const theme: StockThemeBoardGroup = {
    groupKey: 'mock_theme',
    themeKey: 'mock_theme',
    themeLabel: label,
    groupKind: 'display_theme',
    themeStatus: 'known',
    parentThemeKey: '',
    parentThemeLabel: '',
    dominantParentLabels: [],
    catalystType: '\u6837\u4f8b\u50ac\u5316',
    catalystSummary: '\u7528\u4e8e\u672c\u5730\u793a\u4f8b\u5c55\u793a\u7684\u70ed\u70b9\u65b9\u5411\u3002',
    catalystTags: [],
    manualBoardName: '',
    manualBoardReason: '',
    themeHeatScore: 90,
    stockCount: rows.length,
    coreStockCount: Math.min(3, rows.length),
    maxBoard: Math.max(...rows.map((item) => item.board), 0), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
    firstLimitTime: rows[0]?.firstTime || '',
    leaderCode: rows[0]?.code || '',
    leaderName: rows[0]?.name || '',
    leaderFirstTime: rows[0]?.firstTime || '',
    leaderStatus: 'clear_leader',
    memberCounts: { pure_mainline: Math.min(4, rows.length), linked: Math.max(rows.length - 4, 0), event: 0 },
    roleCounts: { leader: 1, core: Math.min(2, Math.max(rows.length - 1, 0)), elastic: Math.max(rows.length - 3, 0), late_follower: 0, isolated: 0 },
    stocks: rows,
  };
  const battle: StockThemeBattle = {
    battleKey: 'mock_battle',
    battleLabel: label,
    axis: '\u6837\u4f8b\u4e3b\u7ebf',
    attentionScore: 86,
    cohesionScore: 82,
    aggregationMode: '\u4e3b\u7ebf\u805a\u7126',
    rankingIndex: 1,
    displayLenses: ['\u53d9\u4e8b\u5165\u53e3'],
    primaryLens: '\u53d9\u4e8b\u5165\u53e3',
    secondaryLenses: ['\u8868\u5c42\u8054\u52a8'],
    themeCount: 1,
    totalStockCount: rows.length,
    pureStockCount: Math.min(4, rows.length),
    maxBoard: Math.max(...rows.map((item) => item.board), 0), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
    topThemeLabel: label,
    topLeaderName: rows[0]?.name || '',
    leadLeg: { legKey: 'mock_leg', legLabel: label, legRole: 'lead', themeCount: 1, stockCount: rows.length, pureStockCount: Math.min(4, rows.length), maxBoard: Math.max(...rows.map((item) => item.board), 0), leaderName: rows[0]?.name || '', leaderFirstTime: rows[0]?.firstTime || '', catalystSummary: '\u6837\u4f8b\u4e3b\u653b\u5206\u652f', displayLenses: ['\u53d9\u4e8b\u5165\u53e3'], themeKeys: ['mock_theme'] }, // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
    diffusionLegs: [],
    parallelLegs: [],
    leadSummary: '\u6837\u4f8b\u4e3b\u653b\u5206\u652f',
    diffusionSummary: '',
    parallelSummary: '',
    summarySentence: `\u6837\u4f8b\u6700\u5f3a\u65b9\u5411\u7531 ${label} \u4e3b\u5bfc\u3002`,
    manualBoardName: '',
    manualBoardReason: '',
  };
  return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    requestedDate: date,
    actualDate: date,
    mode: 'close',
    summary: {
      themeCount: 1,
      strongThemeCount: 1,
      emergingThemeCount: 0,
      uncertainStockCount: 0,
      totalStockCount: rows.length,
      battleCount: 1,
      eventGroupCount: 0,
      dayTopology: '\u5355\u6838\u660e\u786e',
      rankingShape: '\u5355\u6838\u660e\u786e\uff0c\u6b21\u7ea7\u6269\u6563',
      topBattleLabel: label,
      topThemeLabel: label,
      topLeaderName: rows[0]?.name || '',
      topBattleSentence: `\u6837\u4f8b\u6700\u5f3a\u65b9\u5411\u7531 ${label} \u4e3b\u5bfc\u3002`,
      highestBoard: Math.max(...rows.map((item) => item.board), 0), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
      manualBoardSource: '',
      manualBoardCount: 0,
      manualBoardTopLabels: [],
    },
    battles: [battle],
    eventAxis: [],
    themes: [theme],
    uncertainStocks: [],
  };
}

function ThemePanel(props: { theme: StockThemeBoardGroup; stockMap: Map<string, Stock>; onStockClick: (stock: Stock) => void; defaultOpen?: boolean }) { // 定义 ThemePanel 函数，把当前这段处理逻辑封装成可复用入口。
  const { theme, stockMap, onStockClick, defaultOpen = false } = props; // 声明 { theme, stock Map, on Stock Click, default Open 变量，保存后续逻辑反复要使用的中间结果。
  return (
    <details open={defaultOpen} className="rounded-[18px] border border-[#dbc8ad] bg-[#fbf6ed] p-4">
      <summary className="cursor-pointer">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-[16px] font-semibold text-[#2f2318]">{theme.themeLabel}</span>
              <span className={`rounded-full px-2.5 py-1 text-[10px] ${statusClassName(theme.themeStatus)}`}>{statusText(theme.themeStatus)}</span>
            </div>
            <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-[12px] text-[#6d5844]">
              <span>{`${T.leader} ${theme.leaderName || '--'}`}</span>
              <span>{`\u80a1\u7968 ${theme.stockCount}`}</span>
              <span>{`\u6838\u5fc3 ${theme.coreStockCount}`}</span>
              <span>{`${T.highestBoard} ${theme.maxBoard > 0 ? `${theme.maxBoard}\u677f` : '--'}`}</span>
            </div>
            <div className="mt-2 text-[12px] leading-6 text-[#5b4736]">{truncate(preferredThemeReason(theme), 78)}</div>
          </div>
          <div className="flex flex-wrap justify-end gap-2">
            {theme.stocks.slice(0, 4).map((item) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
              <span key={item.code} className="rounded-full border border-[#ead9bf] bg-[#fffaf2] px-3 py-1 text-[11px] text-[#5f4b3a]">
                {`${item.name}${item.board > 0 ? ` ${item.board}\u677f` : ''}`}
              </span>
            ))}
          </div>
        </div>
      </summary>
      <div className="mt-4 space-y-3">
        {theme.stocks.map((item) => { // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
          const stock = stockMap.get(item.code); // 声明 stock 变量，保存后续逻辑反复要使用的中间结果。
          return (
            <button key={item.code} type="button" onClick={() => stock && onStockClick(stock)} className="w-full rounded-[14px] border border-[#ead9bf] bg-[#fffaf2] px-4 py-3 text-left hover:bg-[#fff7ea]">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded-full bg-[#8f3013] px-2 py-0.5 text-[10px] text-[#fff7ed]">{ROLE_LABELS[item.timingRole] || T.uncertain}</span>
                    <span className="rounded-full border border-[#ead9bf] bg-[#fffdf8] px-2 py-0.5 text-[10px] text-[#6a523d]">{MEMBER_LABELS[item.memberTier] || '\u6df7\u5408'}</span>
                    <span className="text-[14px] font-semibold text-[#2f2318]">{`${item.name} (${item.code})`}</span>
                  </div>
                  <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-[12px] text-[#6d5844]">
                    <span>{item.board > 0 ? `${item.board}\u677f` : T.firstBoard}</span>
                    <span>{`${T.firstSeal} ${item.firstTime || '--'}`}</span>
                    <span>{`${T.dealAmount} ${formatAmount(item.amount)}`}</span>
                    <span>{`\u6d41\u901a ${formatYi(item.floatVal)}`}</span>
                  </div>
                </div>
                <span className={`rounded-full px-2.5 py-1 text-[10px] ${statusClassName(item.themeStatus)}`}>{statusText(item.themeStatus)}</span>
              </div>
              <div className="mt-2 text-[12px] leading-6 text-[#5b4736]">{truncate(item.themeNote || item.reason || '\u6682\u65e0\u8bf4\u660e\u3002', 92)}</div>
            </button>
          );
        })}
      </div>
    </details>
  );
}

const StockThemeBoardView: React.FC<StockThemeBoardViewProps> = ({ date, stocks, onStockClick }) => {
  const [snapshot, setSnapshot] = useState<StockThemeBoardSnapshot | null>(null); // 声明 snapshot 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [loading, setLoading] = useState(false); // 声明 loading 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [error, setError] = useState(''); // 声明 error 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [selectedBattleKey, setSelectedBattleKey] = useState(''); // 声明 selectedBattleKey 状态，用来驱动当前组件对应的界面数据和交互结果。
  const stockMap = useMemo(() => new Map(stocks.map((item) => [item.code, item])), [stocks]); // 缓存 stockMap 这份派生结果，避免每次渲染都重复执行相同计算。

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    let disposed = false; // 声明 disposed 变量，用来在后续分支处理中逐步更新这份临时结果。
    setSnapshot(null); // 更新 Snapshot 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setError(''); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
    if (shouldUseMock()) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      setSnapshot(buildMockSnapshot(date, stocks)); // 更新 Snapshot 对应的组件状态，驱动界面内容或交互反馈同步变化。
      return () => {
        disposed = true;
      };
    }
    setLoading(true); // 更新 Loading 对应的组件状态，驱动界面内容或交互反馈同步变化。
    fetchStockThemeBoard(date)
      .then((data) => {
        if (!disposed) setSnapshot(data); // 判断当前条件是否成立，再决定是否进入后续处理分支。
      })
      .catch((err) => {
        if (!disposed) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setError(err instanceof Error ? err.message : `${T.title}\u52a0\u8f7d\u5931\u8d25`); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
          setSnapshot(buildMockSnapshot(date, stocks)); // 更新 Snapshot 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      })
      .finally(() => {
        if (!disposed) setLoading(false); // 判断当前条件是否成立，再决定是否进入后续处理分支。
      });
    return () => {
      disposed = true;
    };
  }, [date, stocks]);

  const payload = snapshot ?? buildMockSnapshot(date, stocks); // 声明 payload 变量，保存后续逻辑反复要使用的中间结果。
  const { layouts, unassignedThemes } = useMemo(() => buildBattleThemeLayouts(payload), [payload]); // 声明 { layouts, unassigned Themes } 变量，保存后续逻辑反复要使用的中间结果。
  const selectedLayout = layouts.find((item) => item.battle.battleKey === selectedBattleKey) ?? layouts[0] ?? null; // 声明 selected Layout 变量，保存后续逻辑反复要使用的中间结果。
  const themeSections = useMemo<ThemeSectionConfig[]>(() => { // 缓存 themeSections 这份派生结果，避免每次渲染都重复执行相同计算。
    if (!selectedLayout) return []; // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return [ // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      {
        title: T.lead,
        groups: selectedLayout.leadGroups,
        summary: selectedLayout.battle.leadSummary,
        emptyText: T.noLead,
      },
      {
        title: T.diffusion,
        groups: selectedLayout.diffusionGroups,
        summary: selectedLayout.battle.diffusionSummary,
        emptyText: T.noDiffusion,
      },
      {
        title: T.parallel,
        groups: selectedLayout.parallelGroups,
        summary: selectedLayout.battle.parallelSummary,
        emptyText: T.noParallel,
      },
    ];
  }, [selectedLayout]);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (!layouts.length) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      if (selectedBattleKey) setSelectedBattleKey(''); // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }
    if (!layouts.some((item) => item.battle.battleKey === selectedBattleKey)) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      setSelectedBattleKey(layouts[0].battle.battleKey); // 更新 Selected Battle Key 对应的组件状态，驱动界面内容或交互反馈同步变化。
    }
  }, [layouts, selectedBattleKey]);

  return (
    <div className="flex-1 min-h-0 overflow-auto bg-[#f6efdf] p-3">
      <div className="mx-auto min-w-[1360px] max-w-[1860px] space-y-4">
        <section className="rounded-[24px] border border-[#dbc8ad] bg-[#fbf6ed] p-5 shadow-[0_16px_40px_rgba(56,35,20,0.08)]">
          <div className="flex items-start justify-between gap-4">
            <div className="flex items-start gap-3">
              <span className="inline-flex rounded-full bg-[#f6ead5] p-3 text-[#8f3013]">
                <Icons.Bot size={18} />
              </span>
              <div>
                <div className="text-[11px] tracking-[0.18em] text-[#a38363]">{T.title}</div>
                <div className="mt-1 text-[18px] font-semibold text-[#2f2318]">{T.subtitle}</div>
                <div className="mt-2 text-[13px] leading-6 text-[#6d5844]">{`\u4ec5\u4f7f\u7528 ${payload.actualDate || date} \u6536\u76d8\u540e\u53ef\u5f97\u7684 A \u80a1\u4e8b\u5b9e\u5c42\u6570\u636e\u3002`}</div>
              </div>
            </div>
            <div className="flex flex-wrap justify-end gap-2 text-[12px]">
              <span className="rounded-full border border-[#ead9bf] bg-[#fffaf2] px-3 py-1 text-[#7a5838]">{`\u5f52\u56e0\u65e5\u671f ${payload.actualDate || date}`}</span>
              <span className="rounded-full border border-[#ead9bf] bg-[#fffaf2] px-3 py-1 text-[#7a5838]">{T.sourceLayer}</span>
              {payload.summary.manualBoardSource ? (
                <span className="rounded-full border border-[#ead9bf] bg-[#fff7ea] px-3 py-1 text-[#7a5838]">{`${T.manualBoardSource} ${manualBoardSourceLabel(payload.summary.manualBoardSource)} ${payload.summary.manualBoardCount}`}</span>
              ) : null}
            </div>
          </div>

          <div className="mt-4 grid gap-3" style={{ gridTemplateColumns: 'repeat(5, minmax(0, 1fr))' }}>
            <div className="rounded-[18px] border border-[#dbc8ad] bg-[#fbf6ed] px-4 py-4"><div className="text-[11px] tracking-[0.18em] text-[#a38363]">{T.focusDirection}</div><div className="mt-2 text-[22px] font-semibold text-[#2f2318]">{payload.summary.topBattleLabel || '--'}</div><div className="mt-2 text-[12px] text-[#6d5844]">{payload.summary.topThemeLabel ? `\u6700\u5f3a\u4e3b\u9898 ${payload.summary.topThemeLabel}` : T.orderFallback}</div></div>
            <div className="rounded-[18px] border border-[#dbc8ad] bg-[#fbf6ed] px-4 py-4"><div className="text-[11px] tracking-[0.18em] text-[#a38363]">{T.focusLeader}</div><div className="mt-2 text-[22px] font-semibold text-[#2f2318]">{payload.summary.topLeaderName || '--'}</div><div className="mt-2 text-[12px] text-[#6d5844]">{payload.summary.topThemeLabel ? `\u6700\u5f3a\u4e3b\u9898 ${payload.summary.topThemeLabel}` : T.noLeader}</div></div>
            <div className={`rounded-[18px] border border-[#dbc8ad] px-4 py-4 ${statusClassName(payload.summary.dayTopology === '\u5355\u6838\u660e\u786e' ? 'known' : payload.summary.dayTopology === '\u53cc\u6838\u5e76\u884c' ? 'emerging' : 'unknown')}`}><div className="text-[11px] tracking-[0.18em] opacity-70">{T.dayTopology}</div><div className="mt-2 text-[22px] font-semibold">{payload.summary.dayTopology || '--'}</div><div className="mt-2 text-[12px] opacity-80">{payload.summary.rankingShape || '--'}</div></div>
            <div className="rounded-[18px] border border-[#dbc8ad] bg-[#fbf6ed] px-4 py-4"><div className="text-[11px] tracking-[0.18em] text-[#a38363]">{T.highestBoard}</div><div className="mt-2 text-[22px] font-semibold text-[#2f2318]">{payload.summary.highestBoard > 0 ? `${payload.summary.highestBoard}\u677f` : '--'}</div><div className="mt-2 text-[12px] text-[#6d5844]">{`\u80a1\u7968 ${payload.summary.totalStockCount}`}</div></div>
            <div className="rounded-[18px] border border-[#dbc8ad] bg-[#fbf6ed] px-4 py-4"><div className="text-[11px] tracking-[0.18em] text-[#a38363]">{T.pendingStocks}</div><div className="mt-2 text-[22px] font-semibold text-[#2f2318]">{payload.summary.uncertainStockCount}</div><div className="mt-2 text-[12px] text-[#6d5844]">{`\u603b\u6837\u672c ${payload.summary.totalStockCount} / \u5360\u6bd4 ${payload.summary.totalStockCount > 0 ? `${Math.round((payload.summary.uncertainStockCount / payload.summary.totalStockCount) * 100)}%` : '--'}`}</div></div>
          </div>
        </section>

        <div className="grid gap-4" style={{ gridTemplateColumns: '300px minmax(0, 1fr) 360px' }}>
          <section className="rounded-[24px] border border-[#dbc8ad] bg-[#fbf6ed] p-4 shadow-[0_16px_36px_rgba(56,35,20,0.08)]">
            <div className="text-[11px] tracking-[0.16em] text-[#a38363]">{T.directionNav}</div>
            <div className="mt-1 text-[15px] font-semibold text-[#2f2318]">{`\u5148\u9009\u65b9\u5411\uff0c\u518d\u770b\u5f53\u524d\u8be6\u60c5`}</div>
            <div className="mt-4 space-y-3">
              {layouts.map((layout) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                <button key={layout.battle.battleKey} type="button" onClick={() => setSelectedBattleKey(layout.battle.battleKey)} className={`w-full rounded-[18px] border px-4 py-4 text-left ${selectedLayout?.battle.battleKey === layout.battle.battleKey ? 'border-[#8f3013] bg-[#fff1e6]' : 'border-[#ead9bf] bg-[#fffaf2] hover:bg-[#fff7ea]'}`}>
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2"><span className="rounded-full bg-[#8f3013] px-2 py-0.5 text-[10px] text-[#fff7ed]">{`\u65b9\u5411 ${layout.battle.rankingIndex}`}</span><span className="text-[15px] font-semibold text-[#2f2318]">{layout.battle.battleLabel}</span></div>
                      <div className="mt-2 text-[12px] text-[#6d5844]">{layout.battle.topLeaderName ? `\u4ee3\u8868\u80a1 ${layout.battle.topLeaderName}` : T.noLeader}</div>
                    </div>
                    <span className={`rounded-full px-2.5 py-1 text-[10px] ${lensClassName(layout.battle.primaryLens || layout.battle.aggregationMode)}`}>{layout.battle.primaryLens || layout.battle.aggregationMode || T.uncertain}</span>
                  </div>
                  <div className="mt-3 text-[12px] leading-6 text-[#5b4736]">{truncate(preferredBattleReason(layout.battle), 46)}</div>
                </button>
              ))}
            </div>
          </section>

          <div className="space-y-4">
            {selectedLayout ? (
              <>
                <section className="rounded-[24px] border border-[#dbc8ad] bg-[#f8f0df] p-5 shadow-[0_16px_36px_rgba(56,35,20,0.08)]">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded-full bg-[#8f3013] px-2.5 py-1 text-[11px] text-[#fff7ed]">{`\u65b9\u5411 ${selectedLayout.battle.rankingIndex}`}</span>
                        <h2 className="text-[22px] font-semibold text-[#2f2318]">{selectedLayout.battle.battleLabel}</h2>
                        <span className={`rounded-full px-3 py-1 text-[11px] ${lensClassName(selectedLayout.battle.primaryLens || selectedLayout.battle.aggregationMode)}`}>{selectedLayout.battle.primaryLens || selectedLayout.battle.aggregationMode || T.uncertain}</span>
                      </div>
                      <div className="mt-3 text-[13px] leading-7 text-[#5b4736]">{selectedLayout.battle.summarySentence || '\u6682\u65e0\u65b9\u5411\u603b\u7ed3\u3002'}</div>
                      <div className="mt-3 rounded-[16px] border border-[#ead9bf] bg-[#fffaf2] px-4 py-3">
                        <div className="text-[11px] tracking-[0.14em] text-[#a38363]">{T.manualBoardReason}</div>
                        <div className="mt-2 text-[13px] leading-7 text-[#5b4736]">{preferredBattleReason(selectedLayout.battle)}</div>
                      </div>
                    </div>
                    <div className="flex flex-wrap gap-2 text-[11px] text-[#6d5844]">
                      <span className="rounded-full bg-[#fff1e6] px-3 py-1 text-[#8f3013]">{`\u4ee3\u8868\u80a1 ${selectedLayout.battle.topLeaderName || '--'}`}</span>
                      <span className="rounded-full bg-[#eefaf7] px-3 py-1 text-[#0f766e]">{`\u80a1\u7968 ${selectedLayout.battle.totalStockCount}`}</span>
                      <span className="rounded-full border border-[#ead9bf] bg-[#fffaf2] px-3 py-1">{`\u7eaf\u4e3b\u7ebf ${selectedLayout.battle.pureStockCount}`}</span>
                      <span className="rounded-full border border-[#ead9bf] bg-[#fffaf2] px-3 py-1">{`${T.highestBoard} ${selectedLayout.battle.maxBoard > 0 ? `${selectedLayout.battle.maxBoard}\u677f` : '--'}`}</span>
                    </div>
                  </div>
                </section>

                {themeSections.map((section, index) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                  <section key={section.title} className="rounded-[24px] border border-[#dbc8ad] bg-[#fbf6ed] p-4 shadow-[0_16px_36px_rgba(56,35,20,0.08)]">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-full bg-[#f6ead5] px-3 py-1 text-[11px] tracking-[0.14em] text-[#8f3013]">{section.title}</span>
                      {section.summary ? <span className="text-[12px] leading-6 text-[#6d5844]">{section.summary}</span> : null}
                    </div>
                    {section.groups.length ? (
                      <div className="mt-4 space-y-4">
                        {section.groups.map((theme, themeIndex) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                          <ThemePanel key={theme.groupKey} theme={theme} stockMap={stockMap} onStockClick={onStockClick} defaultOpen={index === 0 && themeIndex === 0} />
                        ))}
                      </div>
                    ) : (
                      <div className="mt-4 rounded-[18px] border border-dashed border-[#ead9bf] bg-[#fffaf2] px-4 py-4 text-[12px] text-[#7a6958]">{section.emptyText}</div>
                    )}
                  </section>
                ))}
              </>
            ) : (
              <section className="rounded-[24px] border border-dashed border-[#dbc8ad] bg-[#fbf6ed] p-6 text-[13px] text-[#7a6958]">{T.noDirection}</section>
            )}
          </div>

          <div className="space-y-4">
            <section className="rounded-[24px] border border-[#dbc8ad] bg-[#fbf6ed] p-4 shadow-[0_16px_36px_rgba(56,35,20,0.08)]">
              <div className="flex items-center gap-3">
                <span className="inline-flex rounded-full bg-[#f6ead5] p-2 text-[#8f3013]"><Icons.Layers size={16} /></span>
                <div>
                  <div className="text-[11px] tracking-[0.16em] text-[#a38363]">{T.sidePanel}</div>
                  <div className="mt-1 text-[15px] font-semibold text-[#2f2318]">{`\u628a\u4f4e\u4f18\u5148\u7ea7\u4f46\u91cd\u8981\u7684\u4fe1\u606f\u96c6\u4e2d\u653e\u53f3\u4fa7`}</div>
                </div>
              </div>
            </section>

            <details className="rounded-[24px] border border-[#dbc8ad] bg-[#fbf6ed] p-4 shadow-[0_16px_36px_rgba(56,35,20,0.08)]">
              <summary className="cursor-pointer">
                <div className="flex items-center gap-3">
                  <span className="inline-flex rounded-full bg-[#f2f4f7] p-2 text-[#4b5563]"><Icons.FileText size={15} /></span>
                  <div>
                    <div className="text-[11px] tracking-[0.16em] text-[#a38363]">{T.events}</div>
                    <div className="mt-1 text-[14px] font-semibold text-[#2f2318]">{`\u516c\u544a\u3001\u5e76\u8d2d\u3001\u63a7\u5236\u6743\u53d8\u5316\u7b49\u5355\u5217\u89c2\u5bdf`}</div>
                  </div>
                </div>
              </summary>
              <div className="mt-4 space-y-3">
                {payload.eventAxis.length ? payload.eventAxis.map((theme) => <div key={theme.groupKey} className="rounded-[16px] border border-[#ead9bf] bg-[#fffaf2] px-4 py-3"><div className="flex flex-wrap items-center gap-2"><div className="text-[14px] font-semibold text-[#2f2318]">{theme.themeLabel}</div><span className="rounded-full border border-[#ead9bf] bg-[#fffdf8] px-2 py-0.5 text-[10px] text-[#6a523d]">{`\u80a1\u7968 ${theme.stockCount}`}</span><span className="rounded-full border border-[#ead9bf] bg-[#fffdf8] px-2 py-0.5 text-[10px] text-[#6a523d]">{`${T.highestBoard} ${theme.maxBoard > 0 ? `${theme.maxBoard}\u677f` : '--'}`}</span></div><div className="mt-2 text-[12px] text-[#6d5844]">{theme.leaderName ? `\u4ee3\u8868\u80a1 ${theme.leaderName}` : T.noLeader}</div><div className="mt-2 text-[12px] leading-6 text-[#5b4736]">{truncate(preferredThemeReason(theme), 78)}</div></div>) : <div className="text-[12px] text-[#7a6958]">{`\u5f53\u5929\u6ca1\u6709\u5355\u5217\u4e8b\u4ef6\u9a71\u52a8\u3002`}</div>} // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
              </div>
            </details>

            <details className="rounded-[24px] border border-[#dbc8ad] bg-[#fbf6ed] p-4 shadow-[0_16px_36px_rgba(56,35,20,0.08)]">
              <summary className="cursor-pointer">
                <div className="flex items-center gap-3">
                  <span className="inline-flex rounded-full bg-[#f2f4f7] p-2 text-[#4b5563]"><Icons.Layers size={15} /></span>
                  <div>
                    <div className="text-[11px] tracking-[0.16em] text-[#a38363]">{T.looseThemes}</div>
                    <div className="mt-1 text-[14px] font-semibold text-[#2f2318]">{`\u5f53\u5929\u6709\u5f52\u56e0\uff0c\u4f46\u672a\u5e76\u5165\u70ed\u70b9\u65b9\u5411`}</div>
                  </div>
                </div>
              </summary>
              <div className="mt-4 space-y-3">
                {unassignedThemes.length ? unassignedThemes.map((theme) => <div key={theme.groupKey} className="rounded-[16px] border border-[#ead9bf] bg-[#fffaf2] px-4 py-3"><div className="flex flex-wrap items-center gap-2"><div className="text-[14px] font-semibold text-[#2f2318]">{theme.themeLabel}</div><span className="rounded-full border border-[#ead9bf] bg-[#fffdf8] px-2 py-0.5 text-[10px] text-[#6a523d]">{`\u80a1\u7968 ${theme.stockCount}`}</span><span className="rounded-full border border-[#ead9bf] bg-[#fffdf8] px-2 py-0.5 text-[10px] text-[#6a523d]">{`${T.highestBoard} ${theme.maxBoard > 0 ? `${theme.maxBoard}\u677f` : '--'}`}</span></div><div className="mt-2 text-[12px] text-[#6d5844]">{theme.leaderName ? `\u4ee3\u8868\u80a1 ${theme.leaderName}` : T.noLeader}</div><div className="mt-2 text-[12px] leading-6 text-[#5b4736]">{truncate(preferredThemeReason(theme), 78)}</div></div>) : <div className="text-[12px] text-[#7a6958]">{`\u5f53\u5929\u6ca1\u6709\u989d\u5916\u7684\u72ec\u7acb\u4e3b\u9898\u3002`}</div>} // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
              </div>
            </details>

            <details open className="rounded-[24px] border border-[#dbc8ad] bg-[#fbf6ed] p-4 shadow-[0_16px_36px_rgba(56,35,20,0.08)]">
              <summary className="cursor-pointer">
                <div className="flex items-center gap-3">
                  <span className="inline-flex rounded-full bg-[#f2f4f7] p-2 text-[#4b5563]"><Icons.AlertTriangle size={15} /></span>
                  <div>
                    <div className="text-[11px] tracking-[0.16em] text-[#a38363]">{T.uncertainStocks}</div>
                    <div className="mt-1 text-[14px] font-semibold text-[#2f2318]">{`\u8bc1\u636e\u4e0d\u8db3\u6216\u4e3b\u9a71\u52a8\u5c1a\u672a\u5b8c\u5168\u6536\u655b\u7684\u4e2a\u80a1`}</div>
                  </div>
                </div>
              </summary>
              <div className="mt-4 space-y-3">
                {payload.uncertainStocks.length ? payload.uncertainStocks.map((item) => { // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                  const stock = stockMap.get(item.code); // 声明 stock 变量，保存后续逻辑反复要使用的中间结果。
                  return <button key={item.code} type="button" onClick={() => stock && onStockClick(stock)} className="w-full rounded-[16px] border border-[#ead9bf] bg-[#fffaf2] px-4 py-3 text-left hover:bg-[#fff7ea]"><div className="text-[14px] font-semibold text-[#2f2318]">{`${item.name} (${item.code})`}</div><div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-[12px] text-[#6d5844]"><span>{`${T.firstSeal} ${item.firstTime || '--'}`}</span><span>{`${T.dealAmount} ${formatAmount(item.amount)}`}</span><span>{`\u6d41\u901a ${formatYi(item.floatVal)}`}</span></div><div className="mt-2 text-[12px] leading-6 text-[#5b4736]">{truncate(item.themeNote || item.reason || '\u4e3b\u9a71\u52a8\u6682\u672a\u5b8c\u5168\u6536\u655b\u3002', 90)}</div></button>; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
                }) : <div className="text-[12px] text-[#7a6958]">{`\u6682\u65e0\u5f85\u786e\u8ba4\u4e2a\u80a1\u3002`}</div>}
              </div>
            </details>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 text-[12px] text-[#7a6958]">
          <div>{loading ? `\u6b63\u5728\u66f4\u65b0 ${T.title}...` : error ? `\u5df2\u56de\u9000\u5230\u672c\u5730\u793a\u4f8b\uff1a${error}` : T.footer}</div>
          <div>{payload.summary.rankingShape ? `\u6392\u5e8f\u53e3\u5f84\uff1a${payload.summary.rankingShape}` : T.orderFallback}</div>
        </div>
      </div>
    </div>
  );
};

export default StockThemeBoardView;
