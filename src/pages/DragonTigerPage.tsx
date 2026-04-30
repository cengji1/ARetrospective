/*
 * 文件说明：龙虎榜页面容器页面。
 * 作用：负责组装页面级组件、请求数据并承接导航进入后的主要业务视图。
 */

import React, { useEffect, useMemo, useState } from 'react'; // 引入页面状态、派生计算和副作用能力。
import { useNavigate, useSearchParams } from 'react-router-dom'; // 处理页面跳转和 URL 查询参数。
import { Icons } from '../components/common/Icons'; // 页面图标集合。
import NavBar from '../components/common/NavBar'; // 顶部导航。
import SubNavBar from '../components/common/SubNavBar'; // 龙虎榜模式切换栏。
import SectionLoading from '../components/common/SectionLoading'; // 懒加载图表时的占位态。
import SeatTable from '../components/dragon/SeatTable'; // 龙虎榜席位明细表。
import CalendarFilter from '../components/dragon/CalendarFilter'; // 交易日筛选器。
import HistoryBacktest from '../components/dragon/HistoryBacktest'; // 历史回测组件。
import { DRAGON_TIGER_DB } from '../mocks/dragonData'; // mock 模式下的龙虎榜数据。
import {
  fetchDragonList,
  fetchDragonSeatHistory,
  fetchDragonSectorSummary,
} from '../services/dragonService';
import { shouldUseMock } from '../services/apiClient'; // 判断是否走 mock 数据。
import { addLocalDays, formatLocalDate } from '../utils/date'; // 日期偏移与格式化工具。
import type {
  DragonSeat,
  DragonSectorSummary,
  DragonTigerItem,
  StockHistory,
} from '../types/stock';
import { useTimeMachine } from '../context/TimeMachineContext'; // 获取当前选中的复盘日期。

type SeatMarkSide = '买' | '卖' | 'T';
type SidebarSeatMark = { name: string; side: SeatMarkSide };
type DominantSeatCategory = '游资' | '机构' | '散户' | '量化';
type DragonSectorGroup = {
  name: string;
  summary: DragonSectorSummary;
  stocks: DragonTigerItem[];
};
type DragonSeatGroup = {
  name: string;
  buyAmount: number;
  sellAmount: number;
  netAmount: number;
  stockCount: number;
  stocks: DragonTigerItem[];
};
type SidebarGroupMode = 'none' | 'sector' | 'seat';

const buildRecentDates = (baseDate: string, count = 3): string[] => // 生成最近几个交易日的候选日期按钮。
  Array.from({ length: count }, (_, index) => addLocalDays(baseDate, -index));

const EMPTY_HISTORY: StockHistory = { // 个股历史回测数据的空状态兜底值。
  winRate: 0,
  avgPremium: 0,
  records: [],
};

function itemKey(item: DragonTigerItem): string { // 为同一只股票的 day1/day3 记录生成稳定键值。
  return `${item.code}-${item.boardPeriod || 'day1'}`;
}

const normalizeSeats = (seats: DragonSeat[]): DragonSeat[] => { // 过滤无效席位并保留最重要的前五条。
  return (seats || [])
    .filter((seat) => Number(seat.amount || 0) > 0 && String(seat.name || '').trim().length > 0)
    .sort((a, b) => Number(b.amount || 0) - Number(a.amount || 0))
    .slice(0, 5);
};

const GENERIC_SEAT_TAGS = new Set(['', '机构', '外资', '散户', '量化', '游资', '北向']);
const SEAT_MARK_BASE_CLASS = 'rounded border px-1.5 py-0.5 text-[11px] font-medium leading-none';

const isTwangText = (value: string): boolean => {
  const compact = String(value || '').replace(/\s+/g, '');
  if (!compact) {
    return false;
  }
  return /[tｔＴ]\s*王/i.test(compact) || compact.toLowerCase().includes('t王');
};

const getSeatMarkColorClass = (side: SeatMarkSide): string => {
  if (side === '买') {
    return 'border-[#a24b3f] bg-[#f4dbd4] text-[#8e2a1b]';
  }
  if (side === '卖') {
    return 'border-[#4f8a68] bg-[#dff1e6] text-[#1f6a45]';
  }
  return 'border-[#596b83] bg-[#e4ebf7] text-[#2f4f7f]';
};

const resolveSeatCategoryForDominant = (seat: DragonSeat): DominantSeatCategory | null => {
  const tag = String(seat.tag || '').trim();
  const seatName = String(seat.name || '').trim();

  if (isTwangText(tag) || isTwangText(seatName)) {
    return '散户';
  }
  if (tag === '机构' || seatName.includes('机构专用')) {
    return '机构';
  }
  if (tag.includes('量化') || seatName.includes('量化')) {
    return '量化';
  }
  if (tag === '散户') {
    return '散户';
  }

  if (tag && !GENERIC_SEAT_TAGS.has(tag) && tag !== '外资' && tag !== '北向') {
    return '游资';
  }
  if (tag === '游资') {
    return '游资';
  }
  return null;
};

const resolveDominantSeatCategory = (buySeats: DragonSeat[]): DominantSeatCategory | null => {
  const totals: Record<DominantSeatCategory, number> = {
    游资: 0,
    机构: 0,
    散户: 0,
    量化: 0,
  };

  buySeats.forEach((seat) => {
    const category = resolveSeatCategoryForDominant(seat);
    if (!category) {
      return;
    }
    totals[category] += Math.abs(Number(seat.amount || 0));
  });

  const ranked = (Object.entries(totals) as Array<[DominantSeatCategory, number]>)
    .filter(([, amount]) => amount > 0)
    .sort((a, b) => b[1] - a[1]);

  if (ranked.length === 0) {
    return null;
  }
  if (ranked.length > 1 && ranked[0][1] === ranked[1][1]) {
    return null;
  }
  return ranked[0][0];
};

const extractSidebarMarks = (
  seats: DragonSeat[],
): { featuredYouziNames: string[]; hasTwang: boolean } => {
  const featuredYouziNames: string[] = [];
  const seen = new Set<string>();
  let hasTwang = false;

  for (const seat of seats) {
    const tag = String(seat.tag || '').trim();
    const seatName = String(seat.name || '').trim();

    if (isTwangText(tag) || isTwangText(seatName)) {
      hasTwang = true;
    }

    if (!tag || GENERIC_SEAT_TAGS.has(tag) || isTwangText(tag) || seen.has(tag)) {
      continue;
    }
    seen.add(tag);
    featuredYouziNames.push(tag);
    if (featuredYouziNames.length >= 2) {
      break;
    }
  }

  return { featuredYouziNames, hasTwang };
};

const resolveActiveSeats = (item: DragonTigerItem): { buySeats: DragonSeat[]; sellSeats: DragonSeat[] } => {
  if (item.boardPeriod === 'day3') {
    return item.day3.buySeats.length || item.day3.sellSeats.length
      ? item.day3
      : item.day1;
  }
  return item.day1.buySeats.length || item.day1.sellSeats.length
    ? item.day1
    : item.day3;
};

const resolveSeatMarkName = (seat: DragonSeat): string => {
  const tag = String(seat.tag || '').trim();
  const seatName = String(seat.name || '').trim();
  if (isTwangText(tag) || isTwangText(seatName)) {
    return 'T王';
  }
  if (!tag || GENERIC_SEAT_TAGS.has(tag)) {
    return '';
  }
  return tag;
};

const resolveSeatGroupName = (seat: DragonSeat): string => {
  const tag = String(seat.tag || '').trim();
  const seatName = String(seat.name || '').trim();

  if (isTwangText(tag) || isTwangText(seatName)) {
    return 'T王';
  }
  if (seatName.includes('沪股通') || seatName.includes('深股通') || tag === '北向' || tag === '外资') {
    return '北向';
  }
  if (tag === '机构' || seatName.includes('机构专用')) {
    return '机构';
  }
  if (tag.includes('量化') || seatName.includes('量化')) {
    return '量化';
  }
  if (tag === '散户' || seatName.includes('中小投资者') || seatName.includes('其他自然人')) {
    return '散户';
  }
  if (tag && !GENERIC_SEAT_TAGS.has(tag)) {
    return tag;
  }
  if (tag === '游资') {
    return '游资';
  }
  return '';
};

const buildSidebarSeatMarks = (
  buySeats: DragonSeat[],
  sellSeats: DragonSeat[],
): SidebarSeatMark[] => {
  const summary = new Map<string, { buy: number; sell: number }>();

  const apply = (seat: DragonSeat, direction: 'buy' | 'sell') => {
    const name = resolveSeatMarkName(seat);
    if (!name) {
      return;
    }
    if (!summary.has(name)) {
      summary.set(name, { buy: 0, sell: 0 });
    }
    const item = summary.get(name)!;
    const amount = Math.abs(Number(seat.amount || 0));
    if (direction === 'buy') {
      item.buy += amount;
    } else {
      item.sell += amount;
    }
  };

  buySeats.forEach((seat) => apply(seat, 'buy'));
  sellSeats.forEach((seat) => apply(seat, 'sell'));

  return Array.from(summary.entries())
    .map(([name, flow]) => {
      const side: SeatMarkSide =
        flow.buy > 0 && flow.sell > 0
          ? 'T'
          : flow.buy > 0
            ? '买'
            : '卖';
      return {
        name,
        side,
        weight: Math.max(flow.buy, flow.sell),
      };
    })
    .sort((a, b) => b.weight - a.weight || a.name.localeCompare(b.name, 'zh-CN'))
    .slice(0, 3)
    .map(({ name, side }) => ({ name, side }));
};

const getPrimarySeatMarkDisplay = (
  item: DragonTigerItem,
): { text: string; className: string } | null => {
  if (!item.dominantSeatCategory) {
    return null;
  }
  return {
    text: item.dominantSeatCategory,
    className: `${SEAT_MARK_BASE_CLASS} border-[#a77b2d] bg-[#f6e8c9] text-[#7f5607]`,
  };
};

const normalizeDragonItem = (item: DragonTigerItem): DragonTigerItem => ({
  ...item,
  boardPeriod: item.boardPeriod || (String(item.reason || '').includes('连续') ? 'day3' : 'day1'),
  boardLabel: item.boardLabel || (String(item.reason || '').includes('连续') ? '三日榜' : '单日榜'),
  day1: {
    buySeats: normalizeSeats(item.day1?.buySeats ?? []),
    sellSeats: normalizeSeats(item.day1?.sellSeats ?? []),
  },
  day3: {
    buySeats: normalizeSeats(item.day3?.buySeats ?? []),
    sellSeats: normalizeSeats(item.day3?.sellSeats ?? []),
  },
});

const hydrateDragonSidebarMarks = (item: DragonTigerItem): DragonTigerItem => {
  const active = resolveActiveSeats(item);
  const activeSeats = [...active.buySeats, ...active.sellSeats];
  const fallbackMarks = extractSidebarMarks(activeSeats);
  const computedSeatMarks = buildSidebarSeatMarks(active.buySeats, active.sellSeats);

  const featuredYouziNames = Array.isArray(item.featuredYouziNames)
    ? item.featuredYouziNames.filter((name) => String(name || '').trim().length > 0).slice(0, 2)
    : fallbackMarks.featuredYouziNames;
  const hasTwang = typeof item.hasTwang === 'boolean'
    ? (item.hasTwang || fallbackMarks.hasTwang)
    : fallbackMarks.hasTwang;
  const fallbackSeatMarks: SidebarSeatMark[] = [
    ...(featuredYouziNames || []).map((name) => ({ name, side: 'T' } as SidebarSeatMark)),
    ...(hasTwang ? [{ name: 'T王', side: 'T' } as SidebarSeatMark] : []),
  ];
  const sidebarSeatMarks = computedSeatMarks.length > 0 ? computedSeatMarks : fallbackSeatMarks;
  const dominantSeatCategory = resolveDominantSeatCategory(active.buySeats);

  return {
    ...item,
    featuredYouziNames,
    hasTwang,
    sidebarSeatMarks,
    dominantSeatCategory,
  };
};

const normalizeDragonList = (items: DragonTigerItem[]): DragonTigerItem[] => {
  const byEntry = new Map<string, DragonTigerItem>();
  for (const raw of items) {
    const item = hydrateDragonSidebarMarks(normalizeDragonItem(raw));
    const key = itemKey(item);
    const prev = byEntry.get(key);
    if (!prev) {
      byEntry.set(key, item);
      continue;
    }
    const replace =
      Math.abs(item.netAmount) > Math.abs(prev.netAmount) ||
      (Math.abs(item.netAmount) === Math.abs(prev.netAmount) && item.score > prev.score);
    if (replace) {
      byEntry.set(key, item);
    }
  }

  const grouped = new Map<string, DragonTigerItem[]>();
  for (const item of byEntry.values()) {
    if (!grouped.has(item.code)) {
      grouped.set(item.code, []);
    }
    grouped.get(item.code)!.push(item);
  }

  const codes = Array.from(grouped.keys()).sort((a, b) => {
    const aMax = Math.max(...grouped.get(a)!.map((item) => Math.abs(item.netAmount)));
    const bMax = Math.max(...grouped.get(b)!.map((item) => Math.abs(item.netAmount)));
    return bMax - aMax;
  });

  const rows: DragonTigerItem[] = [];
  for (const code of codes) {
    const list = grouped.get(code)!;
    list.sort((a, b) => {
      const aPriority = a.boardPeriod === 'day1' ? 0 : 1;
      const bPriority = b.boardPeriod === 'day1' ? 0 : 1;
      if (aPriority !== bPriority) {
        return aPriority - bPriority;
      }
      return Math.abs(b.netAmount) - Math.abs(a.netAmount);
    });
    rows.push(...list);
  }
  return rows;
};

const INITIAL_MOCK_DRAGON_LIST = normalizeDragonList(DRAGON_TIGER_DB);
const EMPTY_SECTOR_SUMMARY: DragonSectorSummary[] = [];
const CapitalChart = React.lazy(() => import('../components/dragon/CapitalChart'));

const resolvePrimarySector = (item: DragonTigerItem): string => {
  const primary = String(item.primarySector || '').trim();
  if (primary) {
    return primary;
  }
  const sectors = Array.isArray(item.sectors) ? item.sectors : [];
  const first = String(sectors[0] || '').trim();
  return first || '未分类';
};

const getNetAmountColorClass = (amount: number): string =>
  amount >= 0 ? 'text-red-400' : 'text-green-400';

const formatYiAmount = (amount: number): string => {
  const yi = Number(amount || 0) / 100000000;
  const digits = Math.abs(yi) >= 1 ? 2 : 3;
  return `${yi.toFixed(digits)}亿`;
};

const formatYiAbsAmount = (amount: number): string => {
  const yi = Math.abs(Number(amount || 0)) / 100000000;
  const digits = yi >= 1 ? 2 : 3;
  return `${yi.toFixed(digits)}亿`;
};

const formatNetAmountLabel = (amount: number): string =>
  `${amount >= 0 ? '净买' : '净卖'}: ${formatYiAbsAmount(amount)}`;

const DragonTigerPage: React.FC<{ onSearchClick?: () => void }> = ({
  onSearchClick,
}) => {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const { selectedDate, setSelectedDate, todayStr } = useTimeMachine();
  const isMock = shouldUseMock();
  const activeDate =
    selectedDate === 'today' ? todayStr || formatLocalDate() : selectedDate;

  const [stockList, setStockList] = useState<DragonTigerItem[]>(
    isMock ? INITIAL_MOCK_DRAGON_LIST : [],
  );
  const [selectedStock, setSelectedStock] = useState<DragonTigerItem | null>(
    isMock ? INITIAL_MOCK_DRAGON_LIST[0] ?? null : null,
  );
  const [selectedSeat, setSelectedSeat] = useState<DragonSeat | null>(null);
  const [seatHistory, setSeatHistory] = useState<StockHistory>(EMPTY_HISTORY);
  const [sectorSummary, setSectorSummary] = useState<DragonSectorSummary[]>(EMPTY_SECTOR_SUMMARY);
  const [loading, setLoading] = useState(false);
  const [loadError, setLoadError] = useState('');
  const [sidebarMode, setSidebarMode] = useState<SidebarGroupMode>('none');
  const [expandedSectorNames, setExpandedSectorNames] = useState<Record<string, boolean>>({});
  const [expandedSeatNames, setExpandedSeatNames] = useState<Record<string, boolean>>({});

  const dateOptions = useMemo(() => {
    if (!selectedStock) {
      return buildRecentDates(activeDate);
    }
    const set = new Set<string>([activeDate]);
    for (const record of selectedStock.stockHistory.records || []) {
      if (record.date) {
        set.add(record.date);
      }
      if (set.size >= 3) {
        break;
      }
    }
    return Array.from(set).slice(0, 3);
  }, [activeDate, selectedStock]);

  const sectorGroups = useMemo<DragonSectorGroup[]>(() => {
    const grouped = new Map<string, DragonTigerItem[]>();
    stockList.forEach((item) => {
      const sector = resolvePrimarySector(item);
      if (!grouped.has(sector)) {
        grouped.set(sector, []);
      }
      grouped.get(sector)!.push(item);
    });

    const summaryOrder = new Map<string, number>();
    const summaryMap = new Map<string, DragonSectorSummary>();
    sectorSummary.forEach((row, index) => {
      summaryOrder.set(row.name, index);
      summaryMap.set(row.name, row);
    });

    const groups = Array.from(grouped.entries()).map(([name, stocks]) => {
      const dedupCodes = Array.from(new Set(stocks.map((item) => item.code))).sort();
      const fallbackSummary: DragonSectorSummary = {
        name,
        stockCount: dedupCodes.length,
        codes: dedupCodes,
        totalNetAmount: Number(stocks.reduce((sum, item) => sum + Number(item.netAmount || 0), 0).toFixed(2)),
        institutionNetAmount: 0,
        youziNetAmount: 0,
        retailNetAmount: 0,
        quantNetAmount: 0,
        northNetAmount: 0,
      };
      return {
        name,
        summary: summaryMap.get(name) || fallbackSummary,
        stocks: [...stocks].sort((a, b) => Math.abs(Number(b.netAmount || 0)) - Math.abs(Number(a.netAmount || 0))),
      };
    });

    groups.sort((a, b) => {
      const aOrder = summaryOrder.has(a.name) ? summaryOrder.get(a.name)! : Number.MAX_SAFE_INTEGER;
      const bOrder = summaryOrder.has(b.name) ? summaryOrder.get(b.name)! : Number.MAX_SAFE_INTEGER;
      if (aOrder !== bOrder) {
        return aOrder - bOrder;
      }
      return Math.abs(Number(b.summary.totalNetAmount || 0)) - Math.abs(Number(a.summary.totalNetAmount || 0));
    });

    return groups;
  }, [sectorSummary, stockList]);

  const defaultSortedStocks = useMemo<DragonTigerItem[]>(() => {
    return [...stockList].sort((a, b) => {
      const pctDiff = Number(b.limitPct || 0) - Number(a.limitPct || 0);
      if (pctDiff !== 0) {
        return pctDiff;
      }
      const netDiff = Math.abs(Number(b.netAmount || 0)) - Math.abs(Number(a.netAmount || 0));
      if (netDiff !== 0) {
        return netDiff;
      }
      return Number(b.score || 0) - Number(a.score || 0);
    });
  }, [stockList]);

  const seatGroups = useMemo<DragonSeatGroup[]>(() => {
    type StockFlow = {
      stock: DragonTigerItem;
      buyAmount: number;
      sellAmount: number;
    };
    type GroupFlow = {
      name: string;
      buyAmount: number;
      sellAmount: number;
      stocks: Map<string, StockFlow>;
    };

    const groupMap = new Map<string, GroupFlow>();

    const appendSeat = (stock: DragonTigerItem, seat: DragonSeat, direction: 'buy' | 'sell') => {
      const groupName = resolveSeatGroupName(seat);
      if (!groupName) {
        return;
      }
      if (!groupMap.has(groupName)) {
        groupMap.set(groupName, {
          name: groupName,
          buyAmount: 0,
          sellAmount: 0,
          stocks: new Map<string, StockFlow>(),
        });
      }

      const group = groupMap.get(groupName)!;
      const amount = Math.abs(Number(seat.amount || 0));
      if (amount <= 0) {
        return;
      }
      if (direction === 'buy') {
        group.buyAmount += amount;
      } else {
        group.sellAmount += amount;
      }

      const key = itemKey(stock);
      if (!group.stocks.has(key)) {
        group.stocks.set(key, {
          stock,
          buyAmount: 0,
          sellAmount: 0,
        });
      }
      const stockFlow = group.stocks.get(key)!;
      if (direction === 'buy') {
        stockFlow.buyAmount += amount;
      } else {
        stockFlow.sellAmount += amount;
      }
    };

    stockList.forEach((stock) => {
      const active = resolveActiveSeats(stock);
      active.buySeats.forEach((seat) => appendSeat(stock, seat, 'buy'));
      active.sellSeats.forEach((seat) => appendSeat(stock, seat, 'sell'));
    });

    return Array.from(groupMap.values())
      .map((group) => {
        const stocks = Array.from(group.stocks.values())
          .sort((a, b) => {
            const aNet = Math.abs(a.buyAmount - a.sellAmount);
            const bNet = Math.abs(b.buyAmount - b.sellAmount);
            if (aNet !== bNet) {
              return bNet - aNet;
            }
            return Number(b.stock.limitPct || 0) - Number(a.stock.limitPct || 0);
          })
          .map((entry) => entry.stock);
        const buyAmount = Number(group.buyAmount.toFixed(2));
        const sellAmount = Number(group.sellAmount.toFixed(2));
        return {
          name: group.name,
          buyAmount,
          sellAmount,
          netAmount: Number((buyAmount - sellAmount).toFixed(2)),
          stockCount: stocks.length,
          stocks,
        };
      })
      .sort((a, b) => {
        const netDiff = Math.abs(Number(b.netAmount || 0)) - Math.abs(Number(a.netAmount || 0));
        if (netDiff !== 0) {
          return netDiff;
        }
        return b.stockCount - a.stockCount;
      });
  }, [stockList]);

  const selectedSectorSummary = useMemo(() => {
    if (!selectedStock) {
      return null;
    }
    const sectorName = resolvePrimarySector(selectedStock);
    return (
      sectorGroups.find((group) => group.name === sectorName)?.summary ?? null
    );
  }, [sectorGroups, selectedStock]);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      setLoading(true);
      setLoadError('');
      try {
        const [rawData, sectorRows] = await Promise.all([
          fetchDragonList(activeDate),
          fetchDragonSectorSummary(activeDate).catch(() => [] as DragonSectorSummary[]),
        ]);
        const data = normalizeDragonList(rawData);
        if (cancelled) {
          return;
        }
        setStockList(data);
        setSectorSummary(sectorRows);
        setSelectedStock((prev) => {
          if (data.length === 0) {
            return null;
          }
          if (prev) {
            const keep = data.find((item) => itemKey(item) === itemKey(prev));
            if (keep) {
              return keep;
            }
          }
          return data[0];
        });
      } catch (err) {
        console.error('龙虎榜数据加载失败:', err);
        if (cancelled) {
          return;
        }
        setLoadError('当前日期暂无可用龙虎榜数据。');
        if (isMock) {
          setStockList(INITIAL_MOCK_DRAGON_LIST);
          setSectorSummary(EMPTY_SECTOR_SUMMARY);
          setSelectedStock(INITIAL_MOCK_DRAGON_LIST[0] ?? null);
        } else {
          setStockList([]);
          setSectorSummary(EMPTY_SECTOR_SUMMARY);
          setSelectedStock(null);
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
          setSelectedSeat(null);
          setSeatHistory(EMPTY_HISTORY);
          setExpandedSectorNames({});
          setExpandedSeatNames({});
        }
      }
    };
    void load();

    return () => {
      cancelled = true;
    };
  }, [activeDate, isMock]);

  useEffect(() => {
    const code = searchParams.get('code');
    if (code && stockList.length > 0) {
      const found = stockList.find((s) => s.code === code);
      if (found) {
        setSelectedStock(found);
      }
      setSearchParams({}, { replace: true });
    }
  }, [stockList, searchParams, setSearchParams]);

  useEffect(() => {
    let cancelled = false;
    if (!selectedSeat || !selectedStock) {
      setSeatHistory(EMPTY_HISTORY);
      return;
    }

    const period = selectedStock.boardPeriod || 'day1';
    setSeatHistory(EMPTY_HISTORY);
    const load = async () => {
      try {
        const history = await fetchDragonSeatHistory(activeDate, selectedSeat.name, period, 20);
        if (!cancelled) {
          setSeatHistory(history);
        }
      } catch (error) {
        console.error('席位历史回放加载失败', error);
        if (!cancelled) {
          setSeatHistory(EMPTY_HISTORY);
        }
      }
    };
    void load();

    return () => {
      cancelled = true;
    };
  }, [activeDate, selectedSeat, selectedStock]);

  const currentSeats = useMemo(() => {
    if (!selectedStock) {
      return { buySeats: [], sellSeats: [] };
    }
    return resolveActiveSeats(selectedStock);
  }, [selectedStock]);

  const handleStockSelect = (stock: DragonTigerItem) => {
    setSelectedStock(stock);
    setSelectedSeat(null);
  };

  const historyInfo = useMemo(() => {
    if (!selectedStock) {
      return {
        title: '历史同类型榜单回测',
        stats: { winRate: 0, avgPremium: 0 },
        records: [],
        mode: 'stock' as const,
      };
    }
    if (selectedSeat) {
      return {
        title: `历史同席位榜单：${selectedSeat.name}`,
        stats: { winRate: seatHistory.winRate, avgPremium: seatHistory.avgPremium },
        records: seatHistory.records,
        mode: 'seat' as const,
      };
    }
    return {
      title: `历史同类型榜单回测（${selectedStock.boardLabel || '单日榜'}）`,
      stats: {
        winRate: selectedStock.stockHistory.winRate,
        avgPremium: selectedStock.stockHistory.avgPremium,
      },
      records: selectedStock.stockHistory.records,
      mode: 'stock' as const,
    };
  }, [seatHistory, selectedSeat, selectedStock]);

  const toggleSectorGroup = (name: string) => {
    setExpandedSectorNames((prev) => ({
      ...prev,
      [name]: !prev[name],
    }));
  };

  const toggleSeatGroup = (name: string) => {
    setExpandedSeatNames((prev) => ({
      ...prev,
      [name]: !prev[name],
    }));
  };

  const sidebarModeHint =
    sidebarMode === 'none'
      ? '按涨幅排序'
      : sidebarMode === 'sector'
        ? '板块分组'
        : '席位分组';

  const renderSidebarStockItem = (s: DragonTigerItem, keyPrefix: string) => {
    const primarySeatMark = getPrimarySeatMarkDisplay(s);
    return (
      <div
        key={`${keyPrefix}-${itemKey(s)}`}
        onClick={() => handleStockSelect(s)}
        className={`p-3 border-b border-[#eadfcb] cursor-pointer hover:bg-[#f1e7d4] transition-colors ${
          selectedStock && itemKey(selectedStock) === itemKey(s) ? 'bg-[#eadfcb]' : ''
        }`}
      >
        <div className="mb-1 flex items-center justify-between">
          <span
            className="cursor-pointer font-bold text-gray-200 hover:text-blue-400"
            onClick={(event) => {
              event.stopPropagation();
              navigate(`/review?code=${s.code}`);
            }}
          >
            {s.name}
          </span>
          <span
            className={`font-mono text-sm font-bold ${
              s.limitPct > 0 ? 'text-red-500' : 'text-green-500'
            }`}
          >
            {s.limitPct > 0 ? '+' : ''}
            {s.limitPct}%
          </span>
        </div>
        <div className="flex items-center justify-between text-xs">
          <div className="flex items-center gap-1.5 min-w-0">
            <span className="font-mono text-gray-500">{s.code}</span>
            <span
              className={`rounded px-1.5 py-0.5 border text-[10px] font-medium leading-none shrink-0 ${
                s.boardPeriod === 'day3'
                  ? 'border-[#7b4b9a] bg-[#efe5fb] text-[#5f3482]'
                  : 'border-[#3f6f9a] bg-[#e2eef8] text-[#1f527f]'
              }`}
            >
              {s.boardLabel || (s.boardPeriod === 'day3' ? '三日榜' : '单日榜')}
            </span>
            {primarySeatMark ? (
              <span className={`truncate max-w-[122px] ${primarySeatMark.className}`} title={primarySeatMark.text}>
                {primarySeatMark.text}
              </span>
            ) : null}
          </div>
          <span className={`font-mono ${getNetAmountColorClass(s.netAmount)}`}>
            {formatNetAmountLabel(s.netAmount)}
          </span>
        </div>
        {(s.sidebarSeatMarks?.length || s.featuredYouziNames?.length || s.hasTwang) ? (
          <div className="mt-1 flex flex-wrap items-center gap-1.5">
            {(s.sidebarSeatMarks && s.sidebarSeatMarks.length > 0
              ? s.sidebarSeatMarks
              : [
                  ...(s.featuredYouziNames || []).map((name) => ({ name, side: 'T' as const })),
                  ...(s.hasTwang ? [{ name: 'T王', side: 'T' as const }] : []),
                ]
            ).map((mark) => (
              <span
                key={`${itemKey(s)}-${mark.name}-${mark.side}`}
                className={`max-w-[120px] truncate ${SEAT_MARK_BASE_CLASS} ${getSeatMarkColorClass(mark.side)}`}
                title={`${mark.name}${mark.side}`}
              >
                {mark.name}
                {mark.side}
              </span>
            ))}
          </div>
        ) : null}
      </div>
    );
  };

  return (
    <div className="h-full flex flex-col overflow-hidden bg-[#efe3cf] font-sans text-[#1f1a15]">
      <NavBar onSearchClick={onSearchClick} />
      <SubNavBar
        rightActions={
          <span className="text-[10px] text-gray-500">
            点击个股可跳转复盘页查看详情
          </span>
        }
      />

      <div className="flex min-h-0 flex-1">
        <div className="w-72 shrink-0 border-r border-[#3b2e21] bg-[#f6efdf] flex flex-col">
          <div className="px-3 py-2 border-b border-[#3b2e21] bg-[#f8f2e4]">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-gray-200">龙虎榜分组</span>
              <span className="text-[10px] text-gray-500">{sidebarModeHint}</span>
            </div>
            <div className="mt-2 grid grid-cols-3 gap-1">
              <button
                type="button"
                onClick={() => setSidebarMode('none')}
                className={`rounded border px-1.5 py-1 text-[11px] font-medium transition-colors ${
                  sidebarMode === 'none'
                    ? 'border-[#8e2a1b] bg-[#f3ddd6] text-[#8e2a1b]'
                    : 'border-[#8c7a64] text-gray-400 hover:text-[#8e2a1b] hover:border-[#8e2a1b]'
                }`}
              >
                默认
              </button>
              <button
                type="button"
                onClick={() => setSidebarMode('sector')}
                className={`rounded border px-1.5 py-1 text-[11px] font-medium transition-colors ${
                  sidebarMode === 'sector'
                    ? 'border-[#8e2a1b] bg-[#f3ddd6] text-[#8e2a1b]'
                    : 'border-[#8c7a64] text-gray-400 hover:text-[#8e2a1b] hover:border-[#8e2a1b]'
                }`}
              >
                板块
              </button>
              <button
                type="button"
                onClick={() => setSidebarMode('seat')}
                className={`rounded border px-1.5 py-1 text-[11px] font-medium transition-colors ${
                  sidebarMode === 'seat'
                    ? 'border-[#8e2a1b] bg-[#f3ddd6] text-[#8e2a1b]'
                    : 'border-[#8c7a64] text-gray-400 hover:text-[#8e2a1b] hover:border-[#8e2a1b]'
                }`}
              >
                席位
              </button>
            </div>
          </div>
          <div className="flex-1 overflow-y-auto custom-scrollbar">
            {loading && <div className="px-3 py-4 text-xs text-gray-500">加载中...</div>}
            {!loading && stockList.length === 0 && (
              <div className="px-3 py-4 text-xs text-gray-500">
                {loadError || '暂无龙虎榜数据'}
              </div>
            )}
            {!loading && sidebarMode === 'none' && defaultSortedStocks.map((item) => renderSidebarStockItem(item, 'none'))}
            {!loading && sidebarMode === 'sector' &&
              sectorGroups.map((group) => {
                const expanded = Boolean(expandedSectorNames[group.name]);
                return (
                  <div key={`sector-${group.name}`} className="border-b border-[#eadfcb]">
                    <button
                      type="button"
                      onClick={() => toggleSectorGroup(group.name)}
                      className="w-full px-3 py-2.5 text-left bg-[#f2e6d4] border-b border-[#eadfcb] hover:bg-[#ecdfcc] transition-colors"
                    >
                      <div className="flex items-center justify-between text-xs">
                        <span className="font-bold text-gray-200 truncate" title={group.name}>
                          {expanded ? '▼ ' : '▶ '}
                          {group.name}
                        </span>
                        <span className={`font-mono ${getNetAmountColorClass(group.summary.totalNetAmount)}`}>
                          {formatNetAmountLabel(group.summary.totalNetAmount)}
                        </span>
                      </div>
                      <div className="mt-1 text-[10px] text-gray-500">
                        上榜 {group.summary.stockCount} 只
                      </div>
                      <div className="mt-1 grid grid-cols-2 gap-x-2 gap-y-0.5 text-[10px]">
                        <span className={getNetAmountColorClass(group.summary.institutionNetAmount)}>
                          机构 {formatYiAmount(group.summary.institutionNetAmount)}
                        </span>
                        <span className={getNetAmountColorClass(group.summary.youziNetAmount)}>
                          游资 {formatYiAmount(group.summary.youziNetAmount)}
                        </span>
                        <span className={getNetAmountColorClass(group.summary.retailNetAmount)}>
                          散户 {formatYiAmount(group.summary.retailNetAmount)}
                        </span>
                        <span className={getNetAmountColorClass(group.summary.quantNetAmount)}>
                          量化 {formatYiAmount(group.summary.quantNetAmount)}
                        </span>
                        <span className={getNetAmountColorClass(group.summary.northNetAmount)}>
                          北向 {formatYiAmount(group.summary.northNetAmount)}
                        </span>
                      </div>
                    </button>
                    {expanded ? group.stocks.map((item) => renderSidebarStockItem(item, `sector-${group.name}`)) : null}
                  </div>
                );
              })}
            {!loading && sidebarMode === 'seat' && seatGroups.length === 0 && (
              <div className="px-3 py-4 text-xs text-gray-500">暂无可分组席位数据</div>
            )}
            {!loading && sidebarMode === 'seat' &&
              seatGroups.map((group) => {
                const expanded = Boolean(expandedSeatNames[group.name]);
                return (
                  <div key={`seat-${group.name}`} className="border-b border-[#eadfcb]">
                    <button
                      type="button"
                      onClick={() => toggleSeatGroup(group.name)}
                      className="w-full px-3 py-2.5 text-left bg-[#f2e6d4] border-b border-[#eadfcb] hover:bg-[#ecdfcc] transition-colors"
                    >
                      <div className="flex items-center justify-between text-xs">
                        <span className="font-bold text-gray-200 truncate" title={group.name}>
                          {expanded ? '▼ ' : '▶ '}
                          {group.name}
                        </span>
                        <span className={`font-mono ${getNetAmountColorClass(group.netAmount)}`}>
                          {formatNetAmountLabel(group.netAmount)}
                        </span>
                      </div>
                      <div className="mt-1 text-[10px] text-gray-500">
                        上榜 {group.stockCount} 只
                      </div>
                      <div className="mt-1 grid grid-cols-2 gap-x-2 text-[10px]">
                        <span className="text-red-400">买入 {formatYiAmount(group.buyAmount)}</span>
                        <span className="text-green-400">卖出 {formatYiAmount(group.sellAmount)}</span>
                      </div>
                    </button>
                    {expanded ? group.stocks.map((item) => renderSidebarStockItem(item, `seat-${group.name}`)) : null}
                  </div>
                );
              })}
          </div>
        </div>

        <div className="flex-1 min-w-0 p-4 bg-[#efe3cf] overflow-y-auto custom-scrollbar">
          {selectedStock ? (
            <>
              <div className="mb-4">
                <div className="mb-2 flex items-start justify-between">
                  <div className="flex items-end gap-4">
                    <h2 className="text-2xl font-bold leading-none text-gray-100">{selectedStock.name}</h2>
                    <span className="font-mono text-lg text-yellow-500">{selectedStock.code}</span>
                    <span className="font-mono text-lg font-bold text-red-500">
                      {selectedStock.limitPct > 0 ? '+' : ''}
                      {selectedStock.limitPct}%
                    </span>
                    <span
                      className={`rounded-md border px-2 py-0.5 text-xs ${
                        selectedStock.boardPeriod === 'day3'
                          ? 'border-[#7b4b9a] bg-[#efe5fb] text-[#5f3482]'
                          : 'border-[#3f6f9a] bg-[#e2eef8] text-[#1f527f]'
                      }`}
                    >
                      {selectedStock.boardLabel || (selectedStock.boardPeriod === 'day3' ? '三日榜' : '单日榜')}
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="flex flex-col items-end">
                      <span className="text-[10px] text-gray-500">榜单质量</span>
                      <span className={`text-xl font-mono font-bold ${selectedStock.score >= 90 ? 'text-red-500' : 'text-yellow-500'}`}>
                        {selectedStock.score}
                      </span>
                    </div>
                    <Icons.Award size={24} className={selectedStock.score >= 90 ? 'text-red-500' : 'text-yellow-500'} />
                  </div>
                </div>

                <div className="mb-2 flex gap-2 text-xs">
                  <span className="rounded border border-[#3b2e21] bg-[#eadfcb] px-2 py-1 text-gray-400">
                    上榜原因：<span className="text-gray-200">{selectedStock.reason}</span>
                  </span>
                  <span className="rounded border border-[#3b2e21] bg-[#eadfcb] px-2 py-1 text-gray-400">
                    所属板块：
                    <span className="text-gray-200">
                      {Array.isArray(selectedStock.sectors) && selectedStock.sectors.length > 0
                        ? selectedStock.sectors.join(' / ')
                        : resolvePrimarySector(selectedStock)}
                    </span>
                  </span>
                </div>

                {selectedSectorSummary ? (
                  <div className="mb-3 rounded border border-[#3b2e21] bg-[#f8f2e4] p-2">
                    <div className="flex items-center justify-between text-[11px]">
                      <span className="font-semibold text-gray-200">
                        板块汇总：{selectedSectorSummary.name}
                      </span>
                      <span className={`font-mono ${getNetAmountColorClass(selectedSectorSummary.totalNetAmount)}`}>
                        {formatNetAmountLabel(selectedSectorSummary.totalNetAmount)}
                      </span>
                    </div>
                    <div className="mt-1 grid grid-cols-2 gap-x-3 gap-y-0.5 text-[10px]">
                      <span className={getNetAmountColorClass(selectedSectorSummary.institutionNetAmount)}>
                        机构净额 {formatYiAmount(selectedSectorSummary.institutionNetAmount)}
                      </span>
                      <span className={getNetAmountColorClass(selectedSectorSummary.youziNetAmount)}>
                        游资净额 {formatYiAmount(selectedSectorSummary.youziNetAmount)}
                      </span>
                      <span className={getNetAmountColorClass(selectedSectorSummary.retailNetAmount)}>
                        散户净额 {formatYiAmount(selectedSectorSummary.retailNetAmount)}
                      </span>
                      <span className={getNetAmountColorClass(selectedSectorSummary.quantNetAmount)}>
                        量化净额 {formatYiAmount(selectedSectorSummary.quantNetAmount)}
                      </span>
                      <span className={getNetAmountColorClass(selectedSectorSummary.northNetAmount)}>
                        北向净额 {formatYiAmount(selectedSectorSummary.northNetAmount)}
                      </span>
                    </div>
                  </div>
                ) : null}

                <CalendarFilter
                  selectedDate={activeDate}
                  dates={dateOptions}
                  onDateChange={(date) => setSelectedDate(date === todayStr ? 'today' : date)}
                />
              </div>

              <React.Suspense fallback={<SectionLoading label="席位图表加载中..." className="min-h-[220px]" />}>
                <CapitalChart stock={selectedStock} />
              </React.Suspense>

              <div className="mb-6 grid grid-cols-2 gap-8">
                <SeatTable
                  title="买入前五"
                  type="buy"
                  seats={currentSeats.buySeats}
                  selectedSeatName={selectedSeat?.name ?? null}
                  onSeatClick={setSelectedSeat}
                />
                <SeatTable
                  title="卖出前五"
                  type="sell"
                  seats={currentSeats.sellSeats}
                  selectedSeatName={selectedSeat?.name ?? null}
                  onSeatClick={setSelectedSeat}
                />
              </div>

              <HistoryBacktest
                title={historyInfo.title}
                stats={historyInfo.stats}
                records={historyInfo.records}
                mode={historyInfo.mode}
              />
            </>
          ) : (
            <div className="h-full flex items-center justify-center text-sm text-gray-500">
              {loadError || '该日期暂无龙虎榜数据，请切换日期后重试。'}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default DragonTigerPage;

