/*
 * 文件说明：分布图表组件。
 * 作用：服务于涨停复盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useRef, useEffect } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import * as echarts from 'echarts/core'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { BarChart } from 'echarts/charts'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import {
  GridComponent,
  TooltipComponent,
  LegendComponent,
} from 'echarts/components';
import { CanvasRenderer } from 'echarts/renderers'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import type { Stock } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。


echarts.use([BarChart, GridComponent, TooltipComponent, LegendComponent, CanvasRenderer]);

interface DistributionChartProps {
  stocks: Stock[];
}

/** 涨停分布图：按连板数统计个股数量 */
const DistributionChart: React.FC<DistributionChartProps> = ({ stocks }) => {
  const chartRef = useRef<HTMLDivElement>(null); // 保存 chartRef 引用，让组件在多次渲染之间复用同一份可变对象。
  const chartInstance = useRef<echarts.ECharts | null>(null); // 保存 chartInstance 引用，让组件在多次渲染之间复用同一份可变对象。


  const computeData = () => { // 定义 computeData 这段可复用处理逻辑，集中处理当前组件的业务行为。
    const map = new Map<number, number>(); // 声明 map 变量，保存后续逻辑反复要使用的中间结果。
    stocks.forEach((s) => {
      map.set(s.board, (map.get(s.board) || 0) + 1);
    });
    const boards = Array.from(map.keys()).sort((a, b) => a - b); // 按当前比较规则重新排序列表，控制界面最终的展示顺序。
    return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      categories: boards.map((b) => (b === 1 ? '首板' : `${b}连板`)), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
      values: boards.map((b) => map.get(b) || 0), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
      boards,
    };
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
    if (!chartInstance.current) return; // 判断当前条件是否成立，再决定是否进入后续处理分支。

    const { categories, values, boards } = computeData(); // 声明 { categories, values, boards } 变量，保存后续逻辑反复要使用的中间结果。

    chartInstance.current.setOption({ // 更新 Option 对应的组件状态，驱动界面内容或交互反馈同步变化。
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#f8f2e4',
        borderColor: '#3b2e21',
        textStyle: { color: '#1f1a15', fontSize: 12 },
        formatter: (params: unknown) => {
          const p = (params as Array<{ name: string; value: number }>)[0]; // 声明 p 变量，保存后续逻辑反复要使用的中间结果。
          return `${p.name}：<b>${p.value}</b> 只`; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
        },
      },
      grid: {
        top: 30,
        right: 15,
        bottom: 25,
        left: 40,
      },
      xAxis: {
        type: 'category',
        data: categories,
        axisLine: { lineStyle: { color: '#3b2e21' } },
        axisLabel: { color: '#6f5d49', fontSize: 10 },
        axisTick: { show: false },
      },
      yAxis: {
        type: 'value',
        minInterval: 1,
        axisLine: { show: false },
        axisLabel: { color: '#6f5d49', fontSize: 10 },
        splitLine: { lineStyle: { color: '#eadfcb' } },
      },
      series: [
        {
          type: 'bar',
          data: values.map((v, i) => ({ // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
            value: v,
            itemStyle: {
              color:
                boards[i] >= 4
                  ? '#dc2626'
                  : boards[i] === 3
                    ? '#ca8a04'
                    : '#2563eb',
              borderRadius: [3, 3, 0, 0],
            },
          })),
          barWidth: '50%',
          label: {
            show: true,
            position: 'top',
            color: '#6f5d49',
            fontSize: 11,
            fontWeight: 'bold',
          },
        },
      ],
      animation: true,
      animationDuration: 600,
    });
  }, [stocks]);

  return (
    <div className="bg-[#f8f2e4] border border-[#3b2e21] rounded-sm flex flex-col h-full shadow-sm">
      <div className="flex items-center justify-between px-3 py-2 border-b border-[#3b2e21] bg-[#f6efdf]/50">
        <span className="text-xs font-bold text-gray-300 tracking-wide">
          涨停分布图
        </span>
        <span className="text-[10px] text-gray-600">按连板数统计</span>
      </div>
      <div ref={chartRef} className="flex-1 min-h-[200px]" />
    </div>
  );
};

export default DistributionChart;

