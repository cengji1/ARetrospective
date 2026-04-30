/*
 * 文件说明：情绪趋势组件。
 * 作用：服务于首页短线看盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useEffect, useRef, useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import * as echarts from 'echarts/core'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { LineChart } from 'echarts/charts'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import {
  GridComponent,
  TooltipComponent,
  LegendComponent,
  AxisPointerComponent,
} from 'echarts/components';
import { CanvasRenderer } from 'echarts/renderers'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { fetchSentimentHistory } from '../../services/analysisService'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { useTimeMachine } from '../../context/TimeMachineContext'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import type { SentimentHistory } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

echarts.use([
  LineChart,
  GridComponent,
  TooltipComponent,
  LegendComponent,
  AxisPointerComponent,
  CanvasRenderer,
]);

const SentimentTrend: React.FC = () => {
  const chartRef = useRef<HTMLDivElement>(null); // 保存 chartRef 引用，让组件在多次渲染之间复用同一份可变对象。
  const chartInstance = useRef<echarts.ECharts | null>(null); // 保存 chartInstance 引用，让组件在多次渲染之间复用同一份可变对象。
  const { selectedDate, todayStr } = useTimeMachine(); // 声明 { selected Date, today Str } 变量，保存后续逻辑反复要使用的中间结果。
  const [rows, setRows] = useState<SentimentHistory[]>([]); // 声明 rows 状态，用来驱动当前组件对应的界面数据和交互结果。

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    const load = async () => { // 定义异步函数 load，负责请求数据或执行当前交互对应的业务流程。
      try {
        const endDate = selectedDate === 'today' ? todayStr : selectedDate; // 声明 end Date 变量，保存后续逻辑反复要使用的中间结果。
        const data = await fetchSentimentHistory(10, endDate); // 等待这一步异步处理完成后，再继续执行后续逻辑。
        setRows(data); // 更新 Rows 对应的组件状态，驱动界面内容或交互反馈同步变化。
      } catch (error) { // 捕获上方异步请求或业务处理过程中抛出的异常。
        console.error('加载情绪趋势失败:', error);
        setRows([]); // 更新 Rows 对应的组件状态，驱动界面内容或交互反馈同步变化。
      }
    };
    void load();
  }, [selectedDate, todayStr]);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (!chartRef.current) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    chartInstance.current = echarts.init(chartRef.current);
    const handleResize = () => chartInstance.current?.resize(); // 声明 handle Resize 变量，保存后续逻辑反复要使用的中间结果。
    window.addEventListener('resize', handleResize); // 绑定浏览器事件监听，让组件可以响应外部交互或环境变化。

    return () => {
      window.removeEventListener('resize', handleResize); // 移除前面绑定的浏览器事件监听，避免组件卸载后残留副作用。
      chartInstance.current?.dispose();
      chartInstance.current = null;
    };
  }, []);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (!chartInstance.current) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    chartInstance.current.setOption({ // 更新 Option 对应的组件状态，驱动界面内容或交互反馈同步变化。
      backgroundColor: 'transparent',
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'cross' },
        backgroundColor: 'rgba(17, 24, 39, 0.9)',
        borderColor: '#374151',
        textStyle: { color: '#e5e7eb' },
      },
      legend: {
        data: ['情绪分', '涨停家数'],
        textStyle: { color: '#9ca3af' },
        bottom: 0,
      },
      grid: {
        top: '15%',
        left: '3%',
        right: '3%',
        bottom: '10%',
        containLabel: true,
      },
      xAxis: {
        type: 'category',
        data: rows.map((item) => item.date), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
        axisLine: { lineStyle: { color: '#4b5563' } },
        axisLabel: { color: '#9ca3af' },
      },
      yAxis: [
        {
          type: 'value',
          name: '情绪分',
          min: 0,
          max: 100,
          position: 'left',
          axisLine: { show: true, lineStyle: { color: '#ef4444' } },
          axisLabel: { color: '#ef4444' },
          splitLine: { show: false },
        },
        {
          type: 'value',
          name: '涨停家数',
          min: 0,
          position: 'right',
          axisLine: { show: true, lineStyle: { color: '#f59e0b' } },
          axisLabel: { color: '#f59e0b' },
          splitLine: { lineStyle: { type: 'dashed', color: '#374151' } },
        },
      ],
      series: [
        {
          name: '情绪分',
          type: 'line',
          data: rows.map((item) => item.score), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
          smooth: true,
          lineStyle: { color: '#ef4444', width: 3 },
          itemStyle: { color: '#ef4444' },
          yAxisIndex: 0,
        },
        {
          name: '涨停家数',
          type: 'line',
          data: rows.map((item) => item.limitUpCount), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
          smooth: true,
          lineStyle: { color: '#f59e0b', width: 2, type: 'dashed' },
          itemStyle: { color: '#f59e0b' },
          yAxisIndex: 1,
        },
      ],
    });
  }, [rows]);

  return (
    <div className="w-full h-full relative">
      <div ref={chartRef} className="w-full h-full" />
    </div>
  );
};

export default SentimentTrend;
