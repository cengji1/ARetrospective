/*
 * 文件说明：板块资金流向组件。
 * 作用：服务于深度分析模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useRef, useEffect } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import * as echarts from 'echarts/core'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { BarChart } from 'echarts/charts'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { CanvasRenderer } from 'echarts/renderers'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { formatMoney } from '../../utils/format'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

echarts.use([BarChart, GridComponent, TooltipComponent, LegendComponent, CanvasRenderer]);

interface SectorCapitalFlowData {
  mainForce: { buy: number; sell: number };
  retail: { buy: number; sell: number };
  institution: { buy: number; sell: number };
  netInflow: number;
}

interface SectorCapitalFlowProps {
  data: SectorCapitalFlowData;
}

const SectorCapitalFlow: React.FC<SectorCapitalFlowProps> = ({ data }) => {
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
    chartInstance.current.setOption({ // 更新 Option 对应的组件状态，驱动界面内容或交互反馈同步变化。
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#f8f2e4',
        borderColor: '#3b2e21',
        textStyle: { color: '#1f1a15', fontSize: 11 },
        formatter: (params: unknown) => {
          const items = params as Array<{ seriesName: string; value: number; marker: string; name: string }>; // 声明 items 变量，保存后续逻辑反复要使用的中间结果。
          let html = `<b>${items[0].name}</b><br/>`; // 声明 html 变量，用来在后续分支处理中逐步更新这份临时结果。
          items.forEach((i) => { html += `${i.marker} ${i.seriesName}: <b>${formatMoney(i.value)}</b><br/>`; });
          return html; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
        },
      },
      legend: { data: ['买入', '卖出'], textStyle: { color: '#6f5d49', fontSize: 10 }, top: 0, right: 10 },
      grid: { top: 30, right: 10, bottom: 25, left: 45 },
      xAxis: {
        type: 'category',
        data: ['主力', '机构', '散户'],
        axisLine: { lineStyle: { color: '#3b2e21' } },
        axisLabel: { color: '#6f5d49', fontSize: 10 },
        axisTick: { show: false },
      },
      yAxis: {
        type: 'value',
        axisLine: { show: false },
        axisLabel: { color: '#6f5d49', fontSize: 9, formatter: (v: number) => formatMoney(v) },
        splitLine: { lineStyle: { color: '#eadfcb' } },
      },
      series: [
        { name: '买入', type: 'bar', data: [data.mainForce.buy, data.institution.buy, data.retail.buy], itemStyle: { color: '#dc2626', borderRadius: [3, 3, 0, 0] }, barGap: '20%' },
        { name: '卖出', type: 'bar', data: [data.mainForce.sell, data.institution.sell, data.retail.sell], itemStyle: { color: '#16a34a', borderRadius: [3, 3, 0, 0] } },
      ],
      animation: true,
      animationDuration: 600,
    });
  }, [data]);

  return (
    <div className="bg-[#f8f2e4] rounded-lg border border-[#3b2e21] p-3">
      <div className="flex justify-between items-center mb-2">
        <span className="text-xs font-bold text-gray-200">板块资金流向</span>
        <span className={`text-xs font-mono font-bold ${data.netInflow > 0 ? 'text-red-400' : 'text-green-400'}`}>
          净{data.netInflow > 0 ? '流入' : '流出'} {formatMoney(Math.abs(data.netInflow))}
        </span>
      </div>
      <div ref={chartRef} className="w-full h-[180px]" />
    </div>
  );
};

export default SectorCapitalFlow;

