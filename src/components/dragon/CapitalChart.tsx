/*
 * 文件说明：资金图表组件。
 * 作用：服务于龙虎榜模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useEffect, useRef } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import * as echarts from 'echarts/core'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { BarChart } from 'echarts/charts'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { CanvasRenderer } from 'echarts/renderers'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { GridComponent, LegendComponent, TooltipComponent } from 'echarts/components'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import type { DragonTigerItem } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { formatMoney } from '../../utils/format'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

echarts.use([BarChart, GridComponent, LegendComponent, TooltipComponent, CanvasRenderer]);

interface CapitalChartProps {
  stock: DragonTigerItem;
}

const TAG_ORDER = ['外资', '机构', '游资', '量化', '散户'] as const; // 声明 TAG ORDER 变量，保存后续逻辑反复要使用的中间结果。
type TagCategory = (typeof TAG_ORDER)[number];

const isTwangText = (value: string): boolean => { // 定义 isTwangText 这段可复用处理逻辑，集中处理当前组件的业务行为。
  const compact = String(value || '').replace(/\s+/g, ''); // 声明 compact 变量，保存后续逻辑反复要使用的中间结果。
  if (!compact) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return false; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  return /[tｔＴ]\s*王/i.test(compact) || compact.toLowerCase().includes('t王'); // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
};

const classifySeatCategory = (seatName: string, tag: string): TagCategory => { // 定义 classifySeatCategory 这段可复用处理逻辑，集中处理当前组件的业务行为。
  const normalizedName = String(seatName || '').replace(/\s+/g, '').toLowerCase(); // 声明 normalized Name 变量，保存后续逻辑反复要使用的中间结果。
  const normalizedTag = String(tag || '').replace(/\s+/g, '').toLowerCase(); // 声明 normalized Tag 变量，保存后续逻辑反复要使用的中间结果。
  if (normalizedName.includes('深股通') || normalizedName.includes('沪股通')) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return '外资'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  if (normalizedName.includes('机构专用') || normalizedName === '机构' || normalizedTag === '机构') { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return '机构'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  if (normalizedName === '中小投资者' || normalizedName === '其他自然人') { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return '散户'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  if (isTwangText(normalizedName) || isTwangText(normalizedTag)) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return '散户'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  if (normalizedName.includes('量化') || normalizedTag.includes('量化')) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return '量化'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  return '游资'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
};

const CapitalChart: React.FC<CapitalChartProps> = ({ stock }) => {
  const chartRef = useRef<HTMLDivElement>(null); // 保存 chartRef 引用，让组件在多次渲染之间复用同一份可变对象。
  const chartInstance = useRef<echarts.ECharts | null>(null); // 保存 chartInstance 引用，让组件在多次渲染之间复用同一份可变对象。

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (!chartRef.current) return; // 判断当前条件是否成立，再决定是否进入后续处理分支。
    chartInstance.current = echarts.init(chartRef.current);
    const handleResize = () => chartInstance.current?.resize(); // 声明 handle Resize 变量，保存后续逻辑反复要使用的中间结果。
    window.addEventListener('resize', handleResize); // 绑定浏览器事件监听，让组件可以响应外部交互或环境变化。
    return () => {
      window.removeEventListener('resize', handleResize); // 移除前面绑定的浏览器事件监听，避免组件卸载后残留副作用。
      chartInstance.current?.dispose();
    };
  }, []);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (!chartInstance.current) return; // 判断当前条件是否成立，再决定是否进入后续处理分支。

    const period = stock.boardPeriod === 'day3' ? stock.day3 : stock.day1; // 声明 period 变量，保存后续逻辑反复要使用的中间结果。
    const fallbackPeriod = stock.boardPeriod === 'day3' ? stock.day1 : stock.day3; // 声明 fallback Period 变量，保存后续逻辑反复要使用的中间结果。
    const buySeats = (period?.buySeats?.length ? period.buySeats : fallbackPeriod?.buySeats) || []; // 声明 buy Seats 变量，保存后续逻辑反复要使用的中间结果。
    const sellSeats = (period?.sellSeats?.length ? period.sellSeats : fallbackPeriod?.sellSeats) || []; // 声明 sell Seats 变量，保存后续逻辑反复要使用的中间结果。

    const buyMap: Record<string, number> = Object.fromEntries(TAG_ORDER.map((tag) => [tag, 0])); // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
    const sellMap: Record<string, number> = Object.fromEntries(TAG_ORDER.map((tag) => [tag, 0])); // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。

    for (const seat of buySeats) {
      const tag = classifySeatCategory(seat.name, seat.tag || ''); // 声明 tag 变量，保存后续逻辑反复要使用的中间结果。
      buyMap[tag] = (buyMap[tag] || 0) + Number(seat.amount || 0);
    }
    for (const seat of sellSeats) {
      const tag = classifySeatCategory(seat.name, seat.tag || ''); // 声明 tag 变量，保存后续逻辑反复要使用的中间结果。
      sellMap[tag] = (sellMap[tag] || 0) + Number(seat.amount || 0);
    }

    const buyValues = TAG_ORDER.map((tag) => Math.round(buyMap[tag] || 0)); // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
    const sellValues = TAG_ORDER.map((tag) => Math.round(sellMap[tag] || 0)); // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。

    chartInstance.current.setOption({ // 更新 Option 对应的组件状态，驱动界面内容或交互反馈同步变化。
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#f8f2e4',
        borderColor: '#3b2e21',
        textStyle: { color: '#1f1a15', fontSize: 11 },
        formatter: (params: unknown) => {
          const items = params as Array<{ seriesName: string; value: number; marker: string; name: string }>; // 声明 items 变量，保存后续逻辑反复要使用的中间结果。
          const cat = items[0]?.name || ''; // 声明 cat 变量，保存后续逻辑反复要使用的中间结果。
          let html = `<b>${cat}</b><br/>`; // 声明 html 变量，用来在后续分支处理中逐步更新这份临时结果。
          items.forEach((item) => {
            html += `${item.marker} ${item.seriesName}: <b>${formatMoney(item.value)}</b><br/>`;
          });
          return html; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
        },
      },
      legend: {
        data: ['买入', '卖出'],
        textStyle: { color: '#6f5d49', fontSize: 10 },
        top: 4,
        right: 10,
        itemWidth: 10,
        itemHeight: 10,
      },
      grid: { top: 35, right: 15, bottom: 25, left: 50 },
      xAxis: {
        type: 'category',
        data: TAG_ORDER,
        axisLine: { lineStyle: { color: '#3b2e21' } },
        axisLabel: { color: '#6f5d49', fontSize: 10 },
        axisTick: { show: false },
      },
      yAxis: {
        type: 'value',
        axisLine: { show: false },
        axisLabel: {
          color: '#6f5d49',
          fontSize: 10,
          formatter: (value: number) => formatMoney(value),
        },
        splitLine: { lineStyle: { color: '#eadfcb' } },
      },
      series: [
        {
          name: '买入',
          type: 'bar',
          data: buyValues,
          itemStyle: { color: '#dc2626', borderRadius: [3, 3, 0, 0] },
          barGap: '20%',
        },
        {
          name: '卖出',
          type: 'bar',
          data: sellValues,
          itemStyle: { color: '#16a34a', borderRadius: [3, 3, 0, 0] },
        },
      ],
      animation: true,
      animationDuration: 800,
    });
  }, [stock]);

  return (
    <div className="mb-4 rounded border border-[#3b2e21] bg-[#f6efdf] p-3">
      <div className="mb-2 flex items-center justify-between border-b border-[#3b2e21] pb-2">
        <span className="text-sm font-bold text-gray-200">席位资金分布</span>
        <span className="text-[10px] text-gray-600">按席位类型划分</span>
      </div>
      <div ref={chartRef} className="h-[220px] w-full" />
    </div>
  );
};

export default CapitalChart;

