/*
 * 文件说明：涨停复盘页面容器页面。
 * 作用：负责组装页面级组件、请求数据并承接导航进入后的主要业务视图。
 */

import React, { useState, useMemo, useEffect } from 'react'; // 引入页面状态、派生计算和副作用能力。
import { useSearchParams } from 'react-router-dom'; // 读取 URL 中的个股定位参数。
import type { Stock, FilterState, SortConfig } from '../types/stock'; // 复盘页使用的股票、筛选和排序类型。
import { Icons } from '../components/common/Icons'; // 页面标签和按钮图标。
import NavBar from '../components/common/NavBar'; // 顶部导航。
import SubNavBar from '../components/common/SubNavBar'; // 复盘视图切换栏。
import SectionLoading from '../components/common/SectionLoading'; // 懒加载图表的加载态。
import FilterBar from '../components/review/FilterBar'; // 列表筛选栏。
import StockTable from '../components/review/StockTable'; // 涨停股主表格。
import { exportToCsv } from '../utils/exportCsv'; // 导出筛选结果为 CSV。
import { formatMoney } from '../utils/format'; // 金额字段格式化。
import { formatLocalDate } from '../utils/date'; // 本地日期工具。
import LadderSidebar from '../components/review/LadderSidebar'; // 连板分布侧边栏。
import { fetchSnapshot } from '../services/homeService'; // 统一获取复盘页所需快照。
import { useWatchlist } from '../hooks/useWatchlist'; // 管理用户自选股状态。
import { useTimeMachine } from '../context/TimeMachineContext'; // 获取当前查看日期。

const DEFAULT_FILTER: FilterState = { // 复盘页的默认筛选范围。
  boardMin: 0,
  boardMax: 99,
  marketCapMin: 0,
  marketCapMax: 99999,
  turnoverMin: 0,
  turnoverMax: 100,
  sealMoneyMin: 0,
  sealMoneyMax: 999999,
  searchQuery: '',
};

const DistributionChart = React.lazy(() => import('../components/review/DistributionChart'));
const SealTimeChart = React.lazy(() => import('../components/review/SealTimeChart'));
const ConceptPieChart = React.lazy(() => import('../components/review/ConceptPieChart'));
const ConceptGraph = React.lazy(() => import('../components/review/ConceptGraph'));
const SectorOverview = React.lazy(() => import('../components/review/SectorOverview'));
const FriedTable = React.lazy(() => import('../components/review/FriedTable'));
const StockThemeBoardView = React.lazy(() => import('../components/review/StockThemeBoardView'));
const StockThemeMiniMapView = React.lazy(
  () => import('../components/review/StockThemeMiniMapView'),
);
const StockDetailModal = React.lazy(() => import('../components/review/StockDetailModal'));

const ReviewPage: React.FC<{ onSearchClick?: () => void }> = ({ onSearchClick }) => {
  const [searchParams, setSearchParams] = useSearchParams(); // 处理外部带 code 参数直达个股详情的场景。
  const { selectedDate, todayStr } = useTimeMachine(); // 当前选中的复盘日期。

  const [allStocks, setAllStocks] = useState<Stock[]>([]); // 当前日期的全量涨停股样本。
  const [resolvedDate, setResolvedDate] = useState(formatLocalDate()); // 后端实际返回的有效交易日。
  const [filters, setFilters] = useState<FilterState>({ ...DEFAULT_FILTER }); // 当前生效的筛选条件。
  const [sortConfig, setSortConfig] = useState<SortConfig>({
    field: 'board',
    order: 'desc',
  }); // 当前表格排序方式。
  const [selectedStock, setSelectedStock] = useState<Stock | null>(null); // 当前打开详情的股票。
  const [viewMode, setViewMode] = useState<'list' | 'graph' | 'sector' | 'fried' | 'ai-theme' | 'ai-minimap'>('list'); // 复盘页当前展示模式。
  const [watchlistMode, setWatchlistMode] = useState(false); // 是否只看自选股。
  const { watchlist, toggleWatch, error: watchlistError } = useWatchlist(); // 自选股集合及切换方法。


  useEffect(() => {
    let cancelled = false;
    const targetDate =
      selectedDate === 'today' ? todayStr || formatLocalDate() : selectedDate; // 把时间机器里的 today 解析成真实日期。
    void fetchSnapshot(targetDate) // 根据时间机器日期加载复盘主数据。
      .then((snapshot) => {
        if (cancelled) {
          return; // 组件已卸载时丢弃异步结果。
        }
        setAllStocks(snapshot.stocks); // 更新当前日期的涨停股样本。
        setResolvedDate(snapshot.actualDate || targetDate); // 记录后端实际对齐后的交易日。
      })
      .catch(() => {
        if (cancelled) {
          return; // 组件卸载后不再处理失败回退。
        }
        setAllStocks([]); // 请求失败时清空股票列表，避免继续展示旧数据。
        setResolvedDate(targetDate); // 保留请求日期，便于页面仍知道当前查看哪一天。
      });
    return () => {
      cancelled = true; // 标记当前异步结果失效。
    };
  }, [selectedDate, todayStr]);


  useEffect(() => {
    const code = searchParams.get('code');
    if (code && allStocks.length > 0) {
      const found = allStocks.find((s) => s.code === code); // 用 URL 里的 code 参数在样本池中定位目标股票。
      if (found) {
        setSelectedStock(found); // 命中后直接弹出个股详情。

        setSearchParams({}, { replace: true }); // 处理完成后清掉 URL 参数，避免重复触发。
      }
    }
  }, [allStocks, searchParams, setSearchParams]);


  const handleConceptClick = (concept: string) => { // 点击题材后切回列表并带入搜索词。
    const newFilters = { ...DEFAULT_FILTER, searchQuery: concept }; // 重置其他筛选条件，只保留当前题材搜索。
    setFilters(newFilters); // 用题材关键词刷新筛选条件。
  };


  const handleGraphNodeClick = (name: string, type: 'concept' | 'stock') => { // 图谱节点点击后定位到股票或概念筛选。
    if (type === 'stock') {
      const found = allStocks.find((s) => s.name === name); // 图谱点击股票节点时，按名称回查完整股票对象。
      if (found) setSelectedStock(found); // 找到后直接打开个股详情弹窗。
    } else {

      handleConceptClick(name); // 点击概念节点时，把概念写入搜索条件。
      setViewMode('list'); // 自动切回列表视图展示该概念下的股票。
    }
  };


  const baseFilteredStocks = useMemo(() => { // 先应用数值范围和自选模式筛选，形成基础样本池。
    let result = allStocks; // 从当前日期的全量涨停股开始逐步筛选。


    if (watchlistMode) {
      result = result.filter((s) => watchlist.includes(s.code)); // 开启自选模式时，只保留自选股中的股票。
    }


    result = result.filter( // 按连板高度范围筛掉不符合条件的股票。
      (s) => s.board >= filters.boardMin && s.board <= filters.boardMax,
    );


    const mcMin = filters.marketCapMin * 100000000; // 把以“亿”为单位的输入换算成实际市值数值。
    const mcMax = filters.marketCapMax * 100000000; // 同样换算市值上限。
    result = result.filter( // 按流通市值范围过滤。
      (s) => s.floatVal >= mcMin && s.floatVal <= mcMax,
    );


    result = result.filter( // 按换手率范围过滤。
      (s) =>
        s.turnover >= filters.turnoverMin && s.turnover <= filters.turnoverMax,
    );


    const smMin = filters.sealMoneyMin * 10000; // 把“万”为单位的封单金额下限换算成真实数值。
    const smMax = filters.sealMoneyMax * 10000; // 把封单金额上限换算成真实数值。
    result = result.filter( // 按封单金额范围过滤。
      (s) => s.sealMoney >= smMin && s.sealMoney <= smMax,
    );

    return result;
  }, [allStocks, filters.boardMax, filters.boardMin, filters.marketCapMax, filters.marketCapMin, filters.sealMoneyMax, filters.sealMoneyMin, filters.turnoverMax, filters.turnoverMin, watchlist, watchlistMode]);


  const filteredStocks = useMemo(() => { // 再叠加搜索和排序，形成最终展示列表。
    let result = baseFilteredStocks; // 从基础样本池继续叠加搜索和排序。


    if (filters.searchQuery) {
      const q = filters.searchQuery.toLowerCase(); // 搜索词统一转成小写，便于模糊匹配。
      result = result.filter(
        (s) =>
          s.code.includes(q) || // 支持按代码匹配。
          s.name.includes(q) || // 支持按股票名称匹配。
          s.concepts.some((c) => c.includes(q)), // 支持按概念题材匹配。
      );
    }


    if (sortConfig.field) {
      result = [...result].sort((a, b) => { // 复制数组后排序，避免直接改写原始筛选结果。
        const aVal = a[sortConfig.field as keyof Stock]; // 读取当前排序字段在 a 股票上的值。
        const bVal = b[sortConfig.field as keyof Stock]; // 读取当前排序字段在 b 股票上的值。

        let cmp = 0;
        if (typeof aVal === 'number' && typeof bVal === 'number') {
          cmp = aVal - bVal; // 数值字段按大小比较。
        } else {
          cmp = String(aVal).localeCompare(String(bVal)); // 非数值字段按文本字典序比较。
        }

        return sortConfig.order === 'desc' ? -cmp : cmp; // 根据当前方向决定是否反转比较结果。
      });
    }

    return result;
  }, [baseFilteredStocks, filters.searchQuery, sortConfig]);

  const handleSort = (field: keyof Stock) => { // 切换表头排序字段及升降序。
    setSortConfig((prev) => ({
      field, // 把当前点击的列设为新的排序字段。
      order: prev.field === field && prev.order === 'desc' ? 'asc' : 'desc', // 连续点击同一列时在升序和降序之间切换。
    }));
  };

  const handleApplyFilter = (f: FilterState) => setFilters(f); // 应用筛选面板提交的整组条件。

  const handleResetFilter = () => setFilters({ ...DEFAULT_FILTER }); // 把筛选条件恢复为默认值。

  return (
    <div className="h-full flex flex-col bg-[#efe3cf] text-[#1f1a15] font-sans overflow-hidden">
      <NavBar onSearchClick={onSearchClick} />
      <SubNavBar
        tabs={[
          { key: 'list', label: '涨停列表', icon: Icons.BarChart3 },
          { key: 'ai-theme', label: 'AI板块分析', icon: Icons.Bot },
          { key: 'ai-minimap', label: 'AI复盘简图', icon: Icons.FileText },
          { key: 'graph', label: '知识图谱', icon: Icons.Layers },
          { key: 'sector', label: '板块总览', icon: Icons.Zap },
          { key: 'fried', label: '炸板列表', icon: Icons.Activity },
        ]}
        activeTab={viewMode}
        onTabChange={(k) => setViewMode(k as typeof viewMode)}
        rightActions={
          <>
            <button
              onClick={() => setWatchlistMode(!watchlistMode)}
              className={`flex items-center gap-1.5 px-3 py-1 text-xs rounded border transition-all ${watchlistMode ? 'bg-yellow-900/30 border-yellow-700 text-yellow-400' : 'border-[#3b2e21] text-gray-500 hover:text-gray-300 hover:border-gray-500'}`}
            >
              <Icons.Sparkles size={11} />
              只看自选
            </button>
            {(viewMode === 'list' || viewMode === 'fried') && (
              <button
                onClick={() => {
                  const headers = ['代码', '名称', '连板', '涨幅', '现价', '成交额', '流通市值', '换手率', '封板额', '首封', '封板', '炸板次数', '概念', '涨停原因'];
                  const rows = filteredStocks.map((s) => [
                    s.code, s.name, String(s.board), `${s.limitPct.toFixed(2)}%`, s.price,
                    formatMoney(s.amount), formatMoney(s.floatVal), `${s.turnover}%`,
                    formatMoney(s.sealMoney), s.firstTime, s.sealTime, String(s.openCount),
                    s.concepts.join('/'), s.reason,
                  ]);
                  exportToCsv(`涨停复盘_${resolvedDate || formatLocalDate()}.csv`, headers, rows);
                }}
                className="flex items-center gap-1 px-2.5 py-1 text-[10px] rounded border border-[#3b2e21] text-gray-500 hover:text-white hover:border-gray-500 transition-colors"
              >
                <Icons.FileText size={10} />
                导出CSV
              </button>
            )}
          </>
        }
      />


      <FilterBar
        onApply={handleApplyFilter}
        onReset={handleResetFilter}
        watchlistMode={watchlistMode}
        onToggleWatchlistMode={() => setWatchlistMode(!watchlistMode)}
      />

      {watchlistError && (
        <div className="px-4 py-2 border-b border-yellow-800/30 bg-yellow-900/20 text-[11px] text-yellow-300">
          {watchlistError}
        </div>
      )}


      {viewMode === 'list' ? (
        <div className="flex flex-1 min-h-0">

          <LadderSidebar
            stocks={allStocks}
            selectedCode={selectedStock?.code ?? null}
            onSelect={setSelectedStock}
          />


          <div className="flex-1 bg-[#f6efdf] flex flex-col min-w-0">
            <StockTable
              stocks={filteredStocks}
              selectedCode={selectedStock?.code ?? null}
              sortConfig={sortConfig}
              onSelect={setSelectedStock}
              onSort={handleSort}
              watchlist={watchlist}
              onToggleWatch={toggleWatch}
            />
          </div>


          <div className="w-80 shrink-0 border-l border-[#3b2e21] p-2 flex flex-col gap-2">
            <div className="h-1/3">
              <React.Suspense fallback={<SectionLoading label="分布图加载中..." />}>
                <DistributionChart stocks={filteredStocks} />
              </React.Suspense>
            </div>
            <div className="h-1/3">
              <React.Suspense fallback={<SectionLoading label="封板图加载中..." />}>
                <SealTimeChart stocks={filteredStocks} />
              </React.Suspense>
            </div>
            <div className="h-1/3">
              <React.Suspense fallback={<SectionLoading label="概念图加载中..." />}>
                <ConceptPieChart
                  stocks={baseFilteredStocks}
                  onConceptClick={handleConceptClick}
                  activeFilter={filters.searchQuery || undefined}
                  onResetFilter={handleResetFilter}
                />
              </React.Suspense>
            </div>
          </div>
        </div>
      ) : viewMode === 'graph' ? (
        <div className="flex-1 min-h-0 p-3 bg-[#f6efdf]">
          <React.Suspense fallback={<SectionLoading label="知识图谱加载中..." className="min-h-[420px]" />}>
            <ConceptGraph stocks={filteredStocks} onNodeClick={handleGraphNodeClick} />
          </React.Suspense>
        </div>
      ) : viewMode === 'ai-theme' ? (
        <React.Suspense fallback={<SectionLoading label="AI板块分析加载中..." className="min-h-[420px]" />}>
          <StockThemeBoardView
            date={resolvedDate}
            stocks={allStocks}
            onStockClick={setSelectedStock}
          />
        </React.Suspense>
      ) : viewMode === 'ai-minimap' ? (
        <React.Suspense fallback={<SectionLoading label="AI复盘简图加载中..." className="min-h-[420px]" />}>
          <StockThemeMiniMapView
            date={resolvedDate}
            stocks={allStocks}
            onStockClick={setSelectedStock}
          />
        </React.Suspense>
      ) : viewMode === 'fried' ? (
        <div className="flex-1 min-h-0 bg-[#f6efdf]">
          <React.Suspense fallback={<SectionLoading label="炸板列表加载中..." className="min-h-[420px]" />}>
            <FriedTable />
          </React.Suspense>
        </div>
      ) : (
        <div className="flex-1 min-h-0 bg-[#f6efdf]">
          <React.Suspense fallback={<SectionLoading label="板块总览加载中..." className="min-h-[420px]" />}>
            <SectorOverview
              date={resolvedDate}
              stocks={allStocks}
              onStockClick={setSelectedStock}
            />
          </React.Suspense>
        </div>
      )}


      {selectedStock && (
        <React.Suspense fallback={null}>
          <StockDetailModal
            stock={selectedStock}
            onClose={() => setSelectedStock(null)}
            resolvedDate={resolvedDate}
          />
        </React.Suspense>
      )}
    </div>
  );
};

export default ReviewPage;

