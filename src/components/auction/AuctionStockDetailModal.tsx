/*
 * 文件说明：竞价个股详情弹窗组件。
 * 作用：服务于集合竞价模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useEffect, useMemo, useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { buildStockChartUrl } from '../../services/chartService'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { formatMoney } from '../../utils/format'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import type { AuctionSectorRow, AuctionStockRow } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface AuctionStockDetailModalProps {
  stock: AuctionStockRow | null;
  chartDate: string;
  sector: AuctionSectorRow | null;
  sectorHasData: boolean;
  auctionMetricsAvailable: boolean;
  auctionMetricsMessage: string;
  onClose: () => void;
}

const TAG_LABEL_MAP: Record<string, string> = {
  yesterday_limitup: '\u6628\u6da8\u505c',
  yesterday_fried: '\u6628\u70b8\u677f',
  yesterday_broken: '\u6628\u65ad\u677f',
};

function formatPct(value: number): string { // 定义 formatPct 函数，把当前这段处理逻辑封装成可复用入口。
  return `${value >= 0 ? '+' : ''}${value.toFixed(2)}%`; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function formatOptionalPct(value: number, hasData: boolean): string { // 定义 formatOptionalPct 函数，把当前这段处理逻辑封装成可复用入口。
  return hasData ? formatPct(value) : '--'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function formatPoolTags(tags: string[]): string { // 定义 formatPoolTags 函数，把当前这段处理逻辑封装成可复用入口。
  const labels = tags.map((tag) => TAG_LABEL_MAP[tag] || tag).filter(Boolean); // 按当前条件过滤列表，只保留后续界面需要展示的那部分数据。
  return labels.length > 0 ? labels.join(' / ') : '--'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

const AuctionStockDetailModal: React.FC<AuctionStockDetailModalProps> = ({
  stock,
  chartDate,
  sector,
  sectorHasData,
  auctionMetricsAvailable,
  auctionMetricsMessage,
  onClose,
}) => {
  const [minChartFailed, setMinChartFailed] = useState(false); // 声明 minChartFailed 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [dailyChartFailed, setDailyChartFailed] = useState(false); // 声明 dailyChartFailed 状态，用来驱动当前组件对应的界面数据和交互结果。

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    setMinChartFailed(false); // 更新 Min Chart Failed 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setDailyChartFailed(false); // 更新 Daily Chart Failed 对应的组件状态，驱动界面内容或交互反馈同步变化。
  }, [stock?.code, chartDate]);

  const minChartUrl = useMemo(() => { // 缓存 minChartUrl 这份派生结果，避免每次渲染都重复执行相同计算。
    if (!stock?.code || !chartDate) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return ''; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }
    return buildStockChartUrl(stock.code, chartDate, 'min'); // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }, [stock?.code, chartDate]);

  const dailyChartUrl = useMemo(() => { // 缓存 dailyChartUrl 这份派生结果，避免每次渲染都重复执行相同计算。
    if (!stock?.code || !chartDate) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return ''; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }
    return buildStockChartUrl(stock.code, chartDate, 'daily'); // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }, [stock?.code, chartDate]);

  if (!stock) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return null; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }

  const chartFallback = `https://placehold.co/720x420/1e252e/9ca3af?text=${encodeURIComponent(
    `${chartDate} 暂无图像快照`,
  )}`;

  const openToLimitPct =
    stock.limitUpPrice > 0 && stock.openPrice > 0
      ? ((stock.limitUpPrice - stock.openPrice) / stock.limitUpPrice) * 100
      : null;
  const auctionRatioPct =
    stock.liveAmount > 0 && stock.auctionAmount > 0
      ? (stock.auctionAmount / stock.liveAmount) * 100
      : null;

  const renderTimePoint = (label: string, pct: number) => (
    <div className="flex items-center justify-between text-xs">
      <span className="text-gray-500">{label}</span>
      {auctionMetricsAvailable ? (
        <div className={`font-mono ${pct >= 0 ? 'text-red-500' : 'text-green-500'}`}>
          {formatPct(pct)}
        </div>
      ) : (
        <div className="font-mono text-gray-400">--</div>
      )}
    </div>
  );

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm animate-fade-in"
      onClick={onClose}
    >
      <div
        className="flex h-[88vh] w-[1260px] max-w-[97vw] flex-col overflow-hidden rounded-lg border border-[#3b2e21] bg-[#f8f2e4] shadow-2xl animate-fade-in-up"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-[#3b2e21] bg-[#f6efdf] px-5 py-3">
          <div className="flex min-w-0 items-center gap-3">
            <div className="truncate text-lg font-bold text-gray-900">{stock.name}</div>
            <span className="rounded border border-[#3b2e21] bg-[#f1e7d4] px-1.5 py-0.5 font-mono text-[10px] text-gray-600">
              {stock.code}
            </span>
            {stock.signal ? (
              <span className="rounded border border-[#8e2a1b] bg-[#fff1ee] px-1.5 py-0.5 text-[10px] text-[#8e2a1b]">
                {stock.signal}
              </span>
            ) : null}
          </div>
          <button
            onClick={onClose}
            className="rounded p-1.5 text-gray-500 transition-colors hover:bg-[#eadfcb] hover:text-gray-900"
          >
            <Icons.X size={18} />
          </button>
        </div>

        <div className="flex min-h-0 flex-1">
          <div className="custom-scrollbar w-[390px] shrink-0 overflow-y-auto border-r border-[#3b2e21] bg-[#f6efdf] p-4">
            <div className="mb-3 grid grid-cols-2 gap-2">
              <div className="rounded border border-[#d9ccb5] bg-[#f8f2e4] p-2">
                <div className="text-[10px] text-gray-500">竞价价 / 昨收</div>
                <div className="font-mono text-sm text-gray-800">
                  {stock.openPrice > 0 ? stock.openPrice.toFixed(2) : '--'} /{' '}
                  {stock.previousClose > 0 ? stock.previousClose.toFixed(2) : '--'}
                </div>
              </div>
              <div className="rounded border border-[#d9ccb5] bg-[#f8f2e4] p-2">
                <div className="text-[10px] text-gray-500">竞价涨幅</div>
                <div className={`font-mono text-sm ${stock.openPct >= 0 ? 'text-red-500' : 'text-green-500'}`}>
                  {formatPct(stock.openPct)}
                </div>
              </div>
              <div className="rounded border border-[#d9ccb5] bg-[#f8f2e4] p-2">
                <div className="text-[10px] text-gray-500">竞价额 / 当日成交</div>
                <div className="font-mono text-sm text-blue-500">
                  {auctionMetricsAvailable && stock.auctionAmount > 0 ? formatMoney(stock.auctionAmount) : '--'} /{' '}
                  {stock.liveAmount > 0 ? formatMoney(stock.liveAmount) : '--'}
                </div>
              </div>
              <div className="rounded border border-[#d9ccb5] bg-[#f8f2e4] p-2">
                <div className="text-[10px] text-gray-500">距涨停</div>
                <div className="font-mono text-sm text-yellow-700">
                  {openToLimitPct === null ? '--' : `${openToLimitPct.toFixed(2)}%`}
                </div>
              </div>
            </div>

            <div className="space-y-2 rounded border border-[#3b2e21] bg-[#f8f2e4] p-3 text-xs">
              <div className="flex justify-between">
                <span className="text-gray-500">候选来源</span>
                <span className="text-gray-800">{formatPoolTags(stock.poolTags)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">板块竞价幅度</span>
                <span className="font-mono text-blue-500">
                  {formatOptionalPct(stock.sectorAuctionPct || 0, sectorHasData)}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">昨日连板</span>
                <span className="font-mono text-gray-800">
                  {stock.yesterdayBoard || '--'} 板
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">竞价时间</span>
                <span className="font-mono text-gray-800">{stock.auctionTime || '--'}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">竞价占比</span>
                <span className="font-mono text-gray-800">
                  {auctionRatioPct === null ? '--' : `${auctionRatioPct.toFixed(2)}%`}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">板块均开</span>
                <span className="font-mono text-gray-800">
                  {sector ? formatOptionalPct(sector.avgOpenPct, sectorHasData) : '--'}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">板块竞价涨停</span>
                <span className="font-mono text-gray-800">
                  {sector ? `${sector.limitOpenCount}/${sector.stockCount}` : '--'}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">盘中触板</span>
                <span className={`font-mono ${stock.hitLimitUp ? 'text-red-500' : 'text-gray-500'}`}>
                  {stock.hitLimitUp ? '是' : '否'}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">竞价涨停</span>
                <span className={`font-mono ${stock.auctionAtLimit ? 'text-red-500' : 'text-gray-500'}`}>
                  {stock.auctionAtLimit ? '是' : '否'}
                </span>
              </div>
            </div>

            <div className="mt-3 space-y-2 rounded border border-[#3b2e21] bg-[#f8f2e4] p-3">
              <div className="text-[11px] text-gray-500">集合竞价时点（涨幅 / 估算封单额）</div>
              {!auctionMetricsAvailable && auctionMetricsMessage ? (
                <div className="rounded border border-amber-300 bg-amber-50 px-2 py-1 text-[10px] text-amber-700">
                  {auctionMetricsMessage}
                </div>
              ) : null}
              {renderTimePoint('09:15', stock.pct0915)}
              {renderTimePoint('09:20', stock.pct0920)}
              {renderTimePoint('09:25', stock.pct0925)}
              <div className="border-t border-[#eadfcb] pt-1 text-[10px] text-gray-500">
                封单额为公开竞价数据下的估算值，仅在该时点触及涨停时显示。
              </div>
            </div>

            {stock.reason ? (
              <div className="mt-3 border-t border-[#3b2e21] pt-3 text-xs leading-relaxed text-gray-700">
                <span className="mr-2 font-bold text-yellow-700">[昨日涨停原因]</span>
                {stock.reason}
              </div>
            ) : null}
          </div>

          <div className="grid min-h-0 flex-1 grid-rows-2 gap-3 overflow-hidden bg-[#efe3cf] p-3">
            <div className="relative min-h-0 overflow-hidden rounded border border-[#3b2e21] bg-[#f1e7d4]">
              <img
                src={minChartFailed ? chartFallback : minChartUrl}
                className="h-full w-full object-contain"
                alt="交易日分时图"
                referrerPolicy="no-referrer"
                onError={(event) => {
                  const target = event.target as HTMLImageElement; // 声明 target 变量，保存后续逻辑反复要使用的中间结果。
                  target.onerror = null;
                  setMinChartFailed(true); // 更新 Min Chart Failed 对应的组件状态，驱动界面内容或交互反馈同步变化。
                  target.src = chartFallback;
                }}
              />
              <span className="absolute left-2 top-2 rounded bg-black/55 px-1.5 text-[10px] text-gray-100 backdrop-blur-sm">
                {`交易日分时（${chartDate}）`}
              </span>
            </div>
            <div className="relative min-h-0 overflow-hidden rounded border border-[#3b2e21] bg-[#f1e7d4]">
              <img
                src={dailyChartFailed ? chartFallback : dailyChartUrl}
                className="h-full w-full object-contain"
                alt="交易日日线图"
                referrerPolicy="no-referrer"
                onError={(event) => {
                  const target = event.target as HTMLImageElement; // 声明 target 变量，保存后续逻辑反复要使用的中间结果。
                  target.onerror = null;
                  setDailyChartFailed(true); // 更新 Daily Chart Failed 对应的组件状态，驱动界面内容或交互反馈同步变化。
                  target.src = chartFallback;
                }}
              />
              <span className="absolute left-2 top-2 rounded bg-black/55 px-1.5 text-[10px] text-gray-100 backdrop-blur-sm">
                {`交易日日线（${chartDate}）`}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AuctionStockDetailModal;
