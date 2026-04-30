/*
 * 文件说明：首页短线仪表盘容器页面。
 * 作用：负责组装页面级组件、请求数据并承接导航进入后的主要业务视图。
 */

import React, { useEffect, useMemo, useState } from 'react'; // 引入页面状态、派生计算和副作用能力。
import { useNavigate } from 'react-router-dom'; // 页面内跳转到其他功能页。
import { Icons } from '../components/common/Icons'; // 首页用到的图标集合。
import NavBar from '../components/common/NavBar'; // 顶部主导航。
import SubNavBar from '../components/common/SubNavBar'; // 首页二级导航。
import DashboardCard from '../components/common/DashboardCard'; // 首页统一卡片容器。
import SentimentCycle from '../components/home/SentimentCycle'; // 情绪周期组件。
import MarketOverview from '../components/home/MarketOverview'; // 大盘概览组件。
import HomeLadder from '../components/home/HomeLadder'; // 连板天梯组件。
import SectionLoading from '../components/common/SectionLoading'; // 懒加载组件时的占位态。
import { STOCK_DB } from '../mocks/stockData'; // mock 模式下的股票池数据。
import { formatMoney } from '../utils/format'; // 金额格式化工具。
import { formatLocalDate } from '../utils/date'; // 日期格式化工具。
import {
  fetchSnapshot,
  buildLadderFromStocks,
  fetchNews,
} from '../services/homeService';
import type { SnapshotData } from '../services/homeService';
import { shouldUseMock } from '../services/apiClient';
import { fetchDragonList } from '../services/dragonService';
import { prefetchNewsNowHome } from '../services/newsNowService';
import type {
  FriedStock,
  Stock,
  NewsItem,
  LadderTier,
  HomeMarket,
  PromotionStat,
} from '../types/stock';
import {
  HOME_MARKET as MOCK_HOME_MARKET,
  HOME_LADDER as MOCK_HOME_LADDER,
  NEWS_FEED as MOCK_NEWS_FEED,
} from '../mocks/homeData';
import { useTimeMachine } from '../context/TimeMachineContext';

interface SectorDigest {
  name: string;
  limitUpCount: number;
  leaderName: string;
  leaderBoard: number;
  leaderChange: number;
  totalSealMoney: number;
  reason: string;
}

interface DragonDigest {
  code: string;
  name: string;
}

const NEWSNOW_PREFETCH_INTERVAL_MS = 90_000; // 首页预热 NewsNow 数据的轮询间隔。
const SentimentGauge = React.lazy(() => import('../components/home/SentimentGauge')); // 情绪温度计按需加载。
const AiReportModal = React.lazy(() => import('../components/home/AiReportModal')); // AI 报告弹窗按需加载。

const LiveClock: React.FC = () => {
  const [currentTime, setCurrentTime] = useState(() => new Date().toLocaleTimeString()); // 顶部时钟当前显示时间。

  useEffect(() => {
    const timer = window.setInterval(() => {
      setCurrentTime(new Date().toLocaleTimeString());
    }, 1000);
    return () => window.clearInterval(timer);
  }, []);

  return <span className="text-[11px] font-mono">{currentTime}</span>;
};

function resolveDragonRows( // 统一整理首页龙虎榜摘要展示的股票列表。
  snapshot: SnapshotData,
  stocks: Stock[],
  dragonItems: { code: string; name: string }[],
): DragonDigest[] {
  if (dragonItems.length > 0) {
    const seen = new Set<string>();
    return dragonItems
      .filter((item) => {
        if (!item.code || seen.has(item.code)) {
          return false;
        }
        seen.add(item.code);
        return true;
      })
      .slice(0, 5)
      .map((item) => ({
        code: item.code,
        name: item.name || '--',
      }));
  }

  const stockMap = new Map(stocks.map((item) => [item.code, item.name]));
  return (snapshot.dragonCodes || []).slice(0, 5).map((code) => ({
    code,
    name: stockMap.get(code) || '--',
  }));
}

const EMPTY_MARKET: HomeMarket = { // 后端暂无市场数据时的首页兜底结构。
  indices: [],
  sentiment: {
    score: 0,
    temperature: '未知',
    limitUpCount: 0,
    limitDownCount: 0,
    friedRate: '0%',
    yesterdayPremium: '0%',
  },
  distribution: { up: 0, down: 0, flat: 0 },
};

const HomePage: React.FC<{ onSearchClick?: () => void }> = ({
  onSearchClick,
}) => {
  const navigate = useNavigate(); // 用于跳转到龙虎榜、竞价等详情页面。
  const { selectedDate, todayStr } = useTimeMachine(); // 当前首页应展示的目标日期。
  const isMock = shouldUseMock(); // 是否直接使用本地 mock 数据。
  const [isReportOpen, setIsReportOpen] = useState(false); // AI 报告弹窗开关。


  const [market, setMarket] = useState<HomeMarket>(
    isMock ? MOCK_HOME_MARKET : EMPTY_MARKET,
  ); // 首页顶部市场概览数据。
  const [stocks, setStocks] = useState<Stock[]>(
    isMock ? (STOCK_DB as Stock[]) : [],
  ); // 当日涨停股票样本。
  const [ladder, setLadder] = useState<LadderTier[]>(
    isMock ? MOCK_HOME_LADDER : [],
  ); // 连板梯队展示数据。
  const [newsFeed, setNewsFeed] = useState<NewsItem[]>(
    isMock ? MOCK_NEWS_FEED : [],
  ); // 首页右上角新闻快讯。
  const [friedStocks, setFriedStocks] = useState<FriedStock[]>([]); // 炸板股摘要数据。
  const [promotionStats, setPromotionStats] = useState<PromotionStat[]>([]); // 连板晋级漏斗数据。
  const [cycleResult, setCycleResult] = useState<SnapshotData['cycleResult']>(
    null,
  ); // 情绪周期识别结果。
  const [dragonRows, setDragonRows] = useState<DragonDigest[]>([]); // 首页龙虎榜摘要行。
  const [requestedDate, setRequestedDate] = useState(formatLocalDate()); // 前端请求的目标日期。
  const [snapshotDate, setSnapshotDate] = useState(formatLocalDate()); // 后端实际返回的数据日期。
  const [marketDataAvailable, setMarketDataAvailable] = useState(true); // 后端是否确认存在市场快照。
  const [loading, setLoading] = useState(false); // 首页首屏加载状态。
  const [loadError, setLoadError] = useState(''); // 首页错误提示文案。

  useEffect(() => {
    if (isMock) {
      return;
    }
    const runPrefetch = () => { // 预热 NewsNow 首页快讯缓存，降低切页等待时间。
      if (document.visibilityState !== 'visible') {
        return; // 页面不可见时不做预取，避免浪费请求。
      }
      void prefetchNewsNowHome('finance', 10, 3, { force: true }); // 主动预热“关注”栏目首页卡片会用到的数据。
    };
    runPrefetch(); // 首次进入首页时立即预热一次。
    const handleVisibilityChange = () => {
      if (document.visibilityState === 'visible') {
        runPrefetch(); // 切回前台标签页时补一次预热，降低信息过期概率。
      }
    };
    const timer = window.setInterval(runPrefetch, NEWSNOW_PREFETCH_INTERVAL_MS); // 定时刷新首页快讯缓存。
    document.addEventListener('visibilitychange', handleVisibilityChange); // 监听页面可见性切换。
    return () => {
      window.clearInterval(timer); // 页面卸载时清理轮询定时器。
      document.removeEventListener('visibilitychange', handleVisibilityChange); // 同时移除可见性监听。
    };
  }, [isMock]);


  useEffect(() => {
    let cancelled = false;
    const load = async () => { // 依据时间机器日期刷新首页聚合快照。
      setLoading(true); // 开始首页主数据加载。
      setLoadError(''); // 先清空旧错误提示。
      const targetDate =
        selectedDate === 'today' ? todayStr || formatLocalDate() : selectedDate; // 把时间机器里的 today 解析成真实日期字符串。
      setRequestedDate(targetDate); // 记录本次前端实际请求的目标日期。
      try {
        const snapshot = await fetchSnapshot(targetDate); // 拉取首页市场、涨停、情绪等核心快照。
        const canShowRealtimeNews =
          targetDate === formatLocalDate() && snapshot.actualDate === formatLocalDate(); // 只有当天且后端也返回当天数据时才展示实时快讯。
        const [resolvedNews, dragonList] = await Promise.all([ // 并行拉取首页新闻和龙虎榜摘要，减少等待时间。
          canShowRealtimeNews ? fetchNews(snapshot.actualDate).catch(() => []) : Promise.resolve([]), // 非当天场景直接返回空新闻，避免错把历史页显示成实时快讯。
          fetchDragonList(snapshot.actualDate).catch(() => []), // 龙虎榜失败时降级为空数组，不阻断首页主体。
        ]);
        const resolvedDragonRows = resolveDragonRows(
          snapshot,
          snapshot.stocks,
          dragonList.map((item) => ({
            code: item.code,
            name: item.name,
          })),
        );

        if (cancelled) {
          return; // 组件已卸载时丢弃异步结果，避免 setState 警告。
        }

        setSnapshotDate(snapshot.actualDate || targetDate); // 记录后端实际对齐后的交易日。
        setMarketDataAvailable(snapshot.marketDataAvailable !== false); // 标记当日是否存在有效市场快照。
        setMarket(snapshot.market); // 更新顶部市场概览。
        setStocks(snapshot.stocks); // 更新涨停股票样本。
        setLadder(buildLadderFromStocks(snapshot.stocks)); // 重新根据股票池生成连板天梯。
        setFriedStocks(snapshot.friedStocks); // 更新炸板股摘要。
        setPromotionStats(snapshot.promotionStats); // 更新晋级漏斗。
        setCycleResult(snapshot.cycleResult); // 更新情绪周期判断。
        setDragonRows(resolvedDragonRows); // 更新龙虎榜摘要行。
        setNewsFeed(resolvedNews); // 更新首页新闻快讯。
      } catch (err) {
        console.error('首页数据加载失败:', err);
        if (cancelled) {
          return; // 卸载后不再处理错误回退。
        }
        setLoadError('实时数据加载失败，请检查后端服务与同步状态。'); // 页面提示当前首页数据源异常。
        if (!isMock) {
          setMarket(EMPTY_MARKET); // 真接口失败时把市场概览退回空结构。
          setStocks([]); // 清空涨停股样本。
          setLadder([]); // 清空连板天梯。
          setNewsFeed([]); // 清空快讯，避免继续显示旧消息。
          setFriedStocks([]); // 清空炸板数据。
          setPromotionStats([]); // 清空晋级统计。
          setCycleResult(null); // 清空情绪周期结果。
          setDragonRows([]); // 清空龙虎榜摘要。
          setMarketDataAvailable(false); // 标记当前没有可用市场数据。
          setSnapshotDate(targetDate); // 保留请求日期，便于用户知道当前看的是哪一天。
        }
      } finally {
        if (!cancelled) {
          setLoading(false); // 请求结束后关闭首页加载状态。
        }
      }
    };
    void load(); // 立即执行首页数据加载。

    return () => {
      cancelled = true; // 卸载时标记本轮请求结果无效。
    };
  }, [isMock, selectedDate, todayStr]);

  const sectorCards = useMemo<SectorDigest[]>(() => {
    const map = new Map<string, Stock[]>();
    for (const stock of stocks) {
      const concept = stock.concepts[0];
      if (!concept) {
        continue;
      }
      if (!map.has(concept)) {
        map.set(concept, []);
      }
      map.get(concept)!.push(stock);
    }
    return Array.from(map.entries())
      .map(([name, list]) => {
        const leader = [...list].sort((a, b) => {
          if (a.board !== b.board) {
            return b.board - a.board;
          }
          return a.sealTime.localeCompare(b.sealTime);
        })[0];
        return {
          name,
          limitUpCount: list.length,
          leaderName: leader?.name || '--',
          leaderBoard: leader?.board || 0,
          leaderChange: leader?.limitPct || 0,
          totalSealMoney: list.reduce((sum, row) => sum + row.sealMoney, 0),
          reason: leader?.reason || '',
        };
      })
      .sort((a, b) => {
        if (a.limitUpCount !== b.limitUpCount) {
          return b.limitUpCount - a.limitUpCount;
        }
        return b.totalSealMoney - a.totalSealMoney;
      });
  }, [stocks]);

  const promotionSummary = useMemo(() => {
    const total = promotionStats.reduce((sum, item) => sum + item.total, 0);
    const success = promotionStats.reduce((sum, item) => sum + item.success, 0);
    const rate =
      total > 0 ? `${Math.round((success / total) * 100)}%` : '--';
    return { success, total, rate };
  }, [promotionStats]);

  const totalAmount =
    market.indices.find((index) => Boolean(index.amount && index.amount.trim()))?.amount || '--';
  const coreCompare = market.coreCompare ?? null;
  const formatCompare = (value: number | null | undefined, suffix = ''): string => {
    if (value === null || value === undefined) {
      return '较昨 --';
    }
    const sign = value > 0 ? '+' : '';
    return `较昨 ${sign}${value}${suffix}`;
  };
  const formatCompareFloat = (value: number | null | undefined, suffix = ''): string => {
    if (value === null || value === undefined) {
      return '较昨 --';
    }
    const sign = value > 0 ? '+' : '';
    return `较昨 ${sign}${value.toFixed(2)}${suffix}`;
  };
  const moneyEffect =
    market.sentiment.score >= 70
      ? '强'
      : market.sentiment.score >= 40
        ? '中'
        : '弱';
  const totalDistribution =
    market.distribution.up + market.distribution.down + market.distribution.flat;
  const upRateLabel =
    totalDistribution > 0
      ? `${((market.distribution.up / totalDistribution) * 100).toFixed(1)}%`
      : '--';
  const downRateLabel =
    totalDistribution > 0
      ? `${((market.distribution.down / totalDistribution) * 100).toFixed(1)}%`
      : '--';
  const flatRateLabel =
    totalDistribution > 0
      ? `${((market.distribution.flat / totalDistribution) * 100).toFixed(1)}%`
      : '--';
  const upDownRatioLabel =
    market.distribution.down > 0
      ? (market.distribution.up / market.distribution.down).toFixed(2)
      : market.distribution.up > 0
        ? '∞'
        : '--';
  const coreMetrics = [
    {
      label: '涨停家数',
      value: String(market.sentiment.limitUpCount),
      color: 'text-red-500',
      compare: formatCompare(coreCompare?.limitUpDelta, '家'),
    },
    {
      label: '跌停家数',
      value: String(market.sentiment.limitDownCount),
      color: 'text-green-500',
      compare: formatCompare(coreCompare?.limitDownDelta, '家'),
    },
    {
      label: '连板晋级',
      value: `${promotionSummary.success}/${promotionSummary.total || 0}`,
      color: 'text-yellow-500',
      compare: formatCompare(coreCompare?.promotionSuccessDelta, '只'),
    },
    {
      label: '晋级率',
      value: promotionSummary.rate,
      color: 'text-gray-300',
      compare: formatCompareFloat(coreCompare?.promotionRateDelta, '%'),
    },
    {
      label: '市场量能',
      value: totalAmount,
      color: 'text-gray-300',
      compare: formatCompareFloat(coreCompare?.totalAmountDelta, '亿'),
    },
  ];

  const todayDate = formatLocalDate();
  const isTodayRequest = requestedDate === todayDate;
  const usingFallbackTradeDate = isTodayRequest && snapshotDate !== requestedDate;
  const isCurrentTradeDayView = isTodayRequest && !usingFallbackTradeDate;
  const pendingEmptyMessage = isCurrentTradeDayView ? '当日数据暂未更新' : '暂无数据';

  const missingTodaySections = useMemo(() => {
    if (!isCurrentTradeDayView) {
      return [] as string[];
    }
    const sections: string[] = [];
    if (!marketDataAvailable || market.indices.length === 0) {
      sections.push('指数与情绪');
    }
    if (ladder.length === 0) {
      sections.push('连板天梯');
    }
    if (sectorCards.length === 0) {
      sections.push('主线题材');
    }
    if (dragonRows.length === 0) {
      sections.push('龙虎榜');
    }
    return sections;
  }, [
    dragonRows.length,
    isCurrentTradeDayView,
    ladder.length,
    market.indices.length,
    marketDataAvailable,
    sectorCards.length,
  ]);

  return (
    <div className="h-full flex flex-col bg-[#efe3cf] text-[#1f1a15] overflow-hidden">
      <NavBar onSearchClick={onSearchClick} />
      <SubNavBar
        leftActions={
          <button
            onClick={() => setIsReportOpen(true)}
            className="flex items-center gap-1.5 px-3 py-1 text-xs rounded border border-[#3b2e21] text-gray-400 hover:text-white hover:border-blue-500 transition-colors"
          >
            <Icons.FileText size={11} className="text-blue-400" />
            生成复盘
          </button>
        }
        rightActions={
          <>
            <span
              className={`flex items-center gap-1 text-[11px] ${
                loadError
                  ? 'text-yellow-400'
                  : loading
                    ? 'text-blue-400'
                    : 'text-green-500'
              }`}
            >
              <Icons.Activity size={11} />
              {loadError ? '实时数据异常' : loading ? '同步中' : '系统正常'}
            </span>
            <LiveClock />
          </>
        }
      />

      {isReportOpen && (
        <React.Suspense fallback={null}>
          <AiReportModal
            isOpen={isReportOpen}
            onClose={() => setIsReportOpen(false)}
            market={market}
            ladder={ladder}
            stocks={stocks}
            promotionStats={promotionStats}
            friedStocks={friedStocks}
            newsFeed={newsFeed}
            dragonRows={dragonRows}
            cycleResult={cycleResult}
            reportDate={snapshotDate}
            requestedDate={requestedDate}
            marketDataAvailable={marketDataAvailable}
          />
        </React.Suspense>
      )}


      <MarketOverview indices={market.indices} />
      {loadError && !isMock && (
        <div className="px-4 py-2 border-b border-yellow-800/40 bg-yellow-900/20 text-[11px] text-yellow-300">
          {loadError}
        </div>
      )}
      {!loadError && !isMock && !loading && usingFallbackTradeDate && (
        <div className="px-4 py-2 border-b border-blue-800/40 bg-blue-900/20 text-[11px] text-blue-300">
          当前交易日（{requestedDate}）数据暂未更新，已展示最近有数据交易日 {snapshotDate}。
        </div>
      )}
      {!loadError && !isMock && !loading && missingTodaySections.length > 0 && (
        <div className="px-4 py-2 border-b border-yellow-800/40 bg-yellow-900/20 text-[11px] text-yellow-300">
          当日数据暂未更新：{missingTodaySections.join('、')}。
        </div>
      )}


      <div className="flex-1 p-3 grid grid-cols-12 gap-3 overflow-hidden min-h-0 relative z-0">

        <div className="col-span-3 flex flex-col gap-3 min-h-0 overflow-y-auto pr-1 custom-scrollbar">
          <DashboardCard
            title="市场情绪温度计"
            icon={Icons.ThermometerSun}
            className="h-72 shrink-0"
          >
            <React.Suspense fallback={<SectionLoading label="情绪图加载中..." />}>
              <SentimentGauge
                score={market.sentiment.score}
                friedRate={market.sentiment.friedRate}
                yesterdayPremium={market.sentiment.yesterdayPremium}
              />
            </React.Suspense>
          </DashboardCard>

          <DashboardCard
            title="情绪周期定位"
            icon={Icons.Activity}
            className="h-72 shrink-0"
          >
            <SentimentCycle cycleResult={cycleResult} />
          </DashboardCard>

          <DashboardCard
            title="涨跌分布"
            icon={Icons.BarChart3}
            className="h-52 shrink-0"
          >
            <div className="flex flex-col h-full justify-center gap-3">
              <div className="flex justify-between items-end text-xs mb-1">
                <span className="text-red-500 font-bold flex items-center gap-1">
                  <Icons.ArrowUpRight size={12} /> 涨 {market.distribution.up}
                </span>
                <span className="text-green-500 font-bold flex items-center gap-1">
                  <Icons.ArrowDownRight size={12} /> 跌 {market.distribution.down}
                </span>
              </div>
              <div className="w-full h-4 bg-[#eadfcb] rounded-full overflow-hidden flex">
                <div
                  className="h-full bg-red-600"
                  style={{
                    width: `${(market.distribution.up / (totalDistribution || 1)) * 100}%`,
                  }}
                />
                <div
                  className="h-full bg-gray-600"
                  style={{
                    width: `${(market.distribution.flat / (totalDistribution || 1)) * 100}%`,
                  }}
                />
                <div className="h-full bg-green-600 flex-1" />
              </div>
              <div className="grid grid-cols-2 gap-x-3 gap-y-1 text-[10px] text-gray-500 mt-0.5">
                <span>
                  赚钱效应：<span className="text-gray-300">{moneyEffect}</span>
                </span>
                <span>
                  总样本：<span className="font-mono text-gray-300">{totalDistribution}</span>
                </span>
                <span>
                  平盘：<span className="font-mono text-gray-300">{market.distribution.flat}</span>
                </span>
                <span>
                  涨跌比：<span className="font-mono text-yellow-500">{upDownRatioLabel}</span>
                </span>
                <span>
                  红盘率：<span className="font-mono text-red-500">{upRateLabel}</span>
                </span>
                <span>
                  绿/平率：<span className="font-mono text-green-500">{downRateLabel}</span>
                  <span className="text-gray-600"> / {flatRateLabel}</span>
                </span>
              </div>
            </div>
          </DashboardCard>

          <DashboardCard title="核心数据" icon={Icons.Zap} className="flex-1">
            <div className="space-y-3">
              {coreMetrics.map((item) => (
                <div
                  key={item.label}
                  className="flex justify-between items-center border-b border-[#eadfcb] pb-2 last:border-0"
                >
                  <span className="text-xs text-gray-500">{item.label}</span>
                  <div className="text-right">
                    <div className={`font-mono font-bold ${item.color}`}>
                      {item.value}
                    </div>
                    <div className="text-[10px] text-gray-500">{item.compare}</div>
                  </div>
                </div>
              ))}
            </div>
          </DashboardCard>


          <button
            onClick={() => navigate('/analysis')}
            className="w-full flex items-center justify-center gap-2 py-2 rounded border border-[#3b2e21] bg-[#f8f2e4] text-gray-400 hover:text-white hover:border-blue-500 transition-colors text-xs shrink-0"
          >
            <Icons.BarChart3 size={12} className="text-blue-400" />
            查看深度分析
            <Icons.ArrowUpRight size={10} />
          </button>
        </div>


        <div className="col-span-9 grid grid-cols-[2fr_1fr] grid-rows-[2fr_1fr] gap-3 min-h-0">

          <DashboardCard
            title="连板天梯 / 空间博弈"
            icon={Icons.Layers}
            className="bg-gradient-to-b from-[#f8f2e4] to-[#f6efdf]"
          >
            <div className="absolute top-2 right-2 flex gap-2">
              <span className="text-[10px] px-2 py-0.5 rounded bg-red-900/40 text-red-400 border border-red-900/50">
                高度：{ladder[0]?.board ? `${ladder[0].board}板` : '--'}
              </span>
            </div>
            {ladder.length === 0 ? (
              <div className="h-full flex items-center justify-center text-xs text-gray-500">
                {pendingEmptyMessage}
              </div>
            ) : (
              <HomeLadder ladder={ladder} />
            )}
          </DashboardCard>


          <DashboardCard
            title="财联社 7x24 快讯"
            icon={Icons.Wind}
            className="overflow-hidden"
          >
            <div className="h-full overflow-y-auto pr-1 space-y-4 pt-2 custom-scrollbar">
              {newsFeed.length === 0 && (
                <div className="h-full flex items-center justify-center text-xs text-gray-500">
                  {isCurrentTradeDayView ? '当日数据暂未更新' : '历史视图不展示当前实时快讯'}
                </div>
              )}
              {newsFeed.map((news, index) => (
                <div
                  key={`${news.time}-${index}`}
                  className="relative pl-4 border-l border-[#3b2e21] pb-1"
                >
                  <div
                    className={`absolute -left-[3px] top-1.5 w-1.5 h-1.5 rounded-full ${
                      news.type === 'red'
                        ? 'bg-red-500 shadow-[0_0_8px_red]'
                        : 'bg-gray-500'
                    }`}
                  />
                  <div className="text-[10px] text-gray-500 font-mono mb-0.5">
                    {news.time}
                  </div>
                  <div
                    className={`text-xs leading-relaxed hover:text-white cursor-pointer ${
                      news.type === 'red'
                        ? 'text-gray-200 font-medium'
                        : 'text-gray-400'
                    }`}
                  >
                    {news.title}
                  </div>
                </div>
              ))}
              <div className="pt-1">
                <button
                  onClick={() => navigate('/newsnow')}
                  className="w-full text-[10px] py-1.5 rounded border border-[#3b2e21] text-gray-500 hover:text-white hover:border-blue-500 transition-colors"
                >
                  查看更多实时来源
                </button>
              </div>
            </div>
          </DashboardCard>


          <DashboardCard
            title="主线题材共振"
            icon={Icons.TrendingUp}
            className="overflow-hidden"
          >
            <div className="h-full overflow-y-auto custom-scrollbar space-y-2">
              {sectorCards.length === 0 && (
                <div className="h-full flex items-center justify-center text-xs text-gray-500">
                  {pendingEmptyMessage}
                </div>
              )}
              {sectorCards.slice(0, 6).map((sector) => (
                <div
                  key={sector.name}
                  onClick={() => navigate('/review')}
                  className="bg-[#f6efdf] border border-[#eadfcb] rounded-lg p-2.5 hover:border-gray-500 cursor-pointer group transition-all"
                >
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-xs font-bold text-gray-200">
                      {sector.name}
                    </span>
                    <span
                      className={`text-xs font-mono font-bold ${
                        sector.leaderChange >= 0 ? 'text-red-500' : 'text-green-500'
                      }`}
                    >
                      {sector.leaderChange >= 0 ? '+' : ''}
                      {sector.leaderChange.toFixed(2)}%
                    </span>
                    <span className="text-[9px] px-1.5 py-0.5 rounded-full bg-red-900/40 text-red-400 font-bold border border-red-900/50">
                      {sector.limitUpCount}只涨停
                    </span>
                  </div>
                  <div className="flex items-center gap-3 text-[10px] text-gray-500 mb-1">
                    <span>
                      龙头 <span className="text-yellow-400 font-bold">{sector.leaderName}</span>
                      <span className="ml-0.5 text-gray-400">{sector.leaderBoard}板</span>
                    </span>
                    <span>
                      封板{' '}
                      <span className="text-red-400 font-mono">
                        {formatMoney(sector.totalSealMoney)}
                      </span>
                    </span>
                  </div>
                  {sector.reason && (
                    <div className="text-[9px] text-gray-500 truncate">
                      <span className="text-yellow-600 font-bold mr-1">[驱动]</span>
                      {sector.reason}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </DashboardCard>


          <DashboardCard title="龙虎榜·机构动向" icon={Icons.Droplets}>
            <div className="h-full flex flex-col">
              <div className="flex-1 overflow-x-auto custom-scrollbar">
                <table className="min-w-[560px] w-full text-left border-collapse">
                  <thead>
                    <tr className="text-[10px] text-gray-500 border-b border-[#eadfcb]">
                      <th className="py-1 font-normal">个股</th>
                      <th className="py-1 font-normal text-right">代码</th>
                      <th className="py-1 font-normal text-right">来源</th>
                    </tr>
                  </thead>
                  <tbody>
                    {dragonRows.length === 0 && (
                      <tr className="text-xs">
                        <td colSpan={3} className="py-3 text-center text-gray-500">
                          {isCurrentTradeDayView ? '当日数据暂未更新' : '暂无龙虎榜数据'}
                        </td>
                      </tr>
                    )}
                    {dragonRows.map((row) => (
                      <tr
                        key={row.code}
                        className="text-xs border-b border-[#eadfcb]/50 hover:bg-[#eadfcb]"
                      >
                        <td className="py-2 text-gray-300">{row.name}</td>
                        <td className="py-2 text-right font-mono text-gray-400">
                          {row.code}
                        </td>
                        <td className="py-2 text-right text-gray-500">实时数据</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="mt-2 text-right text-[10px] text-gray-500">
                可左右拖拽滚动条查看完整龙虎榜列表
              </div>
            </div>
          </DashboardCard>
        </div>
      </div>
    </div>
  );
};

export default HomePage;

