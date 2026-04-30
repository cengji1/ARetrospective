/*
 * 文件说明：封板时间图组件。
 * 作用：服务于涨停复盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useRef, useEffect } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import * as echarts from 'echarts/core'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { BarChart } from 'echarts/charts'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { GridComponent, TooltipComponent } from 'echarts/components'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { CanvasRenderer } from 'echarts/renderers'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import type { Stock } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

echarts.use([BarChart, GridComponent, TooltipComponent, CanvasRenderer]);

interface SealTimeChartProps {
  stocks: Stock[];
}

const TIME_SLOTS = [
  { label: '竞价一字', start: '09:25', end: '09:30', color: '#dc2626' },
  { label: '早盘前段', start: '09:30', end: '10:00', color: '#ef4444' },
  { label: '早盘后段', start: '10:00', end: '11:30', color: '#f97316' },
  { label: '午后前段', start: '13:00', end: '13:30', color: '#eab308' },
  { label: '午后中段', start: '13:30', end: '14:30', color: '#3b82f6' },
  { label: '尾盘封板', start: '14:30', end: '15:00', color: '#6b7280' },
];

const SealTimeChart: React.FC<SealTimeChartProps> = ({ stocks }) => {
  const chartRef = useRef<HTMLDivElement>(null); // 保存 chartRef 引用，让组件在多次渲染之间复用同一份可变对象。
  const chartInstance = useRef<echarts.ECharts | null>(null); // 保存 chartInstance 引用，让组件在多次渲染之间复用同一份可变对象。

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (!chartRef.current) return; // 判断当前条件是否成立，再决定是否进入后续处理分支。
    chartInstance.current = echarts.init(chartRef.current);
    const h = () => chartInstance.current?.resize(); // 声明 h 变量，保存后续逻辑反复要使用的中间结果。
    window.addEventListener('resize', h); // 绑定浏览器事件监听，让组件可以响应外部交互或环境变化。
    return () => { window.removeEventListener('resize', h); chartInstance.current?.dispose(); };
  }, []);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (!chartInstance.current) return; // 判断当前条件是否成立，再决定是否进入后续处理分支。

    const counts = TIME_SLOTS.map((slot) => { // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
      return stocks.filter((s) => { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
        const t = s.sealTime.slice(0, 5); // 声明 t 变量，保存后续逻辑反复要使用的中间结果。
        return t >= slot.start && t < slot.end; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      }).length;
    });

    chartInstance.current.setOption({ // 更新 Option 对应的组件状态，驱动界面内容或交互反馈同步变化。
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#f8f2e4',
        borderColor: '#3b2e21',
        textStyle: { color: '#1f1a15', fontSize: 11 },
        formatter: (params: unknown) => {
          const p = (params as Array<{ name: string; value: number }>)[0]; // 声明 p 变量，保存后续逻辑反复要使用的中间结果。
          return `${p.name}：<b>${p.value}</b> 只`; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
        },
      },
      grid: { top: 15, right: 10, bottom: 25, left: 55 },
      xAxis: {
        type: 'category',
        data: TIME_SLOTS.map((s) => s.label), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
        axisLine: { lineStyle: { color: '#3b2e21' } },
        axisLabel: { color: '#6f5d49', fontSize: 9, rotate: 20 },
        axisTick: { show: false },
      },
      yAxis: {
        type: 'value',
        minInterval: 1,
        axisLine: { show: false },
        axisLabel: { color: '#6f5d49', fontSize: 9 },
        splitLine: { lineStyle: { color: '#eadfcb' } },
      },
      series: [{
        type: 'bar',
        data: counts.map((v, i) => ({ // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
          value: v,
          itemStyle: { color: TIME_SLOTS[i].color, borderRadius: [3, 3, 0, 0] },
        })),
        barWidth: '50%',
        label: { show: true, position: 'top', color: '#6f5d49', fontSize: 10, fontWeight: 'bold' },
      }],
      animation: true,
      animationDuration: 600,
    });
  }, [stocks]);

  return (
    <div className="bg-[#f8f2e4] border border-[#3b2e21] rounded-sm flex flex-col h-full shadow-sm">
      <div className="flex items-center justify-between px-3 py-2 border-b border-[#3b2e21] bg-[#f6efdf]/50">
        <span className="text-xs font-bold text-gray-300">封板时段</span>
        <span className="text-[10px] text-gray-600">越早越强</span>
      </div>
      <div ref={chartRef} className="flex-1 min-h-[120px]" />
    </div>
  );
};

export default SealTimeChart;

