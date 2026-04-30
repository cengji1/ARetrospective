/*
 * 文件说明：概念饼图组件。
 * 作用：服务于涨停复盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useRef, useEffect } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import * as echarts from 'echarts/core'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { PieChart } from 'echarts/charts'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import {
  TooltipComponent,
  LegendComponent,
} from 'echarts/components';
import { CanvasRenderer } from 'echarts/renderers'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import type { Stock } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

echarts.use([PieChart, TooltipComponent, LegendComponent, CanvasRenderer]);

interface ConceptPieChartProps {
  stocks: Stock[];
  onConceptClick?: (concept: string) => void;
  activeFilter?: string;
  onResetFilter?: () => void;
}

/** 概念分布饼图（南丁格尔玫瑰图） */
const ConceptPieChart: React.FC<ConceptPieChartProps> = ({ stocks, onConceptClick, activeFilter, onResetFilter }) => {
  const chartRef = useRef<HTMLDivElement>(null); // 保存 chartRef 引用，让组件在多次渲染之间复用同一份可变对象。
  const chartInstance = useRef<echarts.ECharts | null>(null); // 保存 chartInstance 引用，让组件在多次渲染之间复用同一份可变对象。


  const computeData = () => { // 定义 computeData 这段可复用处理逻辑，集中处理当前组件的业务行为。
    const map = new Map<string, number>(); // 声明 map 变量，保存后续逻辑反复要使用的中间结果。
    stocks.forEach((s) => {
      s.concepts.forEach((c) => {
        map.set(c, (map.get(c) || 0) + 1);
      });
    });
    return Array.from(map.entries()) // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      .map(([name, value]) => ({ name, value })) // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
      .sort((a, b) => b.value - a.value); // 按当前比较规则重新排序列表，控制界面最终的展示顺序。
  };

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
    const chart = chartInstance.current; // 声明 chart 变量，保存后续逻辑反复要使用的中间结果。
    if (!chart) return; // 判断当前条件是否成立，再决定是否进入后续处理分支。

    chart.off('click');
    if (!onConceptClick) return; // 判断当前条件是否成立，再决定是否进入后续处理分支。

    const handler = (params: { name?: string }) => { // 定义 handler 这段可复用处理逻辑，集中处理当前组件的业务行为。
      if (params?.name) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
        onConceptClick(params.name);
      }
    };
    chart.on('click', handler);
    return () => {
      chart.off('click', handler);
    };
  }, [onConceptClick]);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (!chartInstance.current) return; // 判断当前条件是否成立，再决定是否进入后续处理分支。

    const data = computeData(); // 声明 data 变量，保存后续逻辑反复要使用的中间结果。

    const COLORS = [
      '#dc2626', '#ea580c', '#d97706', '#ca8a04',
      '#65a30d', '#16a34a', '#0d9488', '#0891b2',
      '#2563eb', '#7c3aed', '#c026d3', '#e11d48',
    ];

    chartInstance.current.setOption({ // 更新 Option 对应的组件状态，驱动界面内容或交互反馈同步变化。
      tooltip: {
        trigger: 'item',
        backgroundColor: '#f8f2e4',
        borderColor: '#3b2e21',
        textStyle: { color: '#1f1a15', fontSize: 11 },
        formatter: (params: { name: string; value: number; percent: number }) =>
          `${params.name}: <b>${params.value}</b> 只 (${params.percent}%)`,
      },
      legend: {
        type: 'scroll',
        orient: 'vertical',
        right: 5,
        top: 'middle',
        textStyle: { color: '#6f5d49', fontSize: 10 },
        pageTextStyle: { color: '#6f5d49' },
        pageIconColor: '#6f5d49',
        pageIconInactiveColor: '#3b2e21',
        itemWidth: 8,
        itemHeight: 8,
      },
      series: [
        {
          type: 'pie',
          radius: ['25%', '65%'],
          center: ['35%', '50%'],
          roseType: 'radius',
          avoidLabelOverlap: false,
          data: data.map((d, i) => ({ // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
            ...d,
            itemStyle: { color: COLORS[i % COLORS.length] },
          })),
          label: {
            show: false,
          },
          labelLine: {
            show: false,
          },
          emphasis: {
            label: {
              show: true,
              position: 'center',
              formatter: '{b}\n{c}只',
              fontSize: 11,
              fontWeight: 'bold',
              lineHeight: 16,
              color: '#3b2e21',
            },
            itemStyle: {
              shadowBlur: 10,
              shadowColor: 'rgba(0,0,0,0.5)',
            },
          },
          animationType: 'scale',
          animationDuration: 800,
        },
      ],
    });
  }, [stocks]);

  return (
    <div className="bg-[#f8f2e4] border border-[#3b2e21] rounded-sm flex flex-col h-full shadow-sm">
      <div className="flex items-center justify-between px-3 py-2 border-b border-[#3b2e21] bg-[#f6efdf]/50">
        <div className="flex items-center gap-2">
          <span className="text-xs font-bold text-gray-300 tracking-wide">
            概念分布图
          </span>
          {activeFilter && (
            <span className="text-[10px] px-1.5 py-0.5 rounded border border-[#8c7a64] bg-[#eadfcb] text-[#5f4a37]">
              {activeFilter}
            </span>
          )}
        </div>
        <div className="flex items-center gap-2">
          <span className="text-[10px] text-gray-600">
            {activeFilter ? '已筛选' : '点击扇区筛选'}
          </span>
          <button
            onClick={onResetFilter}
            disabled={!activeFilter}
            className="px-2 py-0.5 text-[10px] rounded border border-[#8c7a64] bg-[#f8f2e4] text-[#5f4a37] transition-colors hover:border-[#8e2a1b] hover:text-[#8e2a1b] disabled:opacity-40 disabled:cursor-not-allowed"
          >
            重置筛选
          </button>
        </div>
      </div>
      <div ref={chartRef} className="flex-1 min-h-[200px]" />
    </div>
  );
};

export default ConceptPieChart;

