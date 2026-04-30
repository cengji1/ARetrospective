/*
 * 文件说明：个股题材分析组件。
 * 作用：服务于涨停复盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useEffect, useMemo, useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import type {
  Stock,
  StockThemeAnalysisSnapshot,
  StockThemeEvidence,
  StockThemeTag,
} from '../../types/stock';
import { shouldUseMock } from '../../services/apiClient'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { fetchStockThemeAnalysis } from '../../services/themeAnalysisService'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface StockThemeAnalysisCardProps {
  stock: Stock;
  date: string;
}

function toThemeTag(label: string, score: number): StockThemeTag { // 定义 toThemeTag 函数，把当前这段处理逻辑封装成可复用入口。
  return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    key: label,
    label,
    score,
  };
}

function buildFallbackEvidence(stock: Stock): StockThemeEvidence[] { // 定义 buildFallbackEvidence 函数，把当前这段处理逻辑封装成可复用入口。
  const text = stock.reason?.trim(); // 声明 text 变量，保存后续逻辑反复要使用的中间结果。
  if (!text) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return []; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }

  const chunks = text
    .split(/[;；。]/)
    .map((item) => item.trim()) // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
    .filter(Boolean) // 按当前条件过滤列表，只保留后续界面需要展示的那部分数据。
    .slice(0, 3);

  return chunks.map((chunk, index) => ({ // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    id: `fallback-${index + 1}`,
    title: '本地回退证据',
    rawText: chunk,
    sourceType: 'local',
    factType: 'fallback',
    actionType: 'fallback',
    sourceDate: '',
    freshnessBucket: 'undated',
    counterparty: '',
    quantitySignals: [],
    themeCandidates: [],
    sourceStrengthScore: 2,
    directnessScore: 40,
    evidenceScore: 40,
  }));
}

function buildFallbackThemeAnalysis(stock: Stock, date: string): StockThemeAnalysisSnapshot { // 定义 buildFallbackThemeAnalysis 函数，把当前这段处理逻辑封装成可复用入口。
  const primaryLabel = stock.concepts[0] || '待确认主题'; // 声明 primary Label 变量，保存后续逻辑反复要使用的中间结果。
  const secondaryThemes = stock.concepts.slice(1, 4).map((item) => toThemeTag(item, 42)); // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
  const backgroundThemes = stock.concepts.slice(4, 6).map((item) => toThemeTag(item, 30)); // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
  const driverEvidence = buildFallbackEvidence(stock); // 声明 driver Evidence 变量，保存后续逻辑反复要使用的中间结果。
  const companyEvidenceScore = stock.reason?.trim() ? 46 : 28; // 声明 company Evidence Score 变量，保存后续逻辑反复要使用的中间结果。
  const marketConfirmationScore = Math.min(
    92,
    28 + stock.board * 14 + (stock.openCount === 0 ? 10 : 0),
  );
  const themeAlignmentScore = Math.round(
    companyEvidenceScore * 0.68 + marketConfirmationScore * 0.32,
  );

  return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    requestedDate: date,
    actualDate: date,
    mode: 'close',
    code: stock.code,
    name: stock.name,
    version: 'stock_theme_analysis_fallback',
    themeStatus: 'uncertain',
    primaryThemeKey: '',
    primaryThemeLabel: primaryLabel,
    parentThemeKey: '',
    parentThemeLabel: '',
    confidence: 0.35,
    timingRole: stock.board >= 3 ? 'core' : 'isolated',
    leaderStatus: 'no_clear_leader',
    leaderCode: '',
    leaderName: '',
    leaderFirstTime: '',
    coreEligible: false,
    companyEvidenceScore,
    marketConfirmationScore,
    catalystAlignmentScore: 0,
    themeAlignmentScore,
    themeNote:
      stock.reason?.trim() || '当前使用本地回退结果，题材归因服务恢复后会展示更完整的主驱动与证据。',
    peerContext: [
      `复盘日期 ${date}`,
      `${stock.board <= 1 ? '首板' : `${stock.board} 连板`} / ${stock.openCount} 次开板`,
    ],
    primaryTheme: toThemeTag(primaryLabel, themeAlignmentScore),
    secondaryThemes,
    backgroundThemes,
    driverEvidence,
    linkedExternalCatalysts: [],
    updatedAt: '',
  };
}

function statusLabel(status: string): string { // 定义 statusLabel 函数，把当前这段处理逻辑封装成可复用入口。
  if (status === 'known') return '已确认主题'; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (status === 'emerging') return '新兴主题'; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  return '待确认'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function statusClassName(status: string): string { // 定义 statusClassName 函数，把当前这段处理逻辑封装成可复用入口。
  if (status === 'known') return 'bg-[#eefaf7] text-[#0f766e]'; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (status === 'emerging') return 'bg-[#fff7df] text-[#9a6700]'; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  return 'bg-[#f2f4f7] text-[#4b5563]'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function roleLabel(role: string): string { // 定义 roleLabel 函数，把当前这段处理逻辑封装成可复用入口。
  switch (role) {
    case 'leader':
      return '龙头'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    case 'core':
      return '中军'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    case 'elastic':
      return '弹性'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    case 'late_follower':
      return '后排跟随'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    case 'isolated':
      return '孤立异动'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    default:
      return '位置待确认'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
}

function leaderStatusLabel(status: string): string { // 定义 leaderStatusLabel 函数，把当前这段处理逻辑封装成可复用入口。
  switch (status) {
    case 'clear_leader':
      return '明确龙头'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    case 'contested_leader':
      return '竞争龙头'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    case 'first_mover_only':
      return '先手试盘'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    case 'no_clear_leader':
      return '暂无明确龙头'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    default:
      return '龙头待确认'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
}

function sourceLabel(sourceType: string): string { // 定义 sourceLabel 函数，把当前这段处理逻辑封装成可复用入口。
  switch (sourceType) {
    case 'announcement':
      return '公告/合同'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    case 'investor_relations':
      return '调研/互动'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    case 'annual_report':
      return '定期报告'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    case 'media':
      return '外部催化'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    case 'headline_tag':
      return '标题标签'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    case 'local':
      return '本地回退'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    default:
      return '正文证据'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
}

function MetricCard(props: { label: string; value: number; tone: string }) { // 定义 MetricCard 函数，把当前这段处理逻辑封装成可复用入口。
  return (
    <div className="rounded-[18px] border border-[#ead9bf] bg-[#fffaf2] px-3 py-3">
      <div className="text-[11px] text-[#8d7458]">{props.label}</div>
      <div className={`mt-1 font-mono text-2xl font-semibold ${props.tone}`}>{props.value}</div>
    </div>
  );
}

const StockThemeAnalysisCard: React.FC<StockThemeAnalysisCardProps> = ({ stock, date }) => {
  const [analysis, setAnalysis] = useState<StockThemeAnalysisSnapshot | null>(null); // 声明 analysis 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [loading, setLoading] = useState(false); // 声明 loading 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [error, setError] = useState(''); // 声明 error 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [isDesktop, setIsDesktop] = useState( // 声明 isDesktop 状态，用来驱动当前组件对应的界面数据和交互结果。
    () => typeof window === 'undefined' || window.innerWidth >= 1024,
  );
  const [showAllEvidence, setShowAllEvidence] = useState(false); // 声明 showAllEvidence 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [showAllPeerContext, setShowAllPeerContext] = useState(false); // 声明 showAllPeerContext 状态，用来驱动当前组件对应的界面数据和交互结果。

  const fallback = useMemo(() => buildFallbackThemeAnalysis(stock, date), [date, stock]); // 缓存 fallback 这份派生结果，避免每次渲染都重复执行相同计算。
  const active = analysis ?? fallback; // 声明 active 变量，保存后续逻辑反复要使用的中间结果。
  const visibleEvidence =
    isDesktop || showAllEvidence ? active.driverEvidence : active.driverEvidence.slice(0, 2);
  const hiddenEvidenceCount = Math.max(0, active.driverEvidence.length - visibleEvidence.length); // 声明 hidden Evidence Count 变量，保存后续逻辑反复要使用的中间结果。
  const visiblePeerContext =
    isDesktop || showAllPeerContext ? active.peerContext : active.peerContext.slice(0, 2);
  const hiddenPeerContextCount = Math.max(
    0,
    active.peerContext.length - visiblePeerContext.length,
  );

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    const updateViewport = () => { // 定义 updateViewport 这段可复用处理逻辑，集中处理当前组件的业务行为。
      setIsDesktop(window.innerWidth >= 1024); // 更新 Is Desktop 对应的组件状态，驱动界面内容或交互反馈同步变化。
    };

    updateViewport();
    window.addEventListener('resize', updateViewport); // 绑定浏览器事件监听，让组件可以响应外部交互或环境变化。
    return () => {
      window.removeEventListener('resize', updateViewport); // 移除前面绑定的浏览器事件监听，避免组件卸载后残留副作用。
    };
  }, []);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    setShowAllEvidence(false); // 更新 Show All Evidence 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setShowAllPeerContext(false); // 更新 Show All Peer Context 对应的组件状态，驱动界面内容或交互反馈同步变化。
  }, [stock.code, date]);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    let disposed = false; // 声明 disposed 变量，用来在后续分支处理中逐步更新这份临时结果。

    setAnalysis(null); // 更新 Analysis 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setError(''); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。

    if (shouldUseMock()) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      setAnalysis(buildFallbackThemeAnalysis(stock, date)); // 更新 Analysis 对应的组件状态，驱动界面内容或交互反馈同步变化。
      return () => {
        disposed = true;
      };
    }

    setLoading(true); // 更新 Loading 对应的组件状态，驱动界面内容或交互反馈同步变化。
    fetchStockThemeAnalysis(date, stock.code, { mode: 'close' })
      .then((data) => {
        if (!disposed) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setAnalysis(data); // 更新 Analysis 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      })
      .catch((err) => {
        if (!disposed) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setError(err instanceof Error ? err.message : '题材归因服务暂不可用'); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
          setAnalysis(buildFallbackThemeAnalysis(stock, date)); // 更新 Analysis 对应的组件状态，驱动界面内容或交互反馈同步变化。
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
  }, [date, stock]);

  return (
    <div className="rounded-[24px] border border-[#dbc8ad] bg-[#fbf6ed] p-4 shadow-[0_16px_40px_rgba(56,35,20,0.08)]">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <span className="inline-flex rounded-full bg-[#f6ead5] p-2 text-[#8f3013]">
            <Icons.Layers size={16} />
          </span>
          <div>
            <div className="text-[11px] font-medium tracking-[0.18em] text-[#a38363]">
              收盘题材归因
            </div>
            <div className="mt-1 text-sm font-semibold text-[#2f2318]">
              主驱动、板块位置与关键证据
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className={`rounded-full px-3 py-1 text-[11px] ${statusClassName(active.themeStatus)}`}>
            {statusLabel(active.themeStatus)}
          </span>
          <span className="rounded-full border border-[#ead9bf] bg-[#fffaf2] px-3 py-1 text-[11px] text-[#7a5838]">
            {roleLabel(active.timingRole)}
          </span>
          {active.coreEligible ? (
            <span className="rounded-full bg-[#fff1e6] px-3 py-1 text-[11px] text-[#8f3013]">
              核心观察股
            </span>
          ) : null}
        </div>
      </div>

      <div className="mt-4 grid gap-3 sm:grid-cols-3">
        <MetricCard label="归因总分" value={active.themeAlignmentScore} tone="text-[#8f3013]" />
        <MetricCard label="公司证据" value={active.companyEvidenceScore} tone="text-[#0f766e]" />
        <MetricCard label="市场确认" value={active.marketConfirmationScore} tone="text-[#b45309]" />
      </div>

      <div className="mt-4 rounded-[20px] border border-[#ead9bf] bg-[#fffaf2] px-4 py-4">
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-full bg-[#8f3013] px-3 py-1 text-[11px] text-white">
            {active.primaryThemeLabel || '待确认主题'}
          </span>
          {active.parentThemeLabel && active.parentThemeLabel !== active.primaryThemeLabel ? (
            <span className="rounded-full border border-[#ead9bf] bg-[#f8efdf] px-3 py-1 text-[11px] text-[#6a523d]">
              {`父主题 ${active.parentThemeLabel}`}
            </span>
          ) : null}
          <span className="rounded-full border border-[#ead9bf] bg-[#f8efdf] px-3 py-1 text-[11px] text-[#6a523d]">
            {`置信度 ${Math.round(active.confidence * 100)}%`}
          </span>
        </div>
        <div className="mt-3 text-[13px] leading-6 text-[#4d3a2a]">{active.themeNote}</div>
      </div>

      <div className="mt-4 grid gap-4 xl:grid-cols-[minmax(0,1.05fr)_minmax(0,0.95fr)]">
        <div className="space-y-4">
          <div className="rounded-[20px] border border-[#ead9bf] bg-[#fffaf2] px-4 py-4">
            <div className="text-[11px] font-medium tracking-[0.18em] text-[#a38363]">概念结构</div>
            <div className="mt-3 flex flex-wrap gap-2">
              {active.secondaryThemes.map((theme) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                <span
                  key={`secondary-${theme.key}-${theme.label}`}
                  className="rounded-full border border-[#efcf9f] bg-[#fff7df] px-3 py-1 text-[11px] text-[#9a6700]"
                >
                  {theme.label}
                </span>
              ))}
              {active.backgroundThemes.map((theme) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                <span
                  key={`background-${theme.key}-${theme.label}`}
                  className="rounded-full border border-[#d9d9d9] bg-[#f5f5f5] px-3 py-1 text-[11px] text-[#5b6470]"
                >
                  {`背景 ${theme.label}`}
                </span>
              ))}
              {!active.secondaryThemes.length && !active.backgroundThemes.length ? (
                <span className="text-[12px] text-[#8d7458]">
                  当前没有额外的次级或背景概念。
                </span>
              ) : null}
            </div>
          </div>

          <div className="rounded-[20px] border border-[#ead9bf] bg-[#fffaf2] px-4 py-4">
            <div className="flex flex-wrap items-center gap-2">
              <div className="text-[11px] font-medium tracking-[0.18em] text-[#a38363]">板块位置</div>
              <span className="rounded-full bg-[#f6ead5] px-3 py-1 text-[11px] text-[#7a5838]">
                {leaderStatusLabel(active.leaderStatus)}
              </span>
            </div>

            <div className="mt-3 grid gap-3 sm:grid-cols-2">
              <div className="rounded-[16px] border border-[#ead9bf] bg-[#f8efdf] px-3 py-3">
                <div className="text-[11px] text-[#8d7458]">当前角色</div>
                <div className="mt-1 text-base font-semibold text-[#2f2318]">
                  {roleLabel(active.timingRole)}
                </div>
              </div>
              <div className="rounded-[16px] border border-[#ead9bf] bg-[#f8efdf] px-3 py-3">
                <div className="text-[11px] text-[#8d7458]">板块锚点</div>
                <div className="mt-1 text-base font-semibold text-[#2f2318]">
                  {active.leaderName
                    ? `${active.leaderName} ${active.leaderFirstTime}`
                    : '待确认'}
                </div>
              </div>
            </div>

            {active.peerContext.length > 0 ? (
              <div className="mt-3 space-y-2">
                {visiblePeerContext.map((item) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                  <div
                    key={item}
                    className="rounded-[14px] border border-[#ead9bf] bg-[#fffaf2] px-3 py-2 text-[12px] text-[#5b4736]"
                  >
                    {item}
                  </div>
                ))}
                {!isDesktop && hiddenPeerContextCount > 0 ? (
                  <button
                    type="button"
                    onClick={() => setShowAllPeerContext((value) => !value)} // 更新 Show All Peer Context 对应的组件状态，驱动界面内容或交互反馈同步变化。
                    className="inline-flex items-center gap-1 rounded-full border border-[#d9c7ac] bg-[#f8efdf] px-3 py-1 text-[11px] text-[#7a5838]"
                  >
                    {showAllPeerContext ? '收起板块位置' : `展开剩余 ${hiddenPeerContextCount} 条`}
                    <Icons.ChevronDown
                      size={12}
                      className={`transition-transform ${showAllPeerContext ? 'rotate-180' : ''}`}
                    />
                  </button>
                ) : null}
              </div>
            ) : null}
          </div>
        </div>

        <div className="rounded-[20px] border border-[#ead9bf] bg-[#fffaf2] px-4 py-4">
          <div className="flex items-center gap-2">
            <span className="inline-flex rounded-full bg-[#f6ead5] p-2 text-[#8f3013]">
              <Icons.FileText size={14} />
            </span>
            <div>
              <div className="text-[11px] font-medium tracking-[0.18em] text-[#a38363]">关键证据</div>
              <div className="mt-1 text-sm font-semibold text-[#2f2318]">
                从涨停解析里抽取的核心归因片段
              </div>
            </div>
          </div>

          <div className="mt-4 space-y-3">
            {active.driverEvidence.length > 0 ? (
              visibleEvidence.map((evidence) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                <div
                  key={evidence.id}
                  className="rounded-[18px] border border-[#ead9bf] bg-[#fffaf2] px-4 py-3"
                >
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded-full bg-[#fff1e6] px-2.5 py-1 text-[10px] text-[#8f3013]">
                      {sourceLabel(evidence.sourceType)}
                    </span>
                    <span className="rounded-full bg-[#f8efdf] px-2.5 py-1 text-[10px] text-[#7a5838]">
                      {`证据分 ${evidence.evidenceScore}`}
                    </span>
                    {evidence.counterparty ? (
                      <span className="rounded-full bg-[#eefaf7] px-2.5 py-1 text-[10px] text-[#0f766e]">
                        {evidence.counterparty}
                      </span>
                    ) : null}
                  </div>

                  <div className="mt-2 text-[13px] leading-6 text-[#3f3022]">{evidence.rawText}</div>

                  {evidence.quantitySignals.length > 0 || evidence.themeCandidates.length > 0 ? (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {evidence.quantitySignals.map((item) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                        <span
                          key={`${evidence.id}-${item}`}
                          className="rounded-full border border-[#d9c7ac] bg-[#f8efdf] px-2.5 py-1 text-[10px] text-[#6a523d]"
                        >
                          {item}
                        </span>
                      ))}
                      {evidence.themeCandidates.map((item) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                        <span
                          key={`${evidence.id}-${item.key}-${item.label}`}
                          className="rounded-full border border-[#ead9bf] bg-[#fff7df] px-2.5 py-1 text-[10px] text-[#9a6700]"
                        >
                          {item.label}
                        </span>
                      ))}
                    </div>
                  ) : null}
                </div>
              ))
            ) : (
              <div className="rounded-[16px] border border-[#ead9bf] bg-[#f8efdf] px-3 py-3 text-[12px] text-[#5b4736]">
                暂无可展示的结构化证据，当前仅保留基础题材定位。
              </div>
            )}
            {!isDesktop && hiddenEvidenceCount > 0 ? (
              <button
                type="button"
                onClick={() => setShowAllEvidence((value) => !value)} // 更新 Show All Evidence 对应的组件状态，驱动界面内容或交互反馈同步变化。
                className="inline-flex items-center gap-1 rounded-full border border-[#d9c7ac] bg-[#f8efdf] px-3 py-1 text-[11px] text-[#7a5838]"
              >
                {showAllEvidence ? '收起证据' : `展开剩余 ${hiddenEvidenceCount} 条证据`}
                <Icons.ChevronDown
                  size={12}
                  className={`transition-transform ${showAllEvidence ? 'rotate-180' : ''}`}
                />
              </button>
            ) : null}
          </div>
        </div>
      </div>

      {error ? (
        <div className="mt-3 text-[11px] text-[#8d7458]">{`已回退到本地结果：${error}`}</div>
      ) : null}
      {loading ? <div className="mt-3 text-[11px] text-[#8d7458]">题材归因更新中...</div> : null}
    </div>
  );
};

export default StockThemeAnalysisCard;
