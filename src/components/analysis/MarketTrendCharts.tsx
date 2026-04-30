/*
 * 文件说明：市场趋势图表组件。
 * 作用：服务于深度分析模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useEffect, useMemo, useRef, useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import * as echarts from 'echarts/core'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { BarChart, LineChart } from 'echarts/charts'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import {
  AxisPointerComponent,
  GridComponent,
  LegendComponent,
  TooltipComponent,
} from 'echarts/components';
import { CanvasRenderer } from 'echarts/renderers'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import DashboardCard from '../common/DashboardCard'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import SectionLoading from '../common/SectionLoading'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import {
  fetchMarketTrendHistory,
  type MarketTrendHistoryItem,
} from '../../services/analysisService';
import { useTimeMachine } from '../../context/TimeMachineContext'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

echarts.use([
  BarChart,
  LineChart,
  GridComponent,
  TooltipComponent,
  LegendComponent,
  AxisPointerComponent,
  CanvasRenderer,
]);

type ChartKey = 'synergy' | 'composite' | 'limitHeight' | 'limitCompare';

const RANGE_OPTIONS = [10, 20, 30] as const; // 声明 RANGE OPTIONS 变量，保存后续逻辑反复要使用的中间结果。

const COLORS = {
  sentiment: '#b72914',
  activity: '#2563eb',
  volume: 'rgba(36, 99, 235, 0.18)',
  limitUp: '#dc2626',
  limitDown: '#059669',
  height: '#d97706',
  grid: '#d7c7ac',
  axis: '#7c6f64',
};

const SHARED_GRID = {
  left: '6%',
  right: '4%',
  containLabel: true,
};

function clamp(value: number, low = 0, high = 100): number { // 定义 clamp 函数，把当前这段处理逻辑封装成可复用入口。
  return Math.max(low, Math.min(high, value)); // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function normalize(values: number[], fallback = 50): number[] { // 定义 normalize 函数，把当前这段处理逻辑封装成可复用入口。
  if (values.length === 0) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return []; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }

  const min = Math.min(...values); // 声明 min 变量，保存后续逻辑反复要使用的中间结果。
  const max = Math.max(...values); // 声明 max 变量，保存后续逻辑反复要使用的中间结果。

  if (max === min) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return values.map(() => fallback); // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }

  return values.map((value) => Math.round(((value - min) / (max - min)) * 100)); // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function scoreLimitUp(count: number): number { // 定义 scoreLimitUp 函数，把当前这段处理逻辑封装成可复用入口。
  if (count >= 100) return 28; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (count >= 80) return 24; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (count >= 60) return 20; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (count >= 40) return 15; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (count >= 20) return 9; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  return 3; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function scoreMaxHeight(maxHeight: number): number { // 定义 scoreMaxHeight 函数，把当前这段处理逻辑封装成可复用入口。
  if (maxHeight >= 6) return 22; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (maxHeight === 5) return 18; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (maxHeight === 4) return 14; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (maxHeight === 3) return 8; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (maxHeight === 2) return 3; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  return 0; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function scorePromotionRate(rate: number | null): number { // 定义 scorePromotionRate 函数，把当前这段处理逻辑封装成可复用入口。
  if (rate === null) return 5; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (rate >= 70) return 18; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (rate >= 55) return 14; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (rate >= 40) return 10; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (rate >= 30) return 6; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (rate >= 20) return 3; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  return 0; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function scoreContBoards(count: number): number { // 定义 scoreContBoards 函数，把当前这段处理逻辑封装成可复用入口。
  if (count >= 18) return 12; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (count >= 12) return 10; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (count >= 8) return 7; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (count >= 4) return 4; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (count >= 2) return 2; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  return 0; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function scoreRiskPenalty(count: number): number { // 定义 scoreRiskPenalty 函数，把当前这段处理逻辑封装成可复用入口。
  if (count >= 20) return 18; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (count >= 12) return 14; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (count >= 8) return 10; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (count >= 4) return 6; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  if (count >= 2) return 3; // 判断当前条件是否成立，再决定是否进入后续处理分支。
  return 0; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function formatYi(amount: number): string { // 定义 formatYi 函数，把当前这段处理逻辑封装成可复用入口。
  return `${amount.toFixed(amount >= 1000 ? 0 : 1)}亿`; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function buildActivityScore(row: MarketTrendHistoryItem, maxAmount: number): number { // 定义 buildActivityScore 函数，把当前这段处理逻辑封装成可复用入口。
  const amountScore =
    maxAmount > 0 ? Math.round((row.totalAmount / maxAmount) * 20) : 0;

  return clamp( // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    amountScore +
      scoreLimitUp(row.limitUpCount) +
      scoreMaxHeight(row.maxHeight) +
      scorePromotionRate(row.promotionRate) +
      scoreContBoards(row.contBoardCount) -
      scoreRiskPenalty(row.limitDownCount),
  );
}

const MarketTrendCharts: React.FC = () => {
  const { selectedDate, todayStr } = useTimeMachine(); // 声明 { selected Date, today Str } 变量，保存后续逻辑反复要使用的中间结果。
  const [rows, setRows] = useState<MarketTrendHistoryItem[]>([]); // 声明 rows 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [loading, setLoading] = useState(true); // 声明 loading 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [windowDays, setWindowDays] = useState<number>(20); // 声明 windowDays 状态，用来驱动当前组件对应的界面数据和交互结果。
  const synergyRef = useRef<HTMLDivElement>(null); // 保存 synergyRef 引用，让组件在多次渲染之间复用同一份可变对象。
  const compositeRef = useRef<HTMLDivElement>(null); // 保存 compositeRef 引用，让组件在多次渲染之间复用同一份可变对象。
  const limitHeightRef = useRef<HTMLDivElement>(null); // 保存 limitHeightRef 引用，让组件在多次渲染之间复用同一份可变对象。
  const limitCompareRef = useRef<HTMLDivElement>(null); // 保存 limitCompareRef 引用，让组件在多次渲染之间复用同一份可变对象。
  const chartRefs = useRef<Partial<Record<ChartKey, echarts.ECharts>>>({}); // 保存 chartRefs 引用，让组件在多次渲染之间复用同一份可变对象。

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    let cancelled = false; // 声明 cancelled 变量，用来在后续分支处理中逐步更新这份临时结果。

    const load = async () => { // 定义异步函数 load，负责请求数据或执行当前交互对应的业务流程。
      setLoading(true); // 更新 Loading 对应的组件状态，驱动界面内容或交互反馈同步变化。
      try {
        const endDate = selectedDate === 'today' ? todayStr : selectedDate; // 声明 end Date 变量，保存后续逻辑反复要使用的中间结果。
        const data = await fetchMarketTrendHistory(windowDays, endDate); // 等待这一步异步处理完成后，再继续执行后续逻辑。
        if (!cancelled) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setRows(data); // 更新 Rows 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      } catch (error) { // 捕获上方异步请求或业务处理过程中抛出的异常。
        console.error('加载走势历史失败:', error);
        if (!cancelled) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setRows([]); // 更新 Rows 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      } finally { // 无论前面的成功或失败结果如何，都在这里收尾清理状态。
        if (!cancelled) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setLoading(false); // 更新 Loading 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      }
    };

    void load();
    return () => {
      cancelled = true;
    };
  }, [selectedDate, todayStr, windowDays]);

  const derived = useMemo(() => { // 缓存 derived 这份派生结果，避免每次渲染都重复执行相同计算。
    if (!rows.length) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
        labels: [] as string[],
        activityScores: [] as number[],
        totalAmountNorm: [] as number[],
        limitUpNorm: [] as number[],
        limitDownNorm: [] as number[],
        maxHeightNorm: [] as number[],
        latest: null as MarketTrendHistoryItem | null,
      };
    }

    const maxAmount = Math.max(...rows.map((row) => row.totalAmount), 1); // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
    const labels = rows.map((row) => row.date.slice(5)); // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
    const activityScores = rows.map((row) => buildActivityScore(row, maxAmount)); // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。

    return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      labels,
      activityScores,
      totalAmountNorm: normalize(rows.map((row) => row.totalAmount), 40), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
      limitUpNorm: normalize(rows.map((row) => row.limitUpCount), 35), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
      limitDownNorm: normalize(rows.map((row) => row.limitDownCount), 18), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
      maxHeightNorm: normalize(rows.map((row) => row.maxHeight), 20), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
      latest: rows[rows.length - 1] ?? null,
    };
  }, [rows]);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (loading || !rows.length) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    const refs: Array<[ChartKey, HTMLDivElement | null]> = [
      ['synergy', synergyRef.current],
      ['composite', compositeRef.current],
      ['limitHeight', limitHeightRef.current],
      ['limitCompare', limitCompareRef.current],
    ];

    refs.forEach(([key, element]) => {
      if (element && !chartRefs.current[key]) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
        chartRefs.current[key] = echarts.init(element);
      }
    });

    return () => {
      refs.forEach(([key, element]) => {
        if (!element) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
        }
        const chart = chartRefs.current[key]; // 声明 chart 变量，保存后续逻辑反复要使用的中间结果。
        if (chart) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          chart.dispose();
          delete chartRefs.current[key];
        }
      });
    };
  }, [loading, rows.length]);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    const handleResize = () => { // 定义 handleResize 这段可复用处理逻辑，集中处理当前组件的业务行为。
      Object.values(chartRefs.current).forEach((chart) => chart?.resize());
    };

    window.addEventListener('resize', handleResize); // 绑定浏览器事件监听，让组件可以响应外部交互或环境变化。
    return () => {
      window.removeEventListener('resize', handleResize); // 移除前面绑定的浏览器事件监听，避免组件卸载后残留副作用。
      Object.values(chartRefs.current).forEach((chart) => chart?.dispose());
      chartRefs.current = {};
    };
  }, []);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (!rows.length) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    const axisLabel = { color: COLORS.axis, fontSize: 11 }; // 声明 axis Label 变量，保存后续逻辑反复要使用的中间结果。
    const axisLine = { lineStyle: { color: COLORS.grid } }; // 声明 axis Line 变量，保存后续逻辑反复要使用的中间结果。
    const splitLine = { lineStyle: { color: COLORS.grid, type: 'dashed' as const } }; // 声明 split Line 变量，保存后续逻辑反复要使用的中间结果。

    chartRefs.current.synergy?.setOption( // 更新 Option 对应的组件状态，驱动界面内容或交互反馈同步变化。
      {
        backgroundColor: 'transparent',
        tooltip: {
          trigger: 'axis',
          axisPointer: { type: 'cross' },
          formatter: (params: any) => {
            const index = params?.[0]?.dataIndex ?? 0; // 声明 index 变量，保存后续逻辑反复要使用的中间结果。
            const row = rows[index]; // 声明 row 变量，保存后续逻辑反复要使用的中间结果。
            return [ // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
              `<div>${row.date}</div>`,
              `<div>情绪评分: ${row.score}</div>`,
              `<div>市场活跃度: ${derived.activityScores[index]}</div>`,
              `<div>成交额: ${formatYi(row.totalAmount)}</div>`,
              `<div>涨停/跌停: ${row.limitUpCount}/${row.limitDownCount}</div>`,
            ].join('');
          },
        },
        legend: {
          data: ['情绪评分', '市场活跃度'],
          textStyle: { color: COLORS.axis },
          bottom: 0,
        },
        grid: { ...SHARED_GRID, top: 18, bottom: 42 },
        xAxis: {
          type: 'category',
          data: derived.labels,
          boundaryGap: false,
          axisLine,
          axisLabel,
        },
        yAxis: {
          type: 'value',
          min: 0,
          max: 100,
          axisLine,
          axisLabel,
          splitLine,
        },
        series: [
          {
            name: '情绪评分',
            type: 'line',
            smooth: true,
            data: rows.map((row) => row.score), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
            symbol: 'circle',
            symbolSize: 6,
            lineStyle: { color: COLORS.sentiment, width: 3 },
            itemStyle: { color: COLORS.sentiment },
          },
          {
            name: '市场活跃度',
            type: 'line',
            smooth: true,
            data: derived.activityScores,
            symbol: 'circle',
            symbolSize: 6,
            lineStyle: { color: COLORS.activity, width: 3 },
            itemStyle: { color: COLORS.activity },
          },
        ],
      },
      { notMerge: true },
    );

    chartRefs.current.composite?.setOption( // 更新 Option 对应的组件状态，驱动界面内容或交互反馈同步变化。
      {
        backgroundColor: 'transparent',
        tooltip: {
          trigger: 'axis',
          axisPointer: { type: 'cross' },
          formatter: (params: any) => {
            const index = params?.[0]?.dataIndex ?? 0; // 声明 index 变量，保存后续逻辑反复要使用的中间结果。
            const row = rows[index]; // 声明 row 变量，保存后续逻辑反复要使用的中间结果。
            return [ // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
              `<div>${row.date}</div>`,
              `<div>情绪评分: ${row.score}</div>`,
              `<div>成交额: ${formatYi(row.totalAmount)}</div>`,
              `<div>涨停数: ${row.limitUpCount}</div>`,
              `<div>跌停数: ${row.limitDownCount}</div>`,
              `<div>最高连板: ${row.maxHeight}板</div>`,
            ].join('');
          },
        },
        legend: {
          data: ['成交额', '情绪评分', '涨停数', '跌停数', '最高连板'],
          textStyle: { color: COLORS.axis, fontSize: 11 },
          top: 0,
        },
        grid: { ...SHARED_GRID, top: 44, bottom: 34 },
        xAxis: {
          type: 'category',
          data: derived.labels,
          boundaryGap: false,
          axisLine,
          axisLabel,
        },
        yAxis: {
          type: 'value',
          min: 0,
          max: 100,
          axisLine,
          axisLabel,
          splitLine,
        },
        series: [
          {
            name: '成交额',
            type: 'bar',
            barWidth: '34%',
            data: derived.totalAmountNorm,
            itemStyle: { color: COLORS.volume },
          },
          {
            name: '情绪评分',
            type: 'line',
            smooth: true,
            data: rows.map((row) => row.score), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
            lineStyle: { color: COLORS.sentiment, width: 3 },
            itemStyle: { color: COLORS.sentiment },
          },
          {
            name: '涨停数',
            type: 'line',
            smooth: true,
            data: derived.limitUpNorm,
            lineStyle: { color: COLORS.limitUp, width: 2.5 },
            itemStyle: { color: COLORS.limitUp },
          },
          {
            name: '跌停数',
            type: 'line',
            smooth: true,
            data: derived.limitDownNorm,
            lineStyle: { color: COLORS.limitDown, width: 2.2 },
            itemStyle: { color: COLORS.limitDown },
          },
          {
            name: '最高连板',
            type: 'line',
            smooth: false,
            data: derived.maxHeightNorm,
            lineStyle: { color: COLORS.height, width: 2, type: 'dashed' },
            itemStyle: { color: COLORS.height },
          },
        ],
      },
      { notMerge: true },
    );

    chartRefs.current.limitHeight?.setOption( // 更新 Option 对应的组件状态，驱动界面内容或交互反馈同步变化。
      {
        backgroundColor: 'transparent',
        tooltip: {
          trigger: 'axis',
          axisPointer: { type: 'shadow' },
          formatter: (params: any) => {
            const index = params?.[0]?.dataIndex ?? 0; // 声明 index 变量，保存后续逻辑反复要使用的中间结果。
            const row = rows[index]; // 声明 row 变量，保存后续逻辑反复要使用的中间结果。
            return [ // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
              `<div>${row.date}</div>`,
              `<div>涨停数: ${row.limitUpCount}</div>`,
              `<div>跌停数: ${row.limitDownCount}</div>`,
              `<div>最高连板: ${row.maxHeight}板</div>`,
            ].join('');
          },
        },
        legend: {
          data: ['涨停数', '跌停数', '最高连板'],
          textStyle: { color: COLORS.axis },
          bottom: 0,
        },
        grid: { ...SHARED_GRID, top: 16, bottom: 42 },
        xAxis: {
          type: 'category',
          data: derived.labels,
          boundaryGap: false,
          axisLine,
          axisLabel,
        },
        yAxis: [
          {
            type: 'value',
            axisLine,
            axisLabel,
            splitLine,
          },
          {
            type: 'value',
            min: 0,
            max: Math.max(8, ...rows.map((row) => row.maxHeight + 1)), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
            axisLine: { show: false },
            axisLabel: { color: COLORS.axis, fontSize: 10 },
            splitLine: { show: false },
          },
        ],
        series: [
          {
            name: '涨停数',
            type: 'bar',
            data: rows.map((row) => row.limitUpCount), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
            itemStyle: { color: COLORS.limitUp },
            barGap: '20%',
          },
          {
            name: '跌停数',
            type: 'bar',
            data: rows.map((row) => row.limitDownCount), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
            itemStyle: { color: COLORS.limitDown },
          },
          {
            name: '最高连板',
            type: 'line',
            yAxisIndex: 1,
            data: rows.map((row) => row.maxHeight), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
            lineStyle: { color: COLORS.height, width: 2.5 },
            itemStyle: { color: COLORS.height },
            symbolSize: 7,
          },
        ],
      },
      { notMerge: true },
    );

    chartRefs.current.limitCompare?.setOption( // 更新 Option 对应的组件状态，驱动界面内容或交互反馈同步变化。
      {
        backgroundColor: 'transparent',
        tooltip: {
          trigger: 'axis',
          axisPointer: { type: 'shadow' },
          formatter: (params: any) => {
            const index = params?.[0]?.dataIndex ?? 0; // 声明 index 变量，保存后续逻辑反复要使用的中间结果。
            const row = rows[index]; // 声明 row 变量，保存后续逻辑反复要使用的中间结果。
            const diff = row.limitUpCount - row.limitDownCount; // 声明 diff 变量，保存后续逻辑反复要使用的中间结果。
            return [ // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
              `<div>${row.date}</div>`,
              `<div>涨停数: ${row.limitUpCount}</div>`,
              `<div>跌停数: ${row.limitDownCount}</div>`,
              `<div>多空差: ${diff >= 0 ? '+' : ''}${diff}</div>`,
            ].join('');
          },
        },
        legend: {
          data: ['涨停数', '跌停数'],
          textStyle: { color: COLORS.axis },
          bottom: 0,
        },
        grid: { ...SHARED_GRID, top: 16, bottom: 42 },
        xAxis: {
          type: 'category',
          data: derived.labels,
          boundaryGap: false,
          axisLine,
          axisLabel,
        },
        yAxis: {
          type: 'value',
          axisLine,
          axisLabel,
          splitLine,
        },
        series: [
          {
            name: '涨停数',
            type: 'bar',
            data: rows.map((row) => row.limitUpCount), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
            itemStyle: { color: COLORS.limitUp },
          },
          {
            name: '跌停数',
            type: 'bar',
            data: rows.map((row) => row.limitDownCount), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
            itemStyle: { color: COLORS.limitDown },
          },
        ],
      },
      { notMerge: true },
    );

    requestAnimationFrame(() => {
      Object.values(chartRefs.current).forEach((chart) => chart?.resize());
    });
  }, [derived, rows]);

  if (loading) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return <SectionLoading label="走势图表加载中..." className="min-h-[420px]" />; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }

  if (!rows.length) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return (
      <div className="rounded-sm border border-[#cdbba0] bg-[#fbf6ed] px-4 py-6 text-sm text-[#7c6f64]">
        当前日期没有可用的走势历史数据。
      </div>
    );
  }

  const latest = derived.latest; // 声明 latest 变量，保存后续逻辑反复要使用的中间结果。
  const latestActivity = derived.activityScores[derived.activityScores.length - 1] ?? 0; // 声明 latest Activity 变量，保存后续逻辑反复要使用的中间结果。

  return (
    <div className="space-y-4">
      <div className="rounded-sm border border-[#cdbba0] bg-[#fbf6ed] px-4 py-3">
        <div className="flex flex-col gap-3 xl:flex-row xl:items-center xl:justify-between">
          <div className="flex flex-wrap items-center gap-2 text-[11px] text-[#6b5f54]">
            <span className="font-bold text-[#3b2e21]">走势说明</span>
            <span>当前只使用现有数据库字段绘图。</span>
            <span>已展示：情绪、成交额、涨跌停、最高连板、晋级质量。</span>
            <span>暂不展示：涨跌家数、正式市场强度。</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-[11px] text-[#7c6f64]">观察区间</span>
            {RANGE_OPTIONS.map((days) => { // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
              const active = windowDays === days; // 声明 active 变量，保存后续逻辑反复要使用的中间结果。
              return (
                <button
                  key={days}
                  type="button"
                  onClick={() => setWindowDays(days)} // 更新 Window Days 对应的组件状态，驱动界面内容或交互反馈同步变化。
                  className={`rounded-sm border px-2.5 py-1 text-[11px] transition-colors ${
                    active
                      ? 'border-[#b72914] bg-[#b72914] text-white'
                      : 'border-[#cdbba0] bg-[#f8f2e4] text-[#6b5f54] hover:border-[#b72914]'
                  }`}
                >
                  {days}日
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {latest && (
        <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
          {[
            { label: '情绪评分', value: `${latest.score}` },
            { label: '市场活跃度', value: `${latestActivity}` },
            { label: '成交额', value: formatYi(latest.totalAmount) },
            { label: '涨停数', value: `${latest.limitUpCount}` },
            { label: '跌停数', value: `${latest.limitDownCount}` },
            { label: '最高连板', value: `${latest.maxHeight}板` },
          ].map((item) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
            <div
              key={item.label}
              className="rounded-sm border border-[#d7c7ac] bg-[#f8f2e4] px-3 py-2"
            >
              <div className="text-[10px] text-[#7c6f64]">{item.label}</div>
              <div className="mt-1 text-lg font-bold text-[#1f1a15]">{item.value}</div>
            </div>
          ))}
        </div>
      )}

      <div className="grid grid-cols-12 gap-4">
        <div className="col-span-12">
          <DashboardCard title="情绪评分 × 市场活跃度" icon={Icons.TrendingUp} className="h-[380px]">
            <div className="flex h-full flex-col">
              <div className="mb-2 text-[11px] leading-5 text-[#7c6f64]">
                观察情绪与资金活跃是否同步，识别发酵、抱团或转弱。
              </div>
              <div ref={synergyRef} className="min-h-0 flex-1" />
            </div>
          </DashboardCard>
        </div>

        <div className="col-span-12">
          <DashboardCard title="综合趋势指标" icon={Icons.BarChart3} className="h-[380px]">
            <div className="flex h-full flex-col">
              <div className="mb-2 text-[11px] leading-5 text-[#7c6f64]">
                将情绪、成交额、涨跌停和最高连板统一到一张图里，快速看升温、强化或转弱。
              </div>
              <div ref={compositeRef} className="min-h-0 flex-1" />
            </div>
          </DashboardCard>
        </div>

        <div className="col-span-12">
          <DashboardCard title="涨跌停 / 连板高度" icon={Icons.Zap} className="h-[360px]">
            <div className="flex h-full flex-col">
              <div className="mb-2 text-[11px] leading-5 text-[#7c6f64]">
                看赚钱效应是否扩散，以及市场空间板有没有继续打开。
              </div>
              <div ref={limitHeightRef} className="min-h-0 flex-1" />
            </div>
          </DashboardCard>
        </div>

        <div className="col-span-12">
          <DashboardCard title="涨跌停对比" icon={Icons.Layers} className="h-[360px]">
            <div className="flex h-full flex-col">
              <div className="mb-2 text-[11px] leading-5 text-[#7c6f64]">
                快速判断短线资金偏进攻还是偏防守，观察多空差是否持续扩大。
              </div>
              <div ref={limitCompareRef} className="min-h-0 flex-1" />
            </div>
          </DashboardCard>
        </div>
      </div>
    </div>
  );
};

export default MarketTrendCharts;
