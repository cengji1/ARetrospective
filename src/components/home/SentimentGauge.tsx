/*
 * 文件说明：情绪温度计组件。
 * 作用：服务于首页短线看盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useRef, useEffect } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import * as echarts from 'echarts/core'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { GaugeChart } from 'echarts/charts'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { CanvasRenderer } from 'echarts/renderers'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { TooltipComponent } from 'echarts/components'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

echarts.use([GaugeChart, TooltipComponent, CanvasRenderer]);

interface SentimentGaugeProps {
  score: number;
  friedRate: string;
  yesterdayPremium: string;
}

const SentimentGauge: React.FC<SentimentGaugeProps> = ({
  score,
  friedRate,
  yesterdayPremium,
}) => {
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

    const scoreColor =
      score > 80 ? '#ff3333' : score > 40 ? '#fbbf24' : '#22c55e';

    chartInstance.current.setOption({ // 更新 Option 对应的组件状态，驱动界面内容或交互反馈同步变化。
      series: [
        {
          type: 'gauge',
          startAngle: 180,
          endAngle: 0,
          min: 0,
          max: 100,
          radius: '95%',
          center: ['50%', '70%'],
          axisLine: {
            lineStyle: {
              width: 14,
              color: [
                [0.3, '#22c55e'],
                [0.7, '#fbbf24'],
                [1, '#ff3333'],
              ],
            },
          },
          pointer: {
            length: '65%',
            width: 5,
            itemStyle: { color: '#8e2a1b' },
          },
          axisTick: { show: false },
          splitLine: { show: false },
          axisLabel: { show: false },
          detail: {
            valueAnimation: true,
            formatter: '{value}',
            fontSize: 28,
            fontFamily: 'monospace',
            fontWeight: 'bold',
            color: scoreColor,
            offsetCenter: [0, '30%'],
            textShadowColor: `${scoreColor}50`,
            textShadowBlur: 15,
          },
          title: {
            show: true,
            offsetCenter: [0, '52%'],
            fontSize: 10,
            color: '#6b7280',
            fontWeight: 500,
          },
          data: [{ value: score, name: '市场情绪值' }],
          animationDuration: 1200,
          animationEasingUpdate: 'cubicOut',
        },
      ],
    });
  }, [score]);

  return (
    <div className="flex flex-col h-full">
      <div ref={chartRef} className="flex-1 min-h-[140px]" />
      <div className="grid grid-cols-2 gap-2 mt-2 shrink-0">
        <div className="bg-[#f6efdf] p-2 rounded border border-[#eadfcb] text-center">
          <div className="text-[10px] text-gray-500">炸板率</div>
          <div className="text-sm font-mono text-green-500">{friedRate}</div>
        </div>
        <div className="bg-[#f6efdf] p-2 rounded border border-[#eadfcb] text-center">
          <div className="text-[10px] text-gray-500">昨日溢价</div>
          <div className="text-sm font-mono text-red-500">
            {yesterdayPremium}
          </div>
        </div>
      </div>
    </div>
  );
};

export default SentimentGauge;

