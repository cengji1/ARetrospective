/*
 * 文件说明：深度分析页面容器页面。
 * 作用：负责组装页面级组件、请求数据并承接导航进入后的主要业务视图。
 */

import React, { useState, useEffect } from 'react'; // 引入页面状态和副作用能力。
import NavBar from '../components/common/NavBar'; // 顶部主导航。
import SubNavBar from '../components/common/SubNavBar'; // 页面内二级标签导航。
import DashboardCard from '../components/common/DashboardCard'; // 统一卡片容器。
import { Icons } from '../components/common/Icons'; // 页面标题和标签用图标。
import SectionLoading from '../components/common/SectionLoading'; // 懒加载分析组件时的占位态。
import PromotionFunnel from '../components/home/PromotionFunnel'; // 连板晋级漏斗图。
import YesterdayStatsCard from '../components/home/YesterdayStatsCard'; // 昨日涨停表现摘要卡。
import GeneAnalysis from '../components/review/GeneAnalysis'; // 涨停基因分析组件。
import ReasonChart from '../components/analysis/ReasonChart'; // 涨停驱动力分布图。
import SentimentCycle from '../components/home/SentimentCycle'; // 市场情绪周期卡。
import { PROMOTION_STATS, YESTERDAY_STATS } from '../mocks/marketEcoData'; // mock 模式下的生态分析数据。
import { STOCK_DB } from '../mocks/stockData'; // mock 模式下的股票池数据。
import { fetchSnapshot } from '../services/homeService'; // 拉取首页快照接口，复用日度核心数据。
import { shouldUseMock } from '../services/apiClient'; // 判断当前是否走 mock 数据。
import { formatLocalDate } from '../utils/date'; // 生成本地 yyyy-mm-dd 日期字符串。
import { useTimeMachine } from '../context/TimeMachineContext'; // 读取全局选中的复盘日期。
import type { Stock, PromotionStat, YesterdayLimitUpStats } from '../types/stock'; // 页面用到的业务类型定义。

const TABS = [ // 深度分析页的三个一级视图入口。
  { key: 'ecosystem', label: '市场生态', icon: Icons.BarChart3 },
  { key: 'sector', label: '板块分析', icon: Icons.Layers },
  { key: 'sentiment', label: '情绪趋势', icon: Icons.TrendingUp },
];

const EMPTY_YESTERDAY_STATS: YesterdayLimitUpStats = { // 后端无数据时的昨日涨停表现兜底值。
  date: formatLocalDate(),
  totalCount: 0,
  avgPct: 0,
  successRate: 0,
  failRate: 0,
  greenRate: 0,
  profitEffect: 'Neutral',
};

const SectorAnalysis = React.lazy(() => import('../components/analysis/SectorAnalysis')); // 按需加载板块分析大组件。
const MarketTrendCharts = React.lazy(() => import('../components/analysis/MarketTrendCharts')); // 按需加载市场趋势图表。

const AnalysisPage: React.FC<{ onSearchClick?: () => void }> = ({
  onSearchClick,
}) => {
  const { selectedDate, todayStr } = useTimeMachine(); // 当前页面应展示的目标日期。
  const isMock = shouldUseMock(); // 标记是否直接使用本地假数据。
  const [activeTab, setActiveTab] = useState('ecosystem'); // 当前激活的分析视图标签。
  const [stocksData, setStocksData] = useState<Stock[]>(
    isMock ? (STOCK_DB as Stock[]) : [],
  ); // 当前日期对应的涨停股票池。
  const [promotionStats, setPromotionStats] = useState<PromotionStat[]>(
    isMock ? PROMOTION_STATS : [],
  ); // 连板晋级统计结果。
  const [yesterdayStats, setYesterdayStats] = useState<YesterdayLimitUpStats>(
    isMock ? YESTERDAY_STATS : EMPTY_YESTERDAY_STATS,
  ); // 昨日涨停表现摘要。

  useEffect(() => {
    const load = async () => { // 随时间机器日期切换重新拉取分析页基础数据。
      const targetDate =
        selectedDate === 'today' ? todayStr || formatLocalDate() : selectedDate;
      try {
        const snapshot = await fetchSnapshot(targetDate); // 用统一快照接口拿到分析页依赖的数据切片。
        setStocksData(snapshot.stocks); // 更新涨停股样本，用于基因分析和驱动力统计。
        setPromotionStats(snapshot.promotionStats); // 更新连板晋级漏斗数据。
        setYesterdayStats(snapshot.yesterdayStats); // 更新昨日涨停溢价与成功率数据。
      } catch (err) {
        console.error('分析页数据加载失败:', err);
        if (!isMock) {
          setStocksData([]); // 真接口失败时清空股票样本，避免继续展示旧数据。
          setPromotionStats([]); // 真接口失败时清空晋级统计。
          setYesterdayStats({
            ...EMPTY_YESTERDAY_STATS,
            date: targetDate,
          }); // 保留目标日期，其他字段退回默认值。
        }
      }
    };
    load();
  }, [isMock, selectedDate, todayStr]);

  return (
    <div className="h-full flex flex-col bg-[#efe3cf] text-[#1f1a15] overflow-hidden">
      <NavBar onSearchClick={onSearchClick} />
      <SubNavBar
        tabs={TABS}
        activeTab={activeTab}
        onTabChange={setActiveTab}
      />

      {activeTab === 'ecosystem' ? (
        <div className="flex-1 overflow-y-auto custom-scrollbar p-4">
          <div className="max-w-[1400px] mx-auto grid grid-cols-12 gap-4">
            <div className="col-span-7">
              <DashboardCard title="涨停基因分析" icon={Icons.Zap} className="h-[500px]">
                <GeneAnalysis stocks={stocksData} />
              </DashboardCard>
            </div>
            <div className="col-span-5 flex flex-col gap-4">
              <DashboardCard title="连板晋级漏斗" icon={Icons.TrendingUp} className="h-[200px]">
                <PromotionFunnel stats={promotionStats} />
              </DashboardCard>
              <DashboardCard title="昨日涨停表现" icon={Icons.History} className="h-[200px]">
                <YesterdayStatsCard stats={yesterdayStats} />
              </DashboardCard>
              <DashboardCard title="涨停驱动力分布" icon={Icons.Zap} className="h-[280px]">
                <ReasonChart stocks={stocksData} />
              </DashboardCard>
            </div>
          </div>
        </div>
      ) : activeTab === 'sector' ? (
        <React.Suspense fallback={<SectionLoading label="板块分析加载中..." className="min-h-[420px]" />}>
          <SectorAnalysis />
        </React.Suspense>
      ) : (
        <div className="flex-1 overflow-y-auto custom-scrollbar p-4">
          <div className="max-w-[1400px] mx-auto space-y-4">
            <DashboardCard title="情绪周期定位" icon={Icons.Activity} className="h-72">
              <SentimentCycle />
            </DashboardCard>
            <React.Suspense fallback={<SectionLoading label="走势图表加载中..." className="min-h-[420px]" />}>
              <MarketTrendCharts />
            </React.Suspense>
          </div>
        </div>
      )}
    </div>
  );
};

export default AnalysisPage;

