/*
 * 文件说明：题材迷你地图视图组件。
 * 作用：服务于涨停复盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useEffect, useMemo, useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import type {
  Stock,
  StockThemeBattle,
  StockThemeBoardGroup,
  StockThemeBoardSnapshot,
  StockThemeBoardStock,
} from '../../types/stock';
import { fetchStockThemeBoard } from '../../services/themeAnalysisService'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { shouldUseMock } from '../../services/apiClient'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface StockThemeMiniMapViewProps {
  date: string;
  stocks: Stock[];
  onStockClick: (stock: Stock) => void;
}

const TEXT = {
  title: '\u0041\u0049\u6da8\u505c\u590d\u76d8\u7b80\u56fe',
  subtitle: '\u5148\u7ed9\u51fa\u5f53\u5929\u70ed\u70b9\u65b9\u5411\u548c\u6392\u5e8f\u53e3\u5f84\uff0c\u518d\u6309\u4e3b\u9898\u538b\u7f29\u5c55\u793a\u6da8\u505c\u80a1\u5168\u8c8c',
  descriptionPrefix: '\u53ea\u4f7f\u7528 ',
  descriptionSuffix: ' \u6536\u76d8\u540e\u53ef\u5f97\u7684 A \u80a1\u4e8b\u5b9e\u5c42\u6570\u636e\uff0c\u4e0d\u6df7\u5165\u6b21\u65e5\u5916\u56f4\u6620\u5c04\u3002',
  reviewDate: '\u590d\u76d8\u65e5\u671f',
  totalLimitUp: '\u6da8\u505c\u603b\u6570',
  battleCount: '\u70ed\u70b9\u65b9\u5411',
  eventAxis: '\u4e8b\u4ef6\u8f74',
  dayTopology: '\u65e5\u578b',
  rankingShape: '\u6392\u5e8f\u53e3\u5f84',
  highestBoard: '\u6700\u9ad8\u677f',
  manualBoardSource: '\u4eba\u5de5\u677f\u5757\u6e90',
  manualBoardCount: '\u4eba\u5de5\u677f\u5757',
  battleSection: '\u70ed\u70b9\u65b9\u5411',
  battleFirst: '\u6700\u5f3a\u65b9\u5411',
  battleRank: '\u65b9\u5411',
  attention: '\u5173\u6ce8',
  cohesion: '\u51dd\u805a',
  stocks: '\u80a1\u7968',
  pureMainline: '\u7eaf\u4e3b\u7ebf',
  lead: '\u4e3b\u653b\u6bb5',
  diffusion: '\u6269\u6563\u6bb5',
  parallel: '\u5e73\u884c\u6bb5',
  uncertain: '\u5f85\u786e\u8ba4',
  leader: '\u9f99\u5934',
  core: '\u4e2d\u519b',
  elastic: '\u5f39\u6027',
  lateFollower: '\u540e\u6392',
  isolated: '\u5b64\u7acb',
  industryCatalyst: '\u4ea7\u4e1a\u50ac\u5316',
  eventAxisSubtitle: '\u516c\u544a\u3001\u5e76\u8d2d\u3001\u63a7\u5236\u6743\u53d8\u66f4\u7b49\u4e8b\u4ef6\u9a71\u52a8\u5355\u5217\u5c55\u793a\uff0c\u4e0d\u5e76\u5165\u7eaf\u4e3b\u7ebf\u6392\u5e8f',
  mixedBucket: '\u672a\u660e\u786e\u5f52\u56e0 / \u6df7\u5408\u7968',
  unassignedThemes: '\u672a\u5e76\u8868\u4e3b\u9898',
  unassignedThemesDesc: '\u6682\u672a\u5e76\u5165\u70ed\u70b9\u65b9\u5411\uff0c\u4fdd\u7559\u4e3a\u72ec\u7acb\u4e3b\u9898\u5c42\u3002',
  catalystPending: '\u50ac\u5316\u672a\u5b8c\u5168\u6536\u655b',
  footerStable: '\u70ed\u70b9\u65b9\u5411\u548c\u4e3b\u9898\u50ac\u5316\u53ea\u6765\u81ea\u6536\u76d8\u540e\u4e8b\u5b9e\u5c42\uff0c\u4e0d\u6df7\u5165\u6b21\u65e5\u5916\u56f4\u6620\u5c04\u3002',
  topologySingle: '\u5355\u6838\u660e\u786e',
  topologyDual: '\u53cc\u6838\u5e76\u884c',
  lensStory: '\u53d9\u4e8b\u5165\u53e3',
  lensAsset: '\u8d44\u4ea7\u627f\u8f7d\u6bb5',
  lensConverged: '\u53d9\u4e8b\u6536\u655b',
  lensSurface: '\u8868\u5c42\u8054\u52a8',
  nonBoard: '\u9996\u677f',
  manualBoardJiuyan: '\u97ed\u7814\u516c\u793e',
  roleHeader: '\u89d2\u8272',
  boardHeader: '\u8fde\u677f',
  codeHeader: '\u4ee3\u7801',
  stockHeader: '\u4e2a\u80a1',
  firstSealTimeHeader: '\u9996\u5c01\u65f6\u95f4',
  floatValueHeader: '\u6d41\u901a\u5e02\u503c(\u4ebf)',
  amountHeader: '\u6210\u4ea4\u989d(\u4ebf)',
  keywordHeader: '\u6da8\u505c\u5173\u952e\u8bcd',
};

function manualBoardSourceLabel(source: string): string { // 定义 manualBoardSourceLabel 函数，把当前这段处理逻辑封装成可复用入口。
  if (source === 'jiuyan_action' || source === 'jiuyang_action') { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return TEXT.manualBoardJiuyan; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  return source || '--'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

const ROLE_LABELS: Record<string, string> = {
  leader: TEXT.leader,
  core: TEXT.core,
  elastic: TEXT.elastic,
  late_follower: TEXT.lateFollower,
  isolated: TEXT.isolated,
};

const ROLE_BADGE_CLASS: Record<string, string> = {
  leader: 'bg-[#8f3013] text-[#fff5ee]',
  core: 'bg-[#b45309] text-[#fff7ed]',
  elastic: 'bg-[#d97706] text-[#fff7ed]',
  late_follower: 'bg-[#c7b39a] text-[#3e2c1e]',
  isolated: 'bg-[#e5ddd0] text-[#5f4b3a]',
};

function formatYi(value: number): string { // 定义 formatYi 函数，把当前这段处理逻辑封装成可复用入口。
  if (!Number.isFinite(value) || value <= 0) return '--'; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  const yi = value / 100000000; // 声明 yi 变量，保存后续逻辑反复要使用的中间结果。
  return `${yi.toFixed(yi >= 10 ? 1 : 2)}\u4ebf`; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function roleLabel(role: string): string { // 定义 roleLabel 函数，把当前这段处理逻辑封装成可复用入口。
  return ROLE_LABELS[role] || TEXT.uncertain; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function lensClassName(lens: string): string { // 定义 lensClassName 函数，把当前这段处理逻辑封装成可复用入口。
  switch (lens) {
    case TEXT.lensStory:
      return 'bg-[#fff1e6] text-[#8f3013]'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    case TEXT.lensAsset:
      return 'bg-[#eef4ff] text-[#355da8]'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    case TEXT.lensConverged:
      return 'bg-[#eefaf7] text-[#0f766e]'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    case TEXT.lensSurface:
      return 'bg-[#fff7df] text-[#9a6700]'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    default:
      return 'bg-[#f2f4f7] text-[#4b5563]'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
}

function topologyClassName(topology: string): string { // 定义 topologyClassName 函数，把当前这段处理逻辑封装成可复用入口。
  switch (topology) {
    case TEXT.topologySingle:
      return 'bg-[#fff1e6] text-[#8f3013]'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    case TEXT.topologyDual:
      return 'bg-[#eefaf7] text-[#0f766e]'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    default:
      return 'bg-[#f2f4f7] text-[#4b5563]'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
}

function compressKeyword(text: string, maxChars = 18): string { // 定义 compressKeyword 函数，把当前这段处理逻辑封装成可复用入口。
  const normalized = String(text || '')
    .replace(/^\u636e\d{4}\u5e74\d{1,2}\u6708\d{1,2}\u65e5(?:\u516c\u544a|\u5e74\u62a5|\u534a\u5e74\u62a5|\u5f02\u52a8\u516c\u544a|\u4e92\u52a8\u6613|\u5b9a\u671f\u62a5\u544a)?[\uff0c,]?/, '')
    .replace(/^\u516c\u53f8(?:\u5b59\u516c\u53f8|\u5b50\u516c\u53f8|\u63a7\u80a1\u5b50\u516c\u53f8)?/, '')
    .replace(/\u5408\u540c\u5177\u4f53\u60c5\u51b5\u5982\u4e0b[:\uff1a]?/, '')
    .replace(/[\uff1b;\u3002].*$/, '')
    .trim();
  if (!normalized) return ''; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  return normalized.length <= maxChars ? normalized : `${normalized.slice(0, maxChars - 1)}\u2026`; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function buildKeywordSummary(stock: StockThemeBoardStock): string { // 定义 buildKeywordSummary 函数，把当前这段处理逻辑封装成可复用入口。
  const evidence = (stock.driverEvidence || []).map((item) => compressKeyword(item.rawText)).filter(Boolean); // 按当前条件过滤列表，只保留后续界面需要展示的那部分数据。
  if (evidence.length) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return evidence.slice(0, 2).join(' + '); // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  const reasonParts = String(stock.reason || '')
    .split(/[+\uff0b/\u3001,\uff0c]/)
    .map((item) => item.trim()) // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
    .filter((item) => item && item.length <= 12); // 按当前条件过滤列表，只保留后续界面需要展示的那部分数据。
  if (reasonParts.length) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return reasonParts.slice(0, 3).join(' + '); // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  return stock.primaryThemeLabel || '--'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function buildMockSnapshot(date: string, stocks: Stock[]): StockThemeBoardSnapshot { // 定义 buildMockSnapshot 函数，把当前这段处理逻辑封装成可复用入口。
  const rows = stocks.slice(0, 6).map((stock, index) => ({ // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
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
    primaryThemeLabel: stock.concepts[0] || '\u6837\u4f8b\u4e3b\u9898',
    parentThemeKey: '',
    parentThemeLabel: '',
    confidence: 0.5,
    timingRole: index === 0 ? 'leader' : index < 3 ? 'core' : 'elastic',
    leaderStatus: 'clear_leader',
    leaderCode: stocks[0]?.code || '',
    leaderName: stocks[0]?.name || '',
    leaderFirstTime: stocks[0]?.firstTime || '',
    coreEligible: index < 3,
    companyEvidenceScore: 60,
    marketConfirmationScore: 56,
    themeAlignmentScore: 58,
    themeNote: stock.reason || '\u6837\u4f8b\u4e3b\u9898\u8bf4\u660e',
    displayThemeKey: 'mock_theme',
    displayThemeLabel: stock.concepts[0] || '\u6837\u4f8b\u4e3b\u9898',
    memberTier: index < 4 ? 'pure_mainline' : 'linked',
    driverEvidence: [],
  }));

  const themeLabel = rows[0]?.primaryThemeLabel || '\u6837\u4f8b\u4e3b\u9898'; // 声明 theme Label 变量，保存后续逻辑反复要使用的中间结果。
  const highestBoard = Math.max(...rows.map((item) => item.board), 0); // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
  const mockTheme = {
    groupKey: 'mock_theme',
    themeKey: 'mock_theme',
    themeLabel,
    groupKind: 'display_theme',
    themeStatus: 'known',
    parentThemeKey: '',
    parentThemeLabel: '',
    dominantParentLabels: [],
    catalystType: TEXT.industryCatalyst,
    catalystSummary: '\u6837\u4f8b\u50ac\u5316\u6458\u8981',
    catalystTags: ['\u6837\u4f8b\u50ac\u5316'],
    manualBoardName: '',
    manualBoardReason: '',
    themeHeatScore: 100,
    stockCount: rows.length,
    coreStockCount: rows.filter((item) => item.coreEligible).length, // 按当前条件过滤列表，只保留后续界面需要展示的那部分数据。
    maxBoard: highestBoard,
    firstLimitTime: rows[0]?.firstTime || '',
    leaderCode: rows[0]?.leaderCode || '',
    leaderName: rows[0]?.leaderName || '',
    leaderFirstTime: rows[0]?.leaderFirstTime || '',
    leaderStatus: 'clear_leader',
    memberCounts: { pure_mainline: rows.length - 2, linked: 2, event: 0 },
    roleCounts: { leader: 1, core: 2, elastic: Math.max(rows.length - 3, 0), late_follower: 0, isolated: 0 },
    stocks: rows,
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
      dayTopology: TEXT.topologySingle,
      rankingShape: '\u5355\u6838\u660e\u786e\uff0c\u6b21\u7ea7\u6269\u6563',
      topBattleLabel: themeLabel,
      topThemeLabel: themeLabel,
      topLeaderName: rows[0]?.leaderName || '',
      topBattleSentence: `\u6837\u4f8b\u6700\u5f3a\u65b9\u5411\u7531 ${themeLabel} \u4e3b\u5bfc\u3002`,
      highestBoard,
      manualBoardSource: '',
      manualBoardCount: 0,
      manualBoardTopLabels: [],
    },
    battles: [
      {
        battleKey: 'mock_battle',
        battleLabel: themeLabel,
        axis: 'mainline',
        attentionScore: 82,
        cohesionScore: 78,
        aggregationMode: '\u6269\u6563\u8def\u5f84',
        rankingIndex: 1,
        displayLenses: [TEXT.lensStory, TEXT.lensAsset],
        primaryLens: TEXT.lensStory,
        secondaryLenses: [TEXT.lensAsset],
        themeCount: 1,
        totalStockCount: rows.length,
        pureStockCount: rows.length - 2,
        maxBoard: highestBoard,
        topThemeLabel: themeLabel,
        topLeaderName: rows[0]?.leaderName || '',
        leadLeg: {
          legKey: 'mock_theme',
          legLabel: themeLabel,
          legRole: 'lead',
          themeCount: 1,
          stockCount: rows.length,
          pureStockCount: rows.length - 2,
          maxBoard: highestBoard,
          leaderName: rows[0]?.leaderName || '',
          leaderFirstTime: rows[0]?.leaderFirstTime || '',
          catalystSummary: '\u6837\u4f8b\u50ac\u5316\u6458\u8981',
          displayLenses: [TEXT.lensStory, TEXT.lensAsset],
          themeKeys: ['mock_theme'],
        },
        diffusionLegs: [],
        parallelLegs: [],
        leadSummary: `${TEXT.lead}\uff1a${themeLabel}`,
        diffusionSummary: '',
        parallelSummary: '',
        summarySentence: `\u6837\u4f8b\u70ed\u70b9\u65b9\u5411\u7531 ${themeLabel} \u4e3b\u5bfc\u3002`,
        manualBoardName: '',
        manualBoardReason: '',
      },
    ],
    eventAxis: [],
    themes: [mockTheme],
    uncertainStocks: [],
  };
}

interface BattleThemeLayout {
  battle: StockThemeBattle;
  leadGroups: StockThemeBoardGroup[];
  diffusionGroups: StockThemeBoardGroup[];
  parallelGroups: StockThemeBoardGroup[];
}

function collectThemeKeysFromLeg(leg: StockThemeBattle['leadLeg']): string[] { // 定义 collectThemeKeysFromLeg 函数，把当前这段处理逻辑封装成可复用入口。
  if (!leg) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return []; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  return leg.themeKeys || []; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function collectThemeKeysFromLegs(legs: StockThemeBattle['diffusionLegs']): string[] { // 定义 collectThemeKeysFromLegs 函数，把当前这段处理逻辑封装成可复用入口。
  return legs.flatMap((leg) => leg.themeKeys || []); // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function buildBattleThemeLayouts(snapshot: StockThemeBoardSnapshot): { // 定义 buildBattleThemeLayouts 函数，把当前这段处理逻辑封装成可复用入口。
  layouts: BattleThemeLayout[];
  unassignedThemes: StockThemeBoardGroup[];
} {
  const themeMap = new Map(snapshot.themes.map((theme) => [theme.themeKey, theme])); // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
  const assigned = new Set<string>(); // 声明 assigned 变量，保存后续逻辑反复要使用的中间结果。

  const resolveGroups = (keys: string[]): StockThemeBoardGroup[] => { // 定义 resolveGroups 这段可复用处理逻辑，集中处理当前组件的业务行为。
    const groups: StockThemeBoardGroup[] = []; // 声明 groups: Stock Theme Board Group[] 变量，保存后续逻辑反复要使用的中间结果。
    const seen = new Set<string>(); // 声明 seen 变量，保存后续逻辑反复要使用的中间结果。
    keys.forEach((key) => {
      if (!key || seen.has(key) || assigned.has(key)) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
        return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      }
      const theme = themeMap.get(key); // 声明 theme 变量，保存后续逻辑反复要使用的中间结果。
      if (!theme) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
        return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      }
      seen.add(key);
      assigned.add(key);
      groups.push(theme);
    });
    return groups; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  };

  const layouts = snapshot.battles.map((battle) => ({ // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
    battle,
    leadGroups: resolveGroups(collectThemeKeysFromLeg(battle.leadLeg)),
    diffusionGroups: resolveGroups(collectThemeKeysFromLegs(battle.diffusionLegs)),
    parallelGroups: resolveGroups(collectThemeKeysFromLegs(battle.parallelLegs)),
  }));

  return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    layouts,
    unassignedThemes: snapshot.themes.filter((theme) => !assigned.has(theme.themeKey)), // 按当前条件过滤列表，只保留后续界面需要展示的那部分数据。
  };
}

function ThemeBucketLabelRow(props: { title: string; summary?: string; colSpan: number }) { // 定义 ThemeBucketLabelRow 函数，把当前这段处理逻辑封装成可复用入口。
  return (
    <tr className="bg-[#f7ecda]">
      <td colSpan={props.colSpan} className="px-4 py-2">
        <div className="flex flex-wrap items-center gap-2 text-[12px] text-[#5f4b3a]">
          <span className="rounded-full bg-[#fff1e6] px-2.5 py-1 font-medium text-[#8f3013]">{props.title}</span>
          {props.summary ? <span>{props.summary}</span> : null}
        </div>
      </td>
    </tr>
  );
}

function ThemeTableBlock(props: { // 定义 ThemeTableBlock 函数，把当前这段处理逻辑封装成可复用入口。
  theme: StockThemeBoardGroup;
  stockMap: Map<string, Stock>;
  onStockClick: (stock: Stock) => void;
}) {
  const { theme, stockMap, onStockClick } = props; // 声明 { theme, stock Map, on Stock Click } 变量，保存后续逻辑反复要使用的中间结果。

  return (
    <>
      <tr className="bg-[#efe2cb]">
        <td colSpan={8} className="px-4 py-3">
          <ThemeHeader theme={theme} />
        </td>
      </tr>
      {theme.stocks.map((item, index) => { // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
        const stock = stockMap.get(item.code); // 声明 stock 变量，保存后续逻辑反复要使用的中间结果。
        return (
          <tr
            key={`${theme.groupKey}-${item.code}`}
            onClick={() => stock && onStockClick(stock)}
            className={`border-t border-[#f0e6d7] text-[13px] text-[#2f2318] ${stock ? 'cursor-pointer hover:bg-[#fff7ea]' : ''} ${index % 2 === 0 ? 'bg-[#fffaf2]' : 'bg-[#fcf6eb]'}`}
          >
            <td className="px-4 py-3">
              <span className={`inline-flex rounded-full px-2.5 py-1 text-[11px] font-medium ${ROLE_BADGE_CLASS[item.timingRole] || ROLE_BADGE_CLASS.isolated}`}>{roleLabel(item.timingRole)}</span>
            </td>
            <td className="px-3 py-3 font-semibold text-[#8f3013]">{item.board > 0 ? `${item.board}\u677f` : '--'}</td>
            <td className="px-3 py-3 font-mono text-[12px] text-[#7a5838]">{item.code}</td>
            <td className="px-3 py-3 font-semibold">{item.name}</td>
            <td className="px-3 py-3">{item.firstTime || '--'}</td>
            <td className="px-3 py-3">{formatYi(item.floatVal)}</td>
            <td className="px-3 py-3">{formatYi(item.amount)}</td>
            <td className="px-4 py-3 text-[12px] leading-6 text-[#5f4b3a]">{buildKeywordSummary(item)}</td>
          </tr>
        );
      })}
    </>
  );
}

function BattleStripCard({ battle }: { battle: StockThemeBattle }) { // 定义 BattleStripCard 函数，把当前这段处理逻辑封装成可复用入口。
  return (
    <div className="rounded-[20px] border border-[#dbc8ad] bg-[#fffaf2] p-4 shadow-[0_10px_28px_rgba(56,35,20,0.06)]">
      <div className="flex flex-wrap items-center gap-2">
        <span className="rounded-full bg-[#8f3013] px-2.5 py-1 text-[11px] text-[#fff7ed]">{`${TEXT.battleRank} ${battle.rankingIndex}`}</span>
        <div className="text-[16px] font-semibold text-[#2f2318]">{battle.battleLabel}</div>
        <span className={`rounded-full px-2.5 py-1 text-[11px] ${lensClassName(battle.primaryLens || battle.aggregationMode)}`}>{battle.primaryLens || battle.aggregationMode}</span>
      </div>
      <div className="mt-2 flex flex-wrap gap-2 text-[11px] text-[#6d5844]">
        <span>{`${TEXT.attention} ${battle.attentionScore}`}</span>
        <span>{`${TEXT.cohesion} ${battle.cohesionScore}`}</span>
        <span>{`${TEXT.stocks} ${battle.totalStockCount}`}</span>
        <span>{`${TEXT.pureMainline} ${battle.pureStockCount}`}</span>
      </div>
      <div className="mt-3 text-[12px] leading-6 text-[#5b4736]">{battle.summarySentence}</div>
      <div className="mt-3 space-y-2 text-[12px] text-[#5b4736]">
        {battle.leadSummary ? <div>{battle.leadSummary}</div> : null}
        {battle.diffusionSummary ? <div>{battle.diffusionSummary}</div> : null}
        {battle.parallelSummary ? <div>{battle.parallelSummary}</div> : null}
      </div>
    </div>
  );
}

function ThemeHeader({ theme }: { theme: StockThemeBoardGroup }) { // 定义 ThemeHeader 函数，把当前这段处理逻辑封装成可复用入口。
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-2 text-[12px] text-[#5f4b3a]">
        <span className="text-[15px] font-semibold text-[#2f2318]">{`${theme.themeLabel} * ${theme.stockCount}`}</span>
        <span className="rounded-full border border-[#dfcfb5] bg-[#fff7ea] px-2.5 py-1 text-[11px] text-[#7a5838]">{theme.catalystType || TEXT.industryCatalyst}</span>
        <span>{`${TEXT.leader} ${theme.leaderName || '--'}`}</span>
        <span>{`${TEXT.highestBoard} ${theme.maxBoard > 0 ? `${theme.maxBoard}\u677f` : '--'}`}</span>
        <span>{`\u8d77\u7206 ${theme.firstLimitTime || '--'}`}</span>
        <span>{`${TEXT.core} ${theme.coreStockCount}`}</span>
      </div>
      <div className="text-[12px] leading-6 text-[#6d5844]">{theme.catalystSummary || TEXT.catalystPending}</div>
    </div>
  );
}

const StockThemeMiniMapView: React.FC<StockThemeMiniMapViewProps> = ({ date, stocks, onStockClick }) => {
  const [snapshot, setSnapshot] = useState<StockThemeBoardSnapshot | null>(null); // 声明 snapshot 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [loading, setLoading] = useState(false); // 声明 loading 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [error, setError] = useState(''); // 声明 error 状态，用来驱动当前组件对应的界面数据和交互结果。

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
        if (!disposed) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setSnapshot(data); // 更新 Snapshot 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      })
      .catch((err) => {
        if (!disposed) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setError(err instanceof Error ? err.message : `${TEXT.title}\u52a0\u8f7d\u5931\u8d25`); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
          setSnapshot(buildMockSnapshot(date, stocks)); // 更新 Snapshot 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      })
      .finally(() => {
        if (!disposed) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setLoading(false); // 更新 Loading 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      });

    return () => {
      disposed = true;
    };
  }, [date, stocks]);

  const payload = snapshot ?? buildMockSnapshot(date, stocks); // 声明 payload 变量，保存后续逻辑反复要使用的中间结果。
  const { layouts: battleLayouts, unassignedThemes } = useMemo(() => buildBattleThemeLayouts(payload), [payload]); // 声明 { layouts: battle Layouts, unassigned Themes } 变量，保存后续逻辑反复要使用的中间结果。

  return (
    <div className="flex-1 min-h-0 overflow-auto bg-[#f6efdf] p-3">
      <div className="mx-auto max-w-[1680px] space-y-4">
        <div className="rounded-[24px] border border-[#dbc8ad] bg-[#fbf6ed] p-5 shadow-[0_16px_40px_rgba(56,35,20,0.08)]">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="flex items-center gap-3">
              <span className="inline-flex rounded-full bg-[#f6ead5] p-3 text-[#8f3013]">
                <Icons.FileText size={18} />
              </span>
              <div>
                <div className="text-[11px] tracking-[0.18em] text-[#a38363]">{TEXT.title}</div>
                <div className="mt-1 text-lg font-semibold text-[#2f2318]">{TEXT.subtitle}</div>
                <div className="mt-2 text-[13px] leading-6 text-[#6d5844]">{`${TEXT.descriptionPrefix}${payload.actualDate || date}${TEXT.descriptionSuffix}`}</div>
              </div>
            </div>
            <div className="rounded-full border border-[#ead9bf] bg-[#fffaf2] px-3 py-1 text-[12px] text-[#7a5838]">{`${TEXT.reviewDate} ${payload.actualDate || date}`}</div>
          </div>

          <div className="mt-4 grid gap-3 md:grid-cols-2 xl:grid-cols-6">
            {[
              [TEXT.totalLimitUp, String(payload.summary.totalStockCount)],
              [TEXT.battleCount, String(payload.summary.battleCount)],
              [TEXT.eventAxis, String(payload.summary.eventGroupCount)],
              [TEXT.dayTopology, payload.summary.dayTopology || '--'],
              [TEXT.rankingShape, payload.summary.rankingShape || '--'],
              [TEXT.highestBoard, payload.summary.highestBoard > 0 ? `${payload.summary.highestBoard}\u677f` : '--'],
            ].map(([label, value], index) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
              <div key={label} className={`rounded-[18px] border border-[#dbc8ad] px-4 py-3 ${index === 3 ? topologyClassName(payload.summary.dayTopology || '') : 'bg-[#fffaf2]'}`}>
                <div className="text-[11px] tracking-[0.16em] text-[#a38363]">{label}</div>
                <div className="mt-2 text-[22px] font-semibold text-[#2f2318]">{value}</div>
              </div>
            ))}
          </div>

          {payload.summary.manualBoardSource ? (
            <div className="mt-4 flex flex-wrap items-center gap-2 rounded-[18px] border border-[#d8c3a5] bg-[#fff7ea] px-4 py-4 text-[12px] text-[#5b4736]">
              <span className="text-[11px] tracking-[0.14em] text-[#9c7e5f]">{TEXT.manualBoardSource}</span>
              <span className="rounded-full bg-[#8f3013] px-2.5 py-1 text-[11px] text-[#fff7ed]">
                {manualBoardSourceLabel(payload.summary.manualBoardSource)}
              </span>
              <span className="rounded-full border border-[#e4ceb0] bg-[#fffaf2] px-2.5 py-1 text-[11px]">
                {`${TEXT.manualBoardCount} ${payload.summary.manualBoardCount}`}
              </span>
              {payload.summary.manualBoardTopLabels.map((label) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                <span
                  key={`mini-manual-board-${label}`}
                  className="rounded-full border border-[#e4ceb0] bg-[#fbf1df] px-2.5 py-1 text-[11px]"
                >
                  {label}
                </span>
              ))}
            </div>
          ) : null}
        </div>

        {payload.battles.length ? (
          <section className="rounded-[24px] border border-[#dbc8ad] bg-[#fbf6ed] p-5 shadow-[0_16px_40px_rgba(56,35,20,0.08)]">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="text-[11px] tracking-[0.18em] text-[#a38363]">{TEXT.battleSection}</div>
                <div className="mt-1 text-[15px] font-semibold text-[#2f2318]">{payload.summary.topBattleSentence || '\u4ece\u70ed\u70b9\u65b9\u5411\u5feb\u901f\u770b\u6e05\u5f53\u5929\u4e3b\u653b\u6bb5\u548c\u6269\u6563\u6bb5\u3002'}</div>
              </div>
              <div className="rounded-full border border-[#ead9bf] bg-[#fffaf2] px-3 py-1 text-[12px] text-[#7a5838]">{`${TEXT.battleFirst} ${payload.summary.topBattleLabel || '--'}`}</div>
            </div>
            <div className="mt-4 grid gap-3 xl:grid-cols-3">
              {payload.battles.slice(0, 3).map((battle) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                <BattleStripCard key={battle.battleKey} battle={battle} />
              ))}
            </div>
          </section>
        ) : null}

        {payload.eventAxis.length ? (
          <section className="rounded-[24px] border border-[#dbc8ad] bg-[#fbf6ed] p-5 shadow-[0_16px_40px_rgba(56,35,20,0.08)]">
            <div className="text-[11px] tracking-[0.18em] text-[#a38363]">{TEXT.eventAxis}</div>
            <div className="mt-1 text-[15px] font-semibold text-[#2f2318]">{TEXT.eventAxisSubtitle}</div>
            <div className="mt-4 grid gap-3 xl:grid-cols-2">
              {payload.eventAxis.map((group) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                <div key={group.groupKey} className="rounded-[18px] border border-[#ead9bf] bg-[#fffaf2] px-4 py-4">
                  <div className="flex flex-wrap items-center gap-2 text-[12px] text-[#5f4b3a]">
                    <span className="text-[15px] font-semibold text-[#2f2318]">{group.themeLabel}</span>
                    <span className="rounded-full border border-[#ead9bf] bg-[#fff7ea] px-2.5 py-1 text-[11px]">{`${group.stockCount}\u53ea`}</span>
                    <span className="rounded-full bg-[#f3ede3] px-2.5 py-1 text-[11px] text-[#6d5844]">{group.catalystType || TEXT.eventAxis}</span>
                  </div>
                  <div className="mt-2 text-[12px] leading-6 text-[#5b4736]">{group.catalystSummary || TEXT.catalystPending}</div>
                  <div className="mt-3 flex flex-wrap gap-2 text-[11px] text-[#6d5844]">
                    {group.stocks.slice(0, 6).map((item) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                      <span key={`${group.groupKey}-${item.code}`} className="rounded-full border border-[#ead9bf] bg-[#fff7ea] px-2.5 py-1">
                        {`${item.name}${item.board > 0 ? ` ${item.board}\u677f` : ''}`}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </section>
        ) : null}

        <div className="overflow-hidden rounded-[24px] border border-[#dbc8ad] bg-[#fbf6ed] shadow-[0_16px_40px_rgba(56,35,20,0.08)]">
          <div className="overflow-x-auto">
            <table className="min-w-full border-collapse">
              <thead className="sticky top-0 z-10 bg-[#4e7ac7] text-[#fefcf8]">
                <tr className="text-left text-[12px] tracking-[0.12em]">
                  <th className="px-4 py-3 font-semibold">{TEXT.roleHeader}</th>
                  <th className="px-3 py-3 font-semibold">{TEXT.boardHeader}</th>
                  <th className="px-3 py-3 font-semibold">{TEXT.codeHeader}</th>
                  <th className="px-3 py-3 font-semibold">{TEXT.stockHeader}</th>
                  <th className="px-3 py-3 font-semibold">{TEXT.firstSealTimeHeader}</th>
                  <th className="px-3 py-3 font-semibold">{TEXT.floatValueHeader}</th>
                  <th className="px-3 py-3 font-semibold">{TEXT.amountHeader}</th>
                  <th className="px-4 py-3 font-semibold">{TEXT.keywordHeader}</th>
                </tr>
              </thead>
              {battleLayouts.map((layout) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                <tbody key={layout.battle.battleKey} className="border-t border-[#d8c5aa]">
                  <tr className="bg-[#e5d2b4]">
                    <td colSpan={8} className="px-4 py-3">
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div className="min-w-0">
                          <div className="flex flex-wrap items-center gap-2 text-[12px] text-[#5f4b3a]">
                            <span className="rounded-full bg-[#8f3013] px-2.5 py-1 text-[11px] text-[#fff7ed]">{`${TEXT.battleRank} ${layout.battle.rankingIndex}`}</span>
                            <span className="text-[16px] font-semibold text-[#2f2318]">{layout.battle.battleLabel}</span>
                            <span className={`rounded-full px-2.5 py-1 text-[11px] ${lensClassName(layout.battle.primaryLens || layout.battle.aggregationMode)}`}>
                              {layout.battle.primaryLens || layout.battle.aggregationMode}
                            </span>
                          </div>
                          <div className="mt-2 text-[12px] leading-6 text-[#5b4736]">{layout.battle.summarySentence}</div>
                        </div>
                        <div className="flex flex-wrap gap-2 text-[11px] text-[#6d5844]">
                          <span>{`${TEXT.attention} ${layout.battle.attentionScore}`}</span>
                          <span>{`${TEXT.cohesion} ${layout.battle.cohesionScore}`}</span>
                          <span>{`${TEXT.stocks} ${layout.battle.totalStockCount}`}</span>
                          <span>{`${TEXT.pureMainline} ${layout.battle.pureStockCount}`}</span>
                        </div>
                      </div>
                    </td>
                  </tr>
                  {layout.leadGroups.length ? <ThemeBucketLabelRow title={TEXT.lead} summary={layout.battle.leadSummary} colSpan={8} /> : null}
                  {layout.leadGroups.map((theme) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                    <ThemeTableBlock key={`${layout.battle.battleKey}-${theme.groupKey}`} theme={theme} stockMap={stockMap} onStockClick={onStockClick} />
                  ))}
                  {layout.diffusionGroups.length ? <ThemeBucketLabelRow title={TEXT.diffusion} summary={layout.battle.diffusionSummary} colSpan={8} /> : null}
                  {layout.diffusionGroups.map((theme) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                    <ThemeTableBlock key={`${layout.battle.battleKey}-diff-${theme.groupKey}`} theme={theme} stockMap={stockMap} onStockClick={onStockClick} />
                  ))}
                  {layout.parallelGroups.length ? <ThemeBucketLabelRow title={TEXT.parallel} summary={layout.battle.parallelSummary} colSpan={8} /> : null}
                  {layout.parallelGroups.map((theme) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                    <ThemeTableBlock key={`${layout.battle.battleKey}-parallel-${theme.groupKey}`} theme={theme} stockMap={stockMap} onStockClick={onStockClick} />
                  ))}
                </tbody>
              ))}
              {unassignedThemes.length ? (
                <tbody className="border-t border-[#e6d8c2]">
                  <tr className="bg-[#e8e1d5]">
                    <td colSpan={8} className="px-4 py-3">
                      <div className="flex flex-wrap items-center gap-2 text-[13px] text-[#5f4b3a]">
                        <span className="text-[15px] font-semibold text-[#2f2318]">{TEXT.unassignedThemes}</span>
                        <span className="rounded-full bg-[#f3ede3] px-2.5 py-1 text-[11px] text-[#6d5844]">{`${TEXT.stocks} ${unassignedThemes.reduce((acc, theme) => acc + theme.stockCount, 0)}`}</span>
                        <span className="text-[12px] text-[#7a6958]">{TEXT.unassignedThemesDesc}</span>
                      </div>
                    </td>
                  </tr>
                  {unassignedThemes.map((theme) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                    <ThemeTableBlock key={`unassigned-${theme.groupKey}`} theme={theme} stockMap={stockMap} onStockClick={onStockClick} />
                  ))}
                </tbody>
              ) : null}
              <tbody className="border-t border-[#e6d8c2]">
                <tr className="bg-[#e8e1d5]">
                  <td colSpan={8} className="px-4 py-3">
                    <div className="flex flex-wrap items-center gap-2 text-[13px] text-[#5f4b3a]">
                      <span className="text-[15px] font-semibold text-[#2f2318]">{TEXT.mixedBucket}</span>
                      <span className="rounded-full bg-[#f3ede3] px-2.5 py-1 text-[11px] text-[#6d5844]">{`${TEXT.stocks} ${payload.uncertainStocks.length}`}</span>
                      <span className="text-[12px] text-[#7a6958]">{TEXT.catalystPending}</span>
                    </div>
                  </td>
                </tr>
                {payload.uncertainStocks.map((item, index) => { // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                  const stock = stockMap.get(item.code); // 声明 stock 变量，保存后续逻辑反复要使用的中间结果。
                  return (
                    <tr
                      key={`uncertain-${item.code}`}
                      onClick={() => stock && onStockClick(stock)}
                      className={`border-t border-[#f0e6d7] text-[13px] text-[#2f2318] ${stock ? 'cursor-pointer hover:bg-[#fff7ea]' : ''} ${index % 2 === 0 ? 'bg-[#fffaf2]' : 'bg-[#fcf6eb]'}`}
                    >
                      <td className="px-4 py-3">
                        <span className="inline-flex rounded-full bg-[#e5ddd0] px-2.5 py-1 text-[11px] text-[#5f4b3a]">{TEXT.uncertain}</span>
                      </td>
                      <td className="px-3 py-3 font-semibold text-[#8f3013]">{item.board > 0 ? `${item.board}\u677f` : '--'}</td>
                      <td className="px-3 py-3 font-mono text-[12px] text-[#7a5838]">{item.code}</td>
                      <td className="px-3 py-3 font-semibold">{item.name}</td>
                      <td className="px-3 py-3">{item.firstTime || '--'}</td>
                      <td className="px-3 py-3">{formatYi(item.floatVal)}</td>
                      <td className="px-3 py-3">{formatYi(item.amount)}</td>
                      <td className="px-4 py-3 text-[12px] leading-6 text-[#5f4b3a]">{buildKeywordSummary(item)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 text-[12px] text-[#7a6958]">
          <div>{loading ? `\u6b63\u5728\u66f4\u65b0 ${TEXT.title}...` : error ? `\u5df2\u56de\u9000\u5230\u672c\u5730\u793a\u4f8b\uff1a${error}` : TEXT.footerStable}</div>
          <div>{payload.summary.topBattleLabel ? `${TEXT.battleFirst}\uff1a${payload.summary.topBattleLabel}${payload.summary.topLeaderName ? ` / \u4ee3\u8868\u80a1 ${payload.summary.topLeaderName}` : ''}` : '\u6682\u65e0\u660e\u786e\u6700\u5f3a\u65b9\u5411'}</div>
        </div>
      </div>
    </div>
  );
};

export default StockThemeMiniMapView;
