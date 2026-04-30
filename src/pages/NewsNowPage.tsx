/*
 * 文件说明：NewsNow 快讯页面容器页面。
 * 作用：负责组装页面级组件、请求数据并承接导航进入后的主要业务视图。
 */

import React, { useEffect, useMemo, useRef, useState } from 'react'; // 引入页面状态、引用和副作用能力。
import NavBar from '../components/common/NavBar'; // 顶部导航。
import { Icons } from '../components/common/Icons'; // 快讯卡片与操作按钮图标。
import {
  fetchNewsNowFeed,
  fetchNewsNowSources,
  pickDefaultCardSourceIds,
  type NewsNowColumn,
  type NewsNowFeed,
  type NewsNowFeedItem,
  type NewsNowSource,
} from '../services/newsNowService';
import { ApiClientError } from '../services/apiClient'; // 识别接口异常类型，区分提示文案。

const MODE_TABS: { key: NewsNowColumn; label: string }[] = [ // NewsNow 页面顶部栏目切换。
  { key: 'world', label: '更多' },
  { key: 'finance', label: '关注' },
  { key: 'china', label: '最热' },
  { key: 'tech', label: '实时' },
];

const CARD_LIMIT = 3; // 每屏同时展示的来源卡片数。
const FEED_LIMIT = 10; // 每个来源抓取的条目数量上限。
const MIN_POLL_INTERVAL_MS = 30_000; // 页面可见时的最短轮询间隔。
const DEFAULT_POLL_INTERVAL_MS = 120_000; // 常规自动刷新间隔。
const NEW_ITEM_ANIMATION_WINDOW_MS = 4_000; // 新消息高亮动画持续时间。

const CARD_TONES = [ // 卡片轮换使用的三套视觉配色。
  {
    shell: 'bg-[#f8f2e4] border-[#3b2e21]',
    badge: 'bg-[#eadfcb] text-[#6b5a47] border-[#8c7a64]',
    avatar: 'bg-[#efe3cf] text-[#8e2a1b] border-[#8c7a64]',
    panel: 'from-[#f8f2e4] via-[#f4ead8] to-[#efe3cf]',
  },
  {
    shell: 'bg-[#f4ead8] border-[#5a4733]',
    badge: 'bg-[#e5d6bf] text-[#6b5a47] border-[#8c7a64]',
    avatar: 'bg-[#eadfcb] text-[#8e2a1b] border-[#8c7a64]',
    panel: 'from-[#f4ead8] via-[#efe3cf] to-[#e7d8bf]',
  },
  {
    shell: 'bg-[#f6efdf] border-[#4b3a2a]',
    badge: 'bg-[#efe3cf] text-[#6b5a47] border-[#8c7a64]',
    avatar: 'bg-[#f2e7d4] text-[#8e2a1b] border-[#8c7a64]',
    panel: 'from-[#f6efdf] via-[#f0e4cf] to-[#e8dbc3]',
  },
] as const;

function parseToDate(value: number | string | null | undefined): Date | null { // 兼容时间戳和字符串两类时间格式。
  if (value === null || value === undefined || value === '') {
    return null;
  }
  if (typeof value === 'number' && Number.isFinite(value)) {
    const normalized = value > 0 && value < 100_000_000_000 ? value * 1000 : value;
    return new Date(normalized);
  }
  const n = Number(value);
  if (!Number.isNaN(n) && n > 0) {
    const normalized = n < 100_000_000_000 ? n * 1000 : n;
    return new Date(normalized);
  }
  const d = new Date(String(value));
  if (Number.isNaN(d.getTime())) {
    return null;
  }
  return d;
}

function formatDateTime(value: number | string | null | undefined): string {
  const d = parseToDate(value);
  if (!d) {
    return '--';
  }
  return d.toLocaleString('zh-CN', { hour12: false });
}

function formatRelativeTime(value: number | string | null | undefined): string {
  const d = parseToDate(value);
  if (!d) {
    return '刚刚更新';
  }
  const diffMs = Date.now() - d.getTime();
  if (diffMs < 60_000) {
    return '刚刚更新';
  }
  const minutes = Math.max(1, Math.round(diffMs / 60_000));
  if (minutes < 60) {
    return `${minutes} 分钟前更新`;
  }
  const hours = Math.round(minutes / 60);
  return `${hours} 小时前更新`;
}

function parsePctFromText(text: string): number | null {
  const match = text.match(/([+-]?\d+(?:\.\d+)?)\s*%/);
  if (!match) {
    return null;
  }
  const value = Number(match[1]);
  return Number.isFinite(value) ? value : null;
}

function formatPct(value: number): string {
  return `${value > 0 ? '+' : ''}${value.toFixed(2)}%`;
}

function getItemMeta(
  item: NewsNowFeedItem,
  source: NewsNowSource,
  fallbackUpdatedTime: number | string | null | undefined,
): { text: string; className?: string } {
  if (source.id === 'xueqiu-hotstock') {
    const info = String(item.extraInfo || '').trim();
    const pct = parsePctFromText(info);
    if (pct !== null) {
      const marketMatch = info.match(/\b([A-Z]{2,8})$/);
      const market = marketMatch ? ` · ${marketMatch[1]}` : '';
      return {
        text: `涨跌幅 ${formatPct(pct)}${market}`,
        className: pct > 0 ? 'text-[#bf3a20]' : pct < 0 ? 'text-[#2f7a57]' : 'text-[#6b5a47]',
      };
    }
    if (info) {
      return { text: `涨跌幅 ${info}`, className: 'text-[#6b5a47]' };
    }
  }

  const timeText = formatDateTime(item.pubDate ?? fallbackUpdatedTime ?? null);
  return { text: timeText, className: 'text-[#6b5a47]' };
}

function sourceSubtitle(source: NewsNowSource): string {
  if (source.column === 'finance') return '实时快讯';
  if (source.column === 'china') return '热点追踪';
  if (source.column === 'tech') return '科技更新';
  if (source.column === 'world') return '国际资讯';
  return '快讯流';
}

type SourceCardProps = {
  source: NewsNowSource;
  feed: NewsNowFeed | null;
  toneIndex: number;
  loading: boolean;
  newItemIds: string[];
  onRefresh: () => void;
  availableSources: NewsNowSource[];
  onChangeSource: (sourceId: string) => void;
};

const SourceCard: React.FC<SourceCardProps> = ({ // 单个资讯来源卡片，负责展示条目和来源切换菜单。
  source,
  feed,
  toneIndex,
  loading,
  newItemIds,
  onRefresh,
  availableSources,
  onChangeSource,
}) => {
  const tone = CARD_TONES[toneIndex % CARD_TONES.length];
  const items = feed?.items || [];
  const newItemSet = useMemo(() => new Set(newItemIds), [newItemIds]);
  const [menuOpen, setMenuOpen] = useState(false); // 来源切换菜单开关。
  const menuRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!menuOpen) {
      return;
    }
    const onDocMouseDown = (event: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setMenuOpen(false);
      }
    };
    document.addEventListener('mousedown', onDocMouseDown);
    return () => {
      document.removeEventListener('mousedown', onDocMouseDown);
    };
  }, [menuOpen]);

  return (
    <section className={`ink-panel rounded-xl border p-4 md:p-5 text-[#1f1a15] ${tone.shell}`}>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex items-center gap-3">
          <div
            className={`h-10 w-10 shrink-0 rounded-full border flex items-center justify-center text-[13px] font-bold ${tone.avatar}`}
          >
            {source.name.slice(0, 2)}
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <h3 className="truncate text-[22px] leading-[1.05] md:text-[26px] font-semibold tracking-tight text-[#1f1a15]">
                {source.name}
              </h3>
              <span className={`rounded-md border px-2 py-0.5 text-[10px] ${tone.badge}`}>
                {sourceSubtitle(source)}
              </span>
            </div>
            <p className="mt-1 text-[12px] text-[#6b5a47]">
              {formatRelativeTime(feed?.updatedTime ?? null)}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-1.5 text-[#8e2a1b]">
          <button
            onClick={onRefresh}
            className="rounded-md p-1.5 hover:bg-[#eadfcb] transition-colors"
            title="刷新来源"
          >
            <Icons.RotateCcw size={14} />
          </button>
          <button className="rounded-md p-1.5 hover:bg-[#eadfcb] transition-colors" title="收藏">
            ★
          </button>
          <div className="relative" ref={menuRef}>
            <button
              onClick={() => setMenuOpen((value) => !value)}
              className="rounded-md p-1.5 hover:bg-[#eadfcb] transition-colors"
              title="切换来源"
            >
              ⋮
            </button>
            {menuOpen && (
              <div className="absolute right-0 top-full z-30 mt-1 w-56 rounded-xl border border-[#8c7a64] bg-[#f8f2e4] p-1.5 shadow-[0_16px_30px_rgba(61,44,27,0.24)] backdrop-blur">
                <div className="px-2 py-1 text-[11px] text-[#6b5a47]">
                  选择此卡片新闻源
                </div>
                <div className="max-h-72 overflow-y-auto custom-scrollbar">
                  {availableSources.map((item) => {
                    const active = item.id === source.id;
                    return (
                      <button
                        key={`${source.id}-pick-${item.id}`}
                        onClick={() => {
                          onChangeSource(item.id);
                          setMenuOpen(false);
                        }}
                        className={`flex w-full items-center justify-between rounded-lg px-2 py-1.5 text-left text-[12px] transition-colors ${
                          active
                            ? 'bg-[#eadfcb] text-[#8e2a1b]'
                            : 'text-[#3f3022] hover:bg-[#f1e7d4] hover:text-[#b72914]'
                        }`}
                      >
                        <span className="truncate pr-2">{item.name}</span>
                        {active && <span className="text-[10px] text-[#b72914]">当前</span>}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      <div
        className={`mt-4 rounded-xl border border-[#8c7a64] bg-gradient-to-br ${tone.panel} p-3 md:p-4 min-h-[320px] max-h-[560px] overflow-y-auto custom-scrollbar`}
      >
        {loading ? (
          <div className="h-full min-h-[240px] flex items-center justify-center text-[13px] text-[#6b5a47]">
            正在同步快讯...
          </div>
        ) : items.length === 0 ? (
          <div className="h-full min-h-[240px] flex items-center justify-center text-[13px] text-[#6b5a47]">
            当前来源暂无内容
          </div>
        ) : (
          <ol className="space-y-2.5">
            {items.map((item, index) => {
              const meta = getItemMeta(item, source, feed?.updatedTime ?? null);
              const isNew = newItemSet.has(item.id);
              return (
                <li
                  key={`${source.id}-${item.id}-${index}`}
                  className={`border-l border-[#b79e80] pl-3 transition-all duration-500 ${
                    isNew ? 'animate-newsnow-item-enter rounded-r-md bg-[#f3e4cf] py-1 pr-2' : ''
                  }`}
                >
                  <div className="flex items-start gap-2">
                    <span className="mt-0.5 h-5 min-w-5 rounded-md bg-[#eadfcb] px-1.5 text-center text-[11px] font-semibold leading-5 text-[#6b5a47]">
                      {index + 1}
                    </span>
                    <a
                      href={item.url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-[16px] leading-[1.45] text-[#1f1a15] hover:text-[#b72914] transition-colors"
                    >
                      {item.title}
                    </a>
                  </div>
                  <div className={`mt-1 pl-7 text-[12px] ${meta.className || 'text-[#6b5a47]'}`}>
                    {meta.text}
                  </div>
                </li>
              );
            })}
          </ol>
        )}
      </div>
    </section>
  );
};

const NewsNowPage: React.FC<{ onSearchClick?: () => void }> = ({ onSearchClick }) => {
  const [column, setColumn] = useState<NewsNowColumn>('finance'); // 当前选中的资讯栏目。
  const [sources, setSources] = useState<NewsNowSource[]>([]); // 当前栏目下所有可选来源。
  const [cardSources, setCardSources] = useState<NewsNowSource[]>([]); // 当前页面三张卡片实际绑定的来源。
  const [feedBySource, setFeedBySource] = useState<Record<string, NewsNowFeed>>({}); // 按来源 ID 缓存的快讯数据。
  const [loadingSources, setLoadingSources] = useState(false); // 来源列表加载状态。
  const [loadingFeedIds, setLoadingFeedIds] = useState<string[]>([]); // 正在刷新的来源 ID 集合。
  const [newItemIdsBySource, setNewItemIdsBySource] = useState<Record<string, string[]>>({}); // 每个来源最近新出现条目的高亮 ID 集合。
  const [error, setError] = useState(''); // 页面级错误提示。
  const [refreshTick, setRefreshTick] = useState(0); // 手动刷新触发器。
  const [pollTick, setPollTick] = useState(0); // 自动轮询触发器。
  const [isDocumentVisible, setIsDocumentVisible] = useState(
    () => (typeof document === 'undefined' ? true : document.visibilityState === 'visible'),
  ); // 记录页面是否处于可见状态，避免后台标签无意义轮询。
  const clearNewItemTimerRef = useRef<number | null>(null); // 控制新消息高亮自动清除的计时器。
  const batchRequestSeqRef = useRef(0); // 防止批量请求结果被旧响应覆盖。
  const singleFeedAbortRef = useRef<Record<string, AbortController>>({}); // 按来源保存请求取消控制器。

  const sourceCards = useMemo(() => cardSources.slice(0, CARD_LIMIT), [cardSources]); // 当前真正渲染的来源卡片。
  const cardIndexBySource = useMemo(() => {
    const map = new Map<string, number>();
    sourceCards.forEach((item, index) => {
      map.set(item.id, index);
    });
    return map;
  }, [sourceCards]);

  const pollIntervalMs = useMemo(() => {
    const intervals = sourceCards
      .map((item) => Number(item.interval))
      .filter((value) => Number.isFinite(value) && value >= MIN_POLL_INTERVAL_MS);
    if (intervals.length === 0) {
      return DEFAULT_POLL_INTERVAL_MS;
    }
    return Math.max(MIN_POLL_INTERVAL_MS, Math.min(...intervals));
  }, [sourceCards]);

  const setSourceLoading = (sourceId: string, value: boolean) => {
    setLoadingFeedIds((prev) => {
      if (value) {
        if (prev.includes(sourceId)) {
          return prev;
        }
        return [...prev, sourceId];
      }
      return prev.filter((id) => id !== sourceId);
    });
  };

  const loadSingleFeed = async (sourceId: string) => { // 拉取单个来源的最新快讯并更新高亮项。
    singleFeedAbortRef.current[sourceId]?.abort();
    const controller = new AbortController();
    singleFeedAbortRef.current[sourceId] = controller;
    setSourceLoading(sourceId, true);
    try {
      const data = await fetchNewsNowFeed(sourceId, FEED_LIMIT, {
        force: true,
        signal: controller.signal,
      });
      if (singleFeedAbortRef.current[sourceId] !== controller) {
        return;
      }
      setFeedBySource((prev) => ({ ...prev, [sourceId]: data }));
    } catch (err) {
      if (controller.signal.aborted) {
        return;
      }
      if (err instanceof ApiClientError) {
        setError(err.message);
      } else {
        setError('部分快讯加载失败，请稍后重试。');
      }
    } finally {
      if (singleFeedAbortRef.current[sourceId] === controller) {
        delete singleFeedAbortRef.current[sourceId];
        setSourceLoading(sourceId, false);
      }
    }
  };

  const handleChangeCardSource = (cardIndex: number, sourceId: string) => {
    const target = sources.find((item) => item.id === sourceId);
    if (!target) {
      return;
    }
    setCardSources((prev) => {
      const next = [...prev];
      next[cardIndex] = target;
      return next.slice(0, CARD_LIMIT);
    });
    void loadSingleFeed(sourceId);
  };

  useEffect(() => {
    let cancelled = false;
    const loadSources = async () => {
      setLoadingSources(true);
      setError('');
      try {
        const rows = await fetchNewsNowSources(column);
        if (cancelled) {
          return;
        }
        setSources(rows);
      } catch (err) {
        if (cancelled) {
          return;
        }
        if (err instanceof ApiClientError) {
          setError(err.message);
        } else {
          setError('来源列表加载失败，请稍后重试。');
        }
        setSources([]);
      } finally {
        if (!cancelled) {
          setLoadingSources(false);
        }
      }
    };

    void loadSources();
    return () => {
      cancelled = true;
    };
  }, [column]);

  useEffect(() => {
    if (sources.length === 0) {
      setCardSources([]);
      return;
    }
    setCardSources((prev) => {
      const sourceMap = new Map(sources.map((item) => [item.id, item] as const));
      const defaultIds = pickDefaultCardSourceIds(sources, CARD_LIMIT);
      const next: NewsNowSource[] = [];
      const used = new Set<string>();

      for (let i = 0; i < CARD_LIMIT; i += 1) {
        const prevId = prev[i]?.id;
        if (prevId && sourceMap.has(prevId) && !used.has(prevId)) {
          next.push(sourceMap.get(prevId)!);
          used.add(prevId);
          continue;
        }
        const defaultId = defaultIds[i];
        if (defaultId && sourceMap.has(defaultId) && !used.has(defaultId)) {
          next.push(sourceMap.get(defaultId)!);
          used.add(defaultId);
        }
      }

      if (next.length < CARD_LIMIT) {
        for (const item of sources) {
          if (used.has(item.id)) {
            continue;
          }
          next.push(item);
          used.add(item.id);
          if (next.length >= CARD_LIMIT) {
            break;
          }
        }
      }

      return next;
    });
  }, [sources]);

  useEffect(() => {
    const handleVisibilityChange = () => {
      const visible = document.visibilityState === 'visible';
      setIsDocumentVisible(visible);
      if (visible) {
        setPollTick((value) => value + 1);
      }
    };
    document.addEventListener('visibilitychange', handleVisibilityChange);
    return () => {
      document.removeEventListener('visibilitychange', handleVisibilityChange);
    };
  }, []);

  useEffect(() => {
    if (sourceCards.length === 0) {
      return;
    }
    if (!isDocumentVisible) {
      return;
    }
    const timer = window.setInterval(() => {
      setPollTick((value) => value + 1);
    }, pollIntervalMs);
    return () => {
      window.clearInterval(timer);
    };
  }, [isDocumentVisible, pollIntervalMs, sourceCards.length]);

  useEffect(() => {
    return () => {
      if (clearNewItemTimerRef.current !== null) {
        window.clearTimeout(clearNewItemTimerRef.current);
      }
      Object.values(singleFeedAbortRef.current).forEach((controller) => controller.abort());
      singleFeedAbortRef.current = {};
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    const requestSeq = batchRequestSeqRef.current + 1;
    batchRequestSeqRef.current = requestSeq;
    const controller = new AbortController();
    const loadFeeds = async () => {
      const ids = sourceCards.map((item) => item.id);
      if (ids.length === 0) {
        setFeedBySource({});
        setLoadingFeedIds([]);
        return;
      }

      setError('');
      const mode: 'initial' | 'manual' | 'poll' =
        refreshTick > 0 ? 'manual' : pollTick > 0 ? 'poll' : 'initial';
      const showLoading = mode !== 'poll';
      if (showLoading) {
        setLoadingFeedIds(ids);
      }
      const forceFetch = mode !== 'initial';
      const preferCache = mode === 'initial';
      const results = await Promise.allSettled(
        ids.map((sourceId) =>
          fetchNewsNowFeed(sourceId, FEED_LIMIT, {
            force: forceFetch,
            preferCache,
            signal: controller.signal,
          }),
        ),
      );

      if (cancelled || batchRequestSeqRef.current !== requestSeq || controller.signal.aborted) {
        if (showLoading) {
          setLoadingFeedIds([]);
        }
        return;
      }

      let hasError = false;
      const insertedBySource: Record<string, string[]> = {};
      setFeedBySource((prev) => {
        const next: Record<string, NewsNowFeed> = {};
        results.forEach((result, index) => {
          const sourceId = ids[index];
          if (result.status === 'fulfilled') {
            const previousIds = new Set((prev[sourceId]?.items || []).map((item) => item.id));
            const insertedIds = result.value.items
              .map((item) => item.id)
              .filter((itemId) => !previousIds.has(itemId));
            if (insertedIds.length > 0 && mode !== 'initial') {
              insertedBySource[sourceId] = insertedIds;
            }
            next[sourceId] = result.value;
          } else if (prev[sourceId]) {
            next[sourceId] = prev[sourceId];
            hasError = true;
          } else {
            hasError = true;
          }
        });
        return next;
      });
      if (showLoading) {
        setLoadingFeedIds([]);
      }

      if (hasError) {
        setError('部分快讯加载失败，请稍后刷新重试。');
      }

      if (Object.keys(insertedBySource).length > 0) {
        setNewItemIdsBySource((prev) => ({ ...prev, ...insertedBySource }));
        if (clearNewItemTimerRef.current !== null) {
          window.clearTimeout(clearNewItemTimerRef.current);
        }
        clearNewItemTimerRef.current = window.setTimeout(() => {
          setNewItemIdsBySource({});
          clearNewItemTimerRef.current = null;
        }, NEW_ITEM_ANIMATION_WINDOW_MS);
      }

    };

    void loadFeeds();
    return () => {
      cancelled = true;
      controller.abort();
      setLoadingFeedIds([]);
    };
  }, [pollTick, sourceCards, refreshTick]);

  return (
    <div className="app-page">
      <NavBar onSearchClick={onSearchClick} />

      <div className="flex-1 overflow-y-auto custom-scrollbar px-4 py-4 md:px-6 md:py-6">
        <div className="mx-auto w-full max-w-[1760px] space-y-4">
          <section className="ink-panel rounded-2xl border border-[#3b2e21] bg-[#f8f2e4] p-4 md:p-6">
            <div className="flex flex-col gap-4 xl:flex-row xl:items-end xl:justify-between">
              <div className="min-w-0">
                <p className="text-[11px] uppercase tracking-[0.18em] text-[#8e2a1b]">NewsNow Signal Desk</p>
                <h2 className="mt-1 text-[26px] leading-[1.1] md:text-[34px] font-semibold text-[#1f1a15]">
                  NewsNow 快讯中枢
                </h2>
                <p className="mt-1 text-[12px] md:text-[13px] text-[#6b5a47]">
                  多源并行监控，支持快速换源、增量高亮与自动轮询，阅读路径按“重要度优先”。
                </p>
              </div>

              <div className="flex items-center gap-2 text-[#8e2a1b]">
                <button
                  onClick={() => setRefreshTick((value) => value + 1)}
                  className="rounded-md border border-[#8c7a64] bg-[#efe3cf] p-2 hover:bg-[#eadfcb] transition-colors"
                  title="刷新全部"
                >
                  <Icons.RotateCcw size={16} />
                </button>
                <button
                  onClick={onSearchClick}
                  className="rounded-md border border-[#8c7a64] bg-[#efe3cf] p-2 hover:bg-[#eadfcb] transition-colors"
                  title="搜索"
                >
                  <Icons.Search size={16} />
                </button>
              </div>
            </div>

            <div className="mt-4 inline-flex rounded-full border border-[#8c7a64] bg-[#f6efdf] p-1">
              {MODE_TABS.map((tab) => {
                const active = tab.key === column;
                return (
                  <button
                    key={tab.key}
                    onClick={() => setColumn(tab.key)}
                    className={`rounded-full px-4 py-1.5 text-[13px] transition-colors ${
                      active
                        ? 'bg-[#b72914] text-[#fff4e8] font-semibold'
                        : 'text-[#6b5a47] hover:text-[#b72914]'
                    }`}
                  >
                    {tab.label}
                  </button>
                );
              })}
            </div>

            <div className="mt-4 grid grid-cols-2 gap-2 md:grid-cols-4">
              <div className="ink-panel-soft px-3 py-2 text-[12px] text-[#6b5a47]">来源总数：{sources.length}</div>
              <div className="ink-panel-soft px-3 py-2 text-[12px] text-[#6b5a47]">当前展示：{sourceCards.length}</div>
              <div className="ink-panel-soft px-3 py-2 text-[12px] text-[#6b5a47]">
                {loadingFeedIds.length > 0
                  ? `同步中 ${loadingFeedIds.length} 个来源`
                  : isDocumentVisible
                    ? `自动轮询 ${Math.round(pollIntervalMs / 1000)} 秒`
                    : '页面隐藏时暂停轮询'}
              </div>
              <div className="ink-panel-soft px-3 py-2 text-[12px] text-[#6b5a47]">
                {loadingSources ? '正在拉取来源...' : '已就绪'}
              </div>
            </div>

            {error && (
              <div className="mt-4 rounded-lg border border-[#b35a4f] bg-[#f2d9d4] px-3 py-2 text-[12px] text-[#8e2a1b]">
                {error}
              </div>
            )}
          </section>

          <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
            <div className="xl:col-span-9">
              <div className="grid grid-cols-1 gap-4 2xl:grid-cols-2">
                {sourceCards.map((source, index) => (
                  <SourceCard
                    key={`${index}-${source.id}`}
                    source={source}
                    feed={feedBySource[source.id] || null}
                    toneIndex={index}
                    loading={loadingFeedIds.includes(source.id)}
                    newItemIds={newItemIdsBySource[source.id] || []}
                    onRefresh={() => void loadSingleFeed(source.id)}
                    availableSources={sources}
                    onChangeSource={(sourceId) => handleChangeCardSource(index, sourceId)}
                  />
                ))}
              </div>

              {!loadingSources && sourceCards.length === 0 && (
                <div className="mt-4 rounded-xl border border-[#8c7a64] bg-[#f4ead8] p-8 text-center text-[13px] text-[#6b5a47]">
                  当前分类暂无可展示来源
                </div>
              )}
            </div>

            <aside className="xl:col-span-3">
              <section className="ink-panel-soft sticky top-4 p-3 md:p-4">
                <div className="mb-3 flex items-center justify-between gap-2">
                  <h3 className="text-[15px] font-semibold text-[#1f1a15]">来源目录</h3>
                  <span className="text-[11px] text-[#6b5a47]">点选可替换卡片</span>
                </div>

                <div className="max-h-[620px] overflow-y-auto custom-scrollbar space-y-1.5 pr-1">
                  {sources.map((item) => {
                    const inCardIndex = cardIndexBySource.get(item.id);
                    const cardLabel = inCardIndex !== undefined ? `卡${inCardIndex + 1}` : '置顶';
                    return (
                      <button
                        key={`source-directory-${item.id}`}
                        onClick={() => handleChangeCardSource(inCardIndex ?? 0, item.id)}
                        className={`flex w-full items-center justify-between rounded-lg border px-2.5 py-2 text-left text-[12px] transition-colors ${
                          inCardIndex !== undefined
                            ? 'border-[#b35a4f] bg-[#f3e1dc] text-[#8e2a1b]'
                            : 'border-[#8c7a64] bg-[#f8f2e4] text-[#3f3022] hover:bg-[#f1e7d4] hover:text-[#b72914]'
                        }`}
                      >
                        <span className="truncate pr-2">{item.name}</span>
                        <span className="text-[10px]">{cardLabel}</span>
                      </button>
                    );
                  })}
                </div>

                <div className="mt-3 rounded-lg border border-[#8c7a64] bg-[#f8f2e4] px-2.5 py-2 text-[11px] leading-relaxed text-[#6b5a47]">
                  建议把“高频源”固定在卡1，卡2/卡3放主题源，这样读屏路径最短。
                </div>
              </section>
            </aside>
          </div>
        </div>
      </div>
    </div>
  );
};

export default NewsNowPage;
