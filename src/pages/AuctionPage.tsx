/*
 * 文件说明：集合竞价页面容器页面。
 * 作用：负责组装页面级组件、请求数据并承接导航进入后的主要业务视图。
 */

import React, { useEffect, useMemo, useState } from 'react'; // 引入页面状态、缓存计算和副作用能力。
import NavBar from '../components/common/NavBar'; // 顶部主导航。
import { useRef } from 'react'; // 记录上一次 today 日期，控制视图模式切换。
import SubNavBar from '../components/common/SubNavBar'; // 页面内模式切换标签。
import DashboardCard from '../components/common/DashboardCard'; // 统一卡片容器。
import { Icons } from '../components/common/Icons'; // 页面图标集合。
import { useTimeMachine } from '../context/TimeMachineContext'; // 获取当前查看的交易日期。
import { fetchAuctionSnapshot } from '../services/auctionService'; // 拉取集合竞价快照数据。
import type { AuctionSectorRow, AuctionSnapshotData, AuctionStockRow } from '../types/stock'; // 页面使用的竞价业务类型。
import { formatLocalDate } from '../utils/date'; // 生成本地日期字符串。
import { formatMoney } from '../utils/format'; // 格式化金额展示。
import { shouldUseMock } from '../services/apiClient'; // 判断是否处于 mock 模式。
import AuctionStockDetailModal from '../components/auction/AuctionStockDetailModal'; // 个股详情弹窗。

const EMPTY_SNAPSHOT: AuctionSnapshotData = { // 接口失败或未返回前的空竞价快照。
  requestedDate: '',
  actualDate: '',
  previousTradeDate: '',
  previousPreviousTradeDate: '',
  snapshotTime: '',
  marketOpen: false,
  stale: true,
  poolSummaries: [
    { tag: 'yesterday_limitup', label: '昨日涨停', count: 0 },
    { tag: 'yesterday_fried', label: '昨日涨停炸板', count: 0 },
    { tag: 'yesterday_broken', label: '昨日断板', count: 0 },
  ],
  overview: {
    totalStocks: 0,
    availableQuoteCount: 0,
    auctionMetricCount: 0,
    auctionMetricsAvailable: false,
    auctionMetricsStatus: 'disabled',
    auctionMetricsMessage: '',
    limitOpenCount: 0,
    hitLimitCount: 0,
    strongOpenCount: 0,
    upOpenCount: 0,
    flatOpenCount: 0,
    downOpenCount: 0,
    avgOpenPct: 0,
    avgLatestPct: 0,
    maxAuctionAmount: 0,
    maxAuctionCode: '',
    maxAuctionName: '',
  },
  stocks: [],
  sectors: [],
};

const TAG_LABEL_MAP: Record<string, string> = { // 竞价股票池标签到中文短名的映射。
  yesterday_limitup: '昨涨停',
  yesterday_fried: '昨炸板',
  yesterday_broken: '昨断板',
};

interface PresetFilterButton {
  key: string;
  label: string;
  count: number;
}

type AuctionViewMode = 'today' | 'tomorrow_prep';
type SortDirection = 'asc' | 'desc';
type SortField =
  | 'name'
  | 'source'
  | 'sector'
  | 'sectorAuctionPct'
  | 'yesterdayBoard'
  | 'auctionPrice'
  | 'openPct'
  | 'latestPct'
  | 'pct0915'
  | 'pct0920'
  | 'pct0925'
  | 'auctionAmount'
  | 'floatVal'
  | 'signal';

const TAG_LIMITUP = 'yesterday_limitup'; // 昨日涨停股票池标签。
const TAG_FRIED = 'yesterday_fried'; // 昨日炸板股票池标签。

const hasTag = (item: AuctionStockRow, tag: string): boolean => item.poolTags.includes(tag); // 判断某只股票是否属于指定竞价池。
const TEXT_SORT_FIELDS = new Set<SortField>(['name', 'source', 'sector', 'signal']); // 这些字段排序时按文本升序处理。

const defaultSortDirection = (field: SortField): SortDirection => (TEXT_SORT_FIELDS.has(field) ? 'asc' : 'desc'); // 根据字段类型给出默认排序方向。

const AuctionPage: React.FC<{ onSearchClick?: () => void }> = ({ onSearchClick }) => {
  const { selectedDate, todayStr } = useTimeMachine(); // 当前页面要展示的日期。
  const isMock = shouldUseMock(); // 标记是否处于 mock 模式。

  const [snapshot, setSnapshot] = useState<AuctionSnapshotData>(EMPTY_SNAPSHOT); // 当前日期的竞价全量快照。
  const [loading, setLoading] = useState(false); // 首屏加载状态。
  const [refreshing, setRefreshing] = useState(false); // 手动刷新状态。
  const [loadError, setLoadError] = useState(''); // 接口失败提示文案。
  const [searchText, setSearchText] = useState(''); // 名称、代码、题材搜索词。
  const [activeTag, setActiveTag] = useState<string>('all'); // 当前选中的股票池标签。
  const [activePreset, setActivePreset] = useState<string>('preset_all'); // 当前选中的预设筛选器。
  const [activeSector, setActiveSector] = useState<string>('all'); // 当前选中的板块筛选。
  const [sortField, setSortField] = useState<SortField>('yesterdayBoard'); // 当前排序字段。
  const [sortDirection, setSortDirection] = useState<SortDirection>('desc'); // 当前排序方向。
  const [viewMode, setViewMode] = useState<AuctionViewMode>('today'); // 今日竞价或次日预案模式。
  const [selectedStock, setSelectedStock] = useState<AuctionStockRow | null>(null); // 当前打开详情的个股。

  const targetDate = selectedDate === 'today' ? todayStr || formatLocalDate() : selectedDate; // 统一解析时间机器后的目标日期。
  const lastTodayRef = useRef(targetDate); // 记住上一次 today 对应日期，避免跨日后仍停留在预案模式。

  useEffect(() => {
    if (selectedDate !== 'today') {
      setViewMode('today'); // 历史日期只允许看当日竞价，不保留次日预案模式。
      lastTodayRef.current = targetDate; // 同步记录最近一次历史日期。
      return; // 历史日场景处理完毕后直接退出。
    }
    if (lastTodayRef.current !== targetDate && viewMode === 'tomorrow_prep') {
      setViewMode('today'); // 当 today 跨到新的一天时，自动退出旧的次日预案视图。
    }
    lastTodayRef.current = targetDate; // 记住最新的 today 对应真实日期。
  }, [selectedDate, targetDate, viewMode]);

  useEffect(() => {
    let cancelled = false;
    setSelectedStock(null); // 切换日期或模式时关闭已打开的个股详情弹窗。

    const load = async () => { // 日期或视图模式变化后重拉竞价快照。
      setLoading(true); // 打开竞价页主加载状态。
      setLoadError(''); // 先清空上一次失败提示。
      try {
        const data = await fetchAuctionSnapshot(targetDate, { // 根据当前模式决定是否请求次日预案数据。
          auctionMetricLimit: 200,
          prepMode: viewMode === 'tomorrow_prep',
        });
        if (!cancelled) {
          setSnapshot(data); // 用最新快照替换整页竞价数据。
        }
      } catch (error) {
        console.error('集合竞价快照加载失败:', error);
        if (!cancelled) {
          setLoadError('集合竞价数据加载失败，请检查后端服务状态。'); // 向页面暴露可读错误信息。
          setSnapshot({
            ...EMPTY_SNAPSHOT,
            requestedDate: targetDate, // 保留前端原始请求日期。
            actualDate: targetDate, // 后端失败时用请求日期充当显示日期。
          }); // 退回空快照结构，避免表格残留旧数据。
        }
      } finally {
        if (!cancelled) {
          setLoading(false); // 请求结束后关闭加载状态。
        }
      }
    };

    void load(); // 立即执行竞价快照加载。
    return () => {
      cancelled = true; // 卸载时让本次异步结果失效。
    };
  }, [targetDate, viewMode]);

  useEffect(() => {
    if (activeSector === 'all') {
      return; // 未选择具体板块时不需要校验筛选值。
    }
    if (!snapshot.sectors.some((item) => item.sector === activeSector)) {
      setActiveSector('all'); // 当前板块在新快照中已不存在时，自动回退到全部板块。
    }
  }, [activeSector, snapshot.sectors]);

  const handleRefresh = async () => { // 强制跳过缓存重新抓取当前竞价快照。
    setRefreshing(true); // 锁定刷新按钮并显示刷新中状态。
    setLoadError(''); // 清空旧错误提示。
    try {
      const data = await fetchAuctionSnapshot(targetDate, {
        force: true,
        auctionMetricLimit: 200,
        prepMode: viewMode === 'tomorrow_prep',
      });
      setSnapshot(data); // 刷新成功后用新快照覆盖旧数据。
    } catch (error) {
      console.error('集合竞价刷新失败:', error);
      setLoadError('集合竞价刷新失败，请稍后重试。'); // 提示用户稍后手动重试。
    } finally {
      setRefreshing(false); // 恢复刷新按钮可用状态。
    }
  };

  const matchesPreset = (item: AuctionStockRow): boolean => { // 根据预设方案筛出目标连板池。
    if (activePreset === 'preset_all') {
      return true; // “全部”预设不过滤任何股票。
    }
    if (activePreset.startsWith('plan_up_')) {
      const board = Number(activePreset.replace('plan_up_', '')); // 从预设 key 中解析目标连板高度。
      if (!Number.isFinite(board)) {
        return true; // 解析失败时退回不过滤，避免误杀数据。
      }
      return item.yesterdayBoard === board && hasTag(item, TAG_LIMITUP); // 只保留指定板数且昨日涨停的股票。
    }
    if (activePreset.startsWith('plan_fail_')) {
      const board = Number(activePreset.replace('plan_fail_', '')); // 从预设 key 中解析目标断板高度。
      if (!Number.isFinite(board)) {
        return true; // 解析失败时退回不过滤。
      }
      return item.yesterdayBoard === board && hasTag(item, TAG_FRIED); // 只保留指定板数且昨日炸板的股票。
    }
    return true; // 未识别的预设值默认不额外过滤。
  };

  const filteredStocks = useMemo(() => { // 组合标签、板块、搜索词后得到最终股票列表。
    const query = searchText.trim().toLowerCase(); // 统一把搜索词规整成小写文本。
    return snapshot.stocks.filter((item) => {
      if (activeTag !== 'all' && !item.poolTags.includes(activeTag)) {
        return false; // 不在当前股票池标签内的记录直接排除。
      }
      if (activeSector !== 'all' && item.sector !== activeSector) {
        return false; // 不属于当前板块筛选的记录直接排除。
      }
      if (!matchesPreset(item)) {
        return false; // 不符合预设观察方案的记录直接排除。
      }
      if (!query) {
        return true; // 没有搜索词时，到这里就视为命中。
      }
      return (
        item.code.includes(query) || // 支持按股票代码搜索。
        item.name.toLowerCase().includes(query) || // 支持按股票简称搜索。
        item.sector.toLowerCase().includes(query) // 支持按板块名称搜索。
      );
    });
  }, [activeTag, activePreset, activeSector, searchText, snapshot.stocks]);

  const getSourceText = (item: AuctionStockRow): string => {
    const primary = item.primaryPoolTag || item.poolTags[0] || '';
    return TAG_LABEL_MAP[primary] || primary;
  };

  const getSortValue = (item: AuctionStockRow, field: SortField): number | string => {
    switch (field) {
      case 'name':
        return item.name || '';
      case 'source':
        return getSourceText(item);
      case 'sector':
        return item.sector || '';
      case 'sectorAuctionPct':
        return item.sectorAuctionPct || 0;
      case 'yesterdayBoard':
        return item.yesterdayBoard || 0;
      case 'auctionPrice':
        return item.auctionPrice || item.openPrice || 0;
      case 'openPct':
        return item.openPct || 0;
      case 'latestPct':
        return item.latestPct || 0;
      case 'pct0915':
        return item.pct0915 || 0;
      case 'pct0920':
        return item.pct0920 || 0;
      case 'pct0925':
        return item.pct0925 || 0;
      case 'auctionAmount':
        return item.auctionAmount || 0;
      case 'floatVal':
        return item.floatVal || 0;
      case 'signal':
        return item.signal || '';
      default:
        return 0;
    }
  };

  const sortedStocks = useMemo(() => {
    const rows = [...filteredStocks];
    const direction = sortDirection === 'asc' ? 1 : -1;

    rows.sort((a, b) => {
      const left = getSortValue(a, sortField);
      const right = getSortValue(b, sortField);

      if (typeof left === 'string' || typeof right === 'string') {
        const lv = String(left ?? '');
        const rv = String(right ?? '');
        const cmp = lv.localeCompare(rv, 'zh-CN');
        if (cmp !== 0) {
          return cmp * direction;
        }
      } else {
        const lv = Number(left || 0);
        const rv = Number(right || 0);
        if (lv !== rv) {
          return (lv - rv) * direction;
        }
      }
      return a.code.localeCompare(b.code);
    });
    return rows;
  }, [filteredStocks, sortDirection, sortField]);

  const handleSort = (field: SortField) => {
    if (sortField === field) {
      setSortDirection((prev) => (prev === 'asc' ? 'desc' : 'asc'));
      return;
    }
    setSortField(field);
    setSortDirection(defaultSortDirection(field));
  };

  const resetSort = () => {
    setSortField('yesterdayBoard');
    setSortDirection('desc');
  };

  const sectorMap = useMemo(() => {
    const map = new Map<string, AuctionSectorRow>();
    snapshot.sectors.forEach((item) => map.set(item.sector, item));
    return map;
  }, [snapshot.sectors]);

  const sectorHasQuoteMap = useMemo(() => {
    const map = new Map<string, boolean>();
    snapshot.stocks.forEach((item) => {
      if (!map.has(item.sector)) {
        map.set(item.sector, false);
      }
      if (item.previousClose > 0) {
        map.set(item.sector, true);
      }
    });
    return map;
  }, [snapshot.stocks]);

  const tagButtons = useMemo(() => {
    const base = [{ tag: 'all', label: '全部', count: snapshot.overview.totalStocks }];
    const extras = snapshot.poolSummaries.map((item) => ({
      tag: item.tag,
      label: item.label,
      count: item.count,
    }));
    return [...base, ...extras];
  }, [snapshot.overview.totalStocks, snapshot.poolSummaries]);

  const presetButtons = useMemo(() => {
    const modePrefix = viewMode === 'tomorrow_prep' ? '明日' : '今日';
    const upBoards = Array.from(
      new Set(
        snapshot.stocks
          .filter((item) => hasTag(item, TAG_LIMITUP))
          .map((item) => Math.trunc(item.yesterdayBoard || 0))
          .filter((value) => value >= 1)
      )
    ).sort((a, b) => a - b);

    const failBoards = Array.from(
      new Set(
        snapshot.stocks
          .filter((item) => hasTag(item, TAG_FRIED))
          .map((item) => Math.trunc(item.yesterdayBoard || 0))
          .filter((value) => value >= 1)
      )
    ).sort((a, b) => a - b);

    const buttons: PresetFilterButton[] = [
      { key: 'preset_all', label: '全部形态', count: snapshot.stocks.length },
    ];

    upBoards.forEach((board) => {
      buttons.push({
        key: `plan_up_${board}`,
        label: `${modePrefix}${board}进${board + 1}`,
        count: snapshot.stocks.filter((item) => item.yesterdayBoard === board && hasTag(item, TAG_LIMITUP)).length,
      });
    });

    failBoards.forEach((board) => {
      const label = board <= 1 ? '首板炸板' : `${board - 1}进${board}失败`;
      buttons.push({
        key: `plan_fail_${board}`,
        label,
        count: snapshot.stocks.filter((item) => item.yesterdayBoard === board && hasTag(item, TAG_FRIED)).length,
      });
    });

    return buttons;
  }, [snapshot.stocks, viewMode]);

  const formatPct = (value: number) => `${value >= 0 ? '+' : ''}${value.toFixed(2)}%`;
  const formatOptionalPct = (value: number, hasData: boolean) => (hasData ? formatPct(value) : '-');
  const formatPrice = (value: number) => (value > 0 ? value.toFixed(2) : '--');
  const formatOptionalMoney = (value: number, hasData: boolean) =>
    hasData && value > 0 ? formatMoney(value) : '--';
  const formatFloatVal = (value: number) => {
    if (value <= 0) {
      return '--';
    }
    if (value >= 100000000) {
      return `${(value / 100000000).toFixed(1)}亿`;
    }
    if (value >= 10000) {
      return `${(value / 10000).toFixed(0)}万`;
    }
    return value.toFixed(0);
  };
  const snapshotClock = snapshot.snapshotTime ? snapshot.snapshotTime.slice(11, 19) : '--:--:--';
  const staleLabel = snapshot.stale ? '非实时快照' : '实时快照';
  const auctionMetricsAvailable = snapshot.overview.auctionMetricsAvailable;
  const auctionMetricsMessage = snapshot.overview.auctionMetricsMessage;

  const renderTimeCell = (pct: number) =>
    auctionMetricsAvailable ? (
      <td className={`py-1 text-right font-mono whitespace-nowrap ${pct >= 0 ? 'text-red-500' : 'text-green-500'}`}>
        {formatPct(pct)}
      </td>
    ) : (
      <td className="py-1 text-right font-mono whitespace-nowrap text-gray-400">--</td>
    );

  const renderSortableHeader = (
    label: string,
    field: SortField,
    align: 'left' | 'right' = 'right',
  ) => {
    const active = sortField === field;
    const indicator = active ? (sortDirection === 'asc' ? '↑' : '↓') : '↕';
    return (
      <th
        className={`sticky top-0 z-20 bg-[#f6efdf] py-0.5 font-normal ${align === 'left' ? 'text-left' : 'text-right'}`}
      >
        <button
          type="button"
          onClick={() => handleSort(field)}
          className={`w-full inline-flex items-center gap-1 transition-colors ${
            align === 'left' ? 'justify-start' : 'justify-end'
          } ${active ? 'text-[#8e2a1b]' : 'text-gray-500 hover:text-[#8e2a1b]'}`}
          title={`按${label}排序`}
        >
          <span>{label}</span>
          <span className="text-[10px]">{indicator}</span>
        </button>
      </th>
    );
  };

  return (
    <div className="h-full flex flex-col bg-[#efe3cf] text-[#1f1a15] overflow-hidden">
      <NavBar onSearchClick={onSearchClick} />
      <SubNavBar
        leftActions={
          <div className="flex items-center gap-2 max-w-[72vw] overflow-x-auto custom-scrollbar pr-1">
            <div className="flex items-center gap-1 shrink-0">
              <button
                onClick={() => setViewMode('today')}
                className={`px-2.5 py-1 rounded text-[11px] border transition-colors ${
                  viewMode === 'today'
                    ? 'bg-[#1f4f9b] text-[#eef5ff] border-[#173a71]'
                    : 'border-[#3b2e21] text-gray-500 hover:text-[#1f4f9b] hover:border-[#1f4f9b]/50'
                }`}
              >
                今日集合竞价
              </button>
              <button
                onClick={() => setViewMode('tomorrow_prep')}
                className={`px-2.5 py-1 rounded text-[11px] border transition-colors ${
                  viewMode === 'tomorrow_prep'
                    ? 'bg-[#8b3118] text-[#fff4e8] border-[#6d2613]'
                    : 'border-[#3b2e21] text-gray-500 hover:text-[#8b3118] hover:border-[#8b3118]/50'
                }`}
              >
                明日预备集合竞价
              </button>
            </div>
            <div className="h-4 w-px bg-[#3b2e21]/30 shrink-0" />
            <div className="flex items-center gap-1 shrink-0">
              {tagButtons.map((item) => {
                const active = activeTag === item.tag;
                return (
                  <button
                    key={item.tag}
                    onClick={() => setActiveTag(item.tag)}
                    className={`px-2.5 py-1 rounded text-[11px] border transition-colors ${
                      active
                        ? 'bg-[#b72914] text-[#fff4e8] border-[#8e2a1b]'
                        : 'border-[#3b2e21] text-gray-500 hover:text-[#b72914] hover:border-[#b72914]/50'
                    }`}
                  >
                    {item.label} {item.count}
                  </button>
                );
              })}
            </div>
            <div className="h-4 w-px bg-[#3b2e21]/30 shrink-0" />
            <div className="flex items-center gap-1 shrink-0">
              {presetButtons.map((item) => {
                const active = activePreset === item.key;
                return (
                  <button
                    key={item.key}
                    onClick={() => setActivePreset(item.key)}
                    className={`px-2.5 py-1 rounded text-[11px] border transition-colors ${
                      active
                        ? 'bg-[#8b3118] text-[#fff4e8] border-[#6d2613]'
                        : 'border-[#3b2e21] text-gray-500 hover:text-[#8b3118] hover:border-[#8b3118]/50'
                    }`}
                  >
                    {item.label} {item.count}
                  </button>
                );
              })}
            </div>
          </div>
        }
        rightActions={
          <>
            <span className="text-[11px] text-gray-500">
              视图 <span className="font-mono text-gray-300">{viewMode === 'tomorrow_prep' ? '明日预备' : '今日竞价'}</span>
            </span>
            <span className={`text-[11px] ${snapshot.stale ? 'text-yellow-500' : 'text-green-500'}`}>{staleLabel}</span>
            <span className="text-[11px] text-gray-500">
              快照 <span className="font-mono text-gray-300">{snapshotClock}</span>
            </span>
            <button
              onClick={handleRefresh}
              disabled={loading || refreshing}
              className="flex items-center gap-1 px-2.5 py-1 text-[10px] rounded border border-[#3b2e21] text-gray-500 hover:text-white hover:border-blue-500 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
            >
              <Icons.RotateCcw size={10} />
              {refreshing ? '刷新中' : '刷新'}
            </button>
          </>
        }
      />

      {loadError && (
        <div className="px-4 py-2 border-b border-yellow-800/40 bg-yellow-900/20 text-[11px] text-yellow-300">{loadError}</div>
      )}
      {!loadError && auctionMetricsMessage && !auctionMetricsAvailable && (
        <div className="px-4 py-2 border-b border-amber-800/30 bg-amber-900/10 text-[11px] text-amber-700">
          {auctionMetricsMessage}
        </div>
      )}

      <div className="flex-1 p-3 grid grid-cols-12 gap-3 min-h-0">
        <div className="col-span-2 flex flex-col gap-3 min-h-0">
          <DashboardCard title="候选池结构" icon={Icons.Layers} className="h-44 shrink-0">
            <div className="h-full flex flex-col gap-2">
              {snapshot.poolSummaries.map((item) => {
                const ratio = snapshot.overview.totalStocks > 0 ? Math.round((item.count / snapshot.overview.totalStocks) * 100) : 0;
                return (
                  <div key={item.tag} className="space-y-1">
                    <div className="flex items-center justify-between text-xs">
                      <span className="text-gray-300">{item.label}</span>
                      <span className="font-mono text-gray-400">
                        {item.count} ({ratio}%)
                      </span>
                    </div>
                    <div className="h-2 rounded-full bg-[#eadfcb] overflow-hidden">
                      <div className="h-full bg-[#b72914]" style={{ width: `${ratio}%` }} />
                    </div>
                  </div>
                );
              })}
            </div>
          </DashboardCard>

          <DashboardCard title="竞价总览" icon={Icons.ThermometerSun} className="h-60 shrink-0">
            <div className="h-full grid grid-cols-2 gap-2.5 text-[11px]">
              <div className="rounded border border-[#d9ccb5] bg-[#f6efdf] px-2.5 py-2.5 flex flex-col justify-between">
                <div className="text-[#6d6253]">候选总数</div>
                <div className="font-mono text-[#2f2720] text-lg leading-none">{snapshot.overview.totalStocks}</div>
              </div>
              <div className="rounded border border-[#d9ccb5] bg-[#f6efdf] px-2.5 py-2.5 flex flex-col justify-between">
                <div className="text-[#6d6253]">可用行情</div>
                <div className="font-mono text-[#2f2720] text-lg leading-none">{snapshot.overview.availableQuoteCount}</div>
              </div>
              <div className="rounded border border-[#d69a90] bg-[#fff1ee] px-2.5 py-2.5 flex flex-col justify-between shadow-[inset_0_1px_0_rgba(255,255,255,0.75)]">
                <div className="text-[#923327] font-semibold">竞价涨停</div>
                <div className="font-mono text-[#b72914] text-lg font-bold leading-none">{snapshot.overview.limitOpenCount}</div>
              </div>
              <div className="rounded border border-[#dcb26f] bg-[#fff4dc] px-2.5 py-2.5 flex flex-col justify-between shadow-[inset_0_1px_0_rgba(255,255,255,0.75)]">
                <div className="text-[#8f621b] font-semibold">高开(&gt;=5%)</div>
                <div className="font-mono text-[#9a5f00] text-lg font-bold leading-none">{snapshot.overview.strongOpenCount}</div>
              </div>
              <div className="rounded border border-[#d9ccb5] bg-[#f6efdf] px-2.5 py-2.5 flex flex-col justify-between">
                <div className="text-[#6d6253]">平均竞价涨幅</div>
                <div className="font-mono text-[#1565c0] text-lg leading-none">{formatPct(snapshot.overview.avgOpenPct)}</div>
              </div>
              <div className="rounded border border-[#d9ccb5] bg-[#f6efdf] px-2.5 py-2.5 flex flex-col justify-between">
                <div className="text-[#6d6253]">竞价额覆盖</div>
                <div className="font-mono text-[#2f2720] text-lg leading-none">
                  {auctionMetricsAvailable
                    ? `${snapshot.overview.auctionMetricCount}/${snapshot.overview.totalStocks}`
                    : '--'}
                </div>
              </div>
            </div>
          </DashboardCard>

          <DashboardCard title="板块集合竞价" icon={Icons.BarChart3} className="flex-1 min-h-0">
            <div className="h-full overflow-y-auto custom-scrollbar space-y-1 pr-1">
              {snapshot.sectors.length === 0 ? (
                <div className="h-full flex items-center justify-center text-xs text-gray-500">{loading ? '加载中...' : '暂无板块数据'}</div>
              ) : (
                <>
                  <button
                    onClick={() => setActiveSector('all')}
                    className={`w-full rounded border px-2 py-1 text-left text-[11px] transition-colors ${
                      activeSector === 'all'
                        ? 'border-[#8e2a1b] bg-[#fff1ee] text-[#8e2a1b]'
                        : 'border-[#eadfcb] bg-[#f6efdf] text-gray-500 hover:border-[#8e2a1b]/50'
                    }`}
                  >
                    全部板块
                  </button>
                  {snapshot.sectors.slice(0, 12).map((sector) => {
                    const active = activeSector === sector.sector;
                    const hasSectorQuote = sectorHasQuoteMap.get(sector.sector) === true;
                    return (
                      <button
                        key={sector.sector}
                        onClick={() => setActiveSector((prev) => (prev === sector.sector ? 'all' : sector.sector))}
                        className={`w-full rounded border px-2 py-1.5 text-left transition-colors ${
                          active
                            ? 'border-[#8e2a1b] bg-[#fff1ee]'
                            : 'border-[#eadfcb] bg-[#f6efdf] hover:border-[#8e2a1b]/50'
                        }`}
                      >
                        <div className="flex items-center justify-between text-xs">
                          <span className={active ? 'text-[#8e2a1b]' : 'text-gray-300'}>{sector.sector}</span>
                          <span className="font-mono text-gray-500">{sector.stockCount}只</span>
                        </div>
                        <div className="mt-1 flex items-center justify-between text-[10px]">
                          <span className="text-gray-500">
                            均开 <span className="font-mono text-blue-400">{formatOptionalPct(sector.avgOpenPct, hasSectorQuote)}</span>
                          </span>
                          <span className="text-red-500 font-mono">竞价涨停 {sector.limitOpenCount}</span>
                        </div>
                      </button>
                    );
                  })}
                </>
              )}
            </div>
          </DashboardCard>
        </div>

        <DashboardCard title="个股集合竞价明细" icon={Icons.Clock} className="col-span-10 min-h-0">
          <div className="h-full flex flex-col gap-1.5 -mx-1">
            <div className="flex items-center justify-between gap-1 px-1">
              <div className="text-[11px] text-gray-500">
                目标交易日 <span className="font-mono text-gray-300">{snapshot.actualDate || targetDate}</span>
                <span className="mx-1 text-gray-600">|</span>
                候选来源日 <span className="font-mono text-gray-300">{snapshot.previousTradeDate || '--'}</span>
                <span className="mx-1 text-gray-600">|</span>
                板块筛选{' '}
                <span className="font-mono text-gray-300">{activeSector === 'all' ? '全部' : activeSector}</span>
              </div>
              <input
                type="text"
                value={searchText}
                onChange={(e) => setSearchText(e.target.value)}
                placeholder="搜索代码 / 名称 / 板块"
                className="w-64 bg-[#f6efdf] border border-[#3b2e21] rounded px-2 py-1 text-[11px] text-gray-300 focus:outline-none focus:border-blue-500"
              />
              <button
                type="button"
                onClick={resetSort}
                className="px-2 py-1 text-[11px] rounded border border-[#3b2e21] text-gray-500 hover:text-[#8e2a1b] hover:border-[#8e2a1b]/50 transition-colors"
                title="恢复默认排序（连板数降序）"
              >
                排序重置
              </button>
            </div>

            <div className="text-[10px] text-gray-500 px-1">
              说明：9:15 / 9:20 / 9:25 展示对应时点的公开竞价涨幅。
              {!auctionMetricsAvailable && auctionMetricsMessage ? ` 当前${auctionMetricsMessage}。` : ''}
            </div>

            <div className="flex-1 overflow-auto custom-scrollbar -mx-1 px-1">
              <table className="w-full min-w-[1224px] table-fixed text-[11px] border-collapse">
                <colgroup>
                  <col style={{ width: '110px' }} />
                  <col style={{ width: '82px' }} />
                  <col style={{ width: '100px' }} />
                  <col style={{ width: '82px' }} />
                  <col style={{ width: '48px' }} />
                  <col style={{ width: '68px' }} />
                  <col style={{ width: '80px' }} />
                  <col style={{ width: '80px' }} />
                  <col style={{ width: '84px' }} />
                  <col style={{ width: '84px' }} />
                  <col style={{ width: '84px' }} />
                  <col style={{ width: '86px' }} />
                  <col style={{ width: '92px' }} />
                  <col style={{ width: '72px' }} />
                </colgroup>
                <thead>
                  <tr className="border-b border-[#eadfcb] text-gray-500 whitespace-nowrap">
                    {renderSortableHeader('个股', 'name', 'left')}
                    {renderSortableHeader('来源', 'source', 'left')}
                    {renderSortableHeader('板块', 'sector', 'left')}
                    {renderSortableHeader('板块竞价幅度', 'sectorAuctionPct')}
                    {renderSortableHeader('昨板', 'yesterdayBoard')}
                    {renderSortableHeader('竞价', 'auctionPrice')}
                    {renderSortableHeader('竞价涨幅', 'openPct')}
                    {renderSortableHeader('现涨幅', 'latestPct')}
                    {renderSortableHeader('9:15 涨幅', 'pct0915')}
                    {renderSortableHeader('9:20 涨幅', 'pct0920')}
                    {renderSortableHeader('9:25 涨幅', 'pct0925')}
                    {renderSortableHeader('竞价额', 'auctionAmount')}
                    {renderSortableHeader('流动市值', 'floatVal')}
                    {renderSortableHeader('状态', 'signal')}
                  </tr>
                </thead>
                <tbody>
                  {sortedStocks.length === 0 && (
                    <tr>
                      <td colSpan={14} className="py-5 text-center text-gray-500">
                        {loading ? '加载中...' : '没有匹配到候选股票'}
                      </td>
                    </tr>
                  )}
                  {sortedStocks.map((item) => (
                    <tr
                      key={`${item.code}-${item.primaryPoolTag}`}
                      className="border-b border-[#eadfcb]/60 hover:bg-[#eadfcb] cursor-pointer"
                      onClick={() => setSelectedStock(item)}
                      title="点击查看集合竞价详情"
                    >
                      <td className="py-1 pr-1 align-top">
                        <div className="text-gray-300 truncate" title={item.name}>{item.name}</div>
                        <div className="font-mono text-gray-500 leading-[14px]">{item.code}</div>
                      </td>
                      <td className="py-1 pr-1 align-top">
                        <div className="flex flex-wrap gap-0.5">
                          {item.poolTags.map((tag) => (
                            <span
                              key={`${item.code}-${tag}`}
                              className="px-1 py-0.5 rounded border border-[#3b2e21] bg-[#f6efdf] text-[10px] text-gray-500"
                            >
                              {TAG_LABEL_MAP[tag] || tag}
                            </span>
                          ))}
                        </div>
                      </td>
                      <td className="py-1 pr-1 text-gray-300 truncate" title={item.sector || '--'}>
                        {item.sector || '--'}
                      </td>
                      <td className="py-1 text-right font-mono text-blue-400">
                        {formatOptionalPct(item.sectorAuctionPct || 0, sectorHasQuoteMap.get(item.sector) === true)}
                      </td>
                      <td className="py-1 text-right font-mono text-gray-500">{item.yesterdayBoard || '--'}</td>
                      <td className="py-1 text-right font-mono text-gray-300">{formatPrice(item.auctionPrice || item.openPrice)}</td>
                      <td className={`py-1 text-right font-mono ${item.openPct >= 0 ? 'text-red-500' : 'text-green-500'}`}>
                        {formatPct(item.openPct)}
                      </td>
                      <td className={`py-1 text-right font-mono ${item.latestPct >= 0 ? 'text-red-500' : 'text-green-500'}`}>
                        {formatPct(item.latestPct)}
                      </td>
                      {renderTimeCell(item.pct0915)}
                      {renderTimeCell(item.pct0920)}
                      {renderTimeCell(item.pct0925)}
                      <td className="py-1 text-right font-mono text-blue-400">
                        {formatOptionalMoney(item.auctionAmount, auctionMetricsAvailable)}
                      </td>
                      <td className="py-1 text-right font-mono text-gray-400">{formatFloatVal(item.floatVal || 0)}</td>
                      <td className="py-1 text-right">
                        <span className="text-[10px] px-1 py-0.5 rounded border border-[#3b2e21] text-gray-500">{item.signal}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </DashboardCard>
      </div>

      <AuctionStockDetailModal
        stock={selectedStock}
        chartDate={snapshot.actualDate || snapshot.previousTradeDate || targetDate}
        sector={selectedStock ? sectorMap.get(selectedStock.sector) || null : null}
        sectorHasData={selectedStock ? sectorHasQuoteMap.get(selectedStock.sector) === true : false}
        auctionMetricsAvailable={auctionMetricsAvailable}
        auctionMetricsMessage={auctionMetricsMessage}
        onClose={() => setSelectedStock(null)}
      />

      {isMock && (
        <div className="px-4 py-2 border-t border-[#3b2e21] text-[10px] text-yellow-600 bg-yellow-900/10">
          当前为 Mock 模式，集合竞价页展示为空数据。
        </div>
      )}
    </div>
  );
};

export default AuctionPage;
