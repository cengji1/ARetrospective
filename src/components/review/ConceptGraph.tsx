/*
 * 文件说明：概念关系图组件。
 * 作用：服务于涨停复盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useEffect, useRef } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import * as echarts from 'echarts/core'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { GraphChart } from 'echarts/charts'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { TooltipComponent, LegendComponent } from 'echarts/components'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { CanvasRenderer } from 'echarts/renderers'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import type { Stock } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

echarts.use([GraphChart, TooltipComponent, LegendComponent, CanvasRenderer]);

interface ConceptGraphProps {
  stocks: Stock[];
  onNodeClick?: (name: string, type: 'concept' | 'stock') => void;
}

type GraphNode = {
  id: string;
  name: string;
  category: number;
  symbolSize: number;
  value?: number;
  x?: number;
  y?: number;
  itemStyle?: Record<string, unknown>;
  label?: Record<string, unknown>;
};

type GraphLink = {
  source: string;
  target: string;
};

const MAX_STOCKS = 90; // 声明 MAX STOCKS 变量，保存后续逻辑反复要使用的中间结果。
const MAX_CONCEPTS = 36; // 声明 MAX CONCEPTS 变量，保存后续逻辑反复要使用的中间结果。

function buildGraphData(stocks: Stock[]): { nodes: GraphNode[]; links: GraphLink[] } { // 定义 buildGraphData 函数，把当前这段处理逻辑封装成可复用入口。
  const displayStocks = stocks.slice(0, MAX_STOCKS); // 声明 display Stocks 变量，保存后续逻辑反复要使用的中间结果。
  const conceptFreq = new Map<string, number>(); // 声明 concept Freq 变量，保存后续逻辑反复要使用的中间结果。

  displayStocks.forEach((stock) => {
    stock.concepts.slice(0, 3).forEach((concept) => {
      if (!concept) return; // 判断当前条件是否成立，再决定是否进入后续处理分支。
      conceptFreq.set(concept, (conceptFreq.get(concept) || 0) + 1);
    });
  });

  const rankedConcepts = [...conceptFreq.entries()]
    .sort((a, b) => b[1] - a[1]) // 按当前比较规则重新排序列表，控制界面最终的展示顺序。
    .slice(0, MAX_CONCEPTS);
  const conceptSet = new Set(rankedConcepts.map(([name]) => name)); // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
  const conceptIndex = new Map<string, number>(); // 声明 concept Index 变量，保存后续逻辑反复要使用的中间结果。

  const conceptRadius =
    rankedConcepts.length <= 12 ? 220 : rankedConcepts.length <= 24 ? 300 : 360;

  const conceptNodes: GraphNode[] = rankedConcepts.map(([concept, count], index) => { // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
    const angle = (index / Math.max(1, rankedConcepts.length)) * Math.PI * 2; // 声明 angle 变量，保存后续逻辑反复要使用的中间结果。
    conceptIndex.set(concept, index);
    return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      id: `concept-${concept}`,
      name: concept,
      category: 0,
      symbolSize: Math.min(46, 16 + count * 1.8),
      value: count,
      x: Math.cos(angle) * conceptRadius,
      y: Math.sin(angle) * conceptRadius,
      itemStyle: {
        color: '#f2b702',
        borderColor: '#9a7300',
        borderWidth: 1,
      },
      label: {
        show: true,
        fontSize: 12,
        fontWeight: 700,
        color: '#e7e5e4',
      },
    };
  });

  const stockNodes: GraphNode[] = []; // 声明 stock Nodes: Graph Node[] 变量，保存后续逻辑反复要使用的中间结果。
  const links: GraphLink[] = []; // 声明 links: Graph Link[] 变量，保存后续逻辑反复要使用的中间结果。

  displayStocks.forEach((stock, index) => {
    const relatedConcepts = stock.concepts
      .filter((concept) => conceptSet.has(concept)) // 按当前条件过滤列表，只保留后续界面需要展示的那部分数据。
      .slice(0, 2);
    if (relatedConcepts.length === 0) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    const primaryConcept = relatedConcepts[0]; // 声明 primary Concept 变量，保存后续逻辑反复要使用的中间结果。
    const primaryIndex = conceptIndex.get(primaryConcept); // 声明 primary Index 变量，保存后续逻辑反复要使用的中间结果。
    const anchor = primaryIndex !== undefined ? conceptNodes[primaryIndex] : null; // 声明 anchor 变量，保存后续逻辑反复要使用的中间结果。
    const seed = Number.parseInt(stock.code.slice(-3), 10) || index + 1; // 声明 seed 变量，保存后续逻辑反复要使用的中间结果。
    const jitterX = ((seed % 19) - 9) * 7; // 声明 jitter X 变量，保存后续逻辑反复要使用的中间结果。
    const jitterY = ((seed % 23) - 11) * 7; // 声明 jitter Y 变量，保存后续逻辑反复要使用的中间结果。

    stockNodes.push({
      id: `stock-${stock.code}`,
      name: stock.name,
      category: 1,
      symbolSize: 11,
      value: stock.limitPct,
      x: (anchor?.x || 0) + jitterX,
      y: (anchor?.y || 0) + jitterY,
      itemStyle: {
        color: '#ff5c5c',
        borderColor: '#521f1f',
        borderWidth: 1,
      },
      label: {
        show: false,
        color: '#f3f4f6',
        fontSize: 10,
      },
    });

    relatedConcepts.forEach((concept) => {
      links.push({
        source: `concept-${concept}`,
        target: `stock-${stock.code}`,
      });
    });
  });

  return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    nodes: [...conceptNodes, ...stockNodes],
    links,
  };
}

const ConceptGraph: React.FC<ConceptGraphProps> = ({ stocks, onNodeClick }) => {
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
    const chart = chartInstance.current; // 声明 chart 变量，保存后续逻辑反复要使用的中间结果。
    if (!chart || !onNodeClick) return; // 判断当前条件是否成立，再决定是否进入后续处理分支。

    const handler = (params: any) => { // 定义 handler 这段可复用处理逻辑，集中处理当前组件的业务行为。
      if (params.dataType !== 'node') return; // 判断当前条件是否成立，再决定是否进入后续处理分支。
      const type = params.data.category === 0 ? 'concept' : 'stock'; // 声明 type 变量，保存后续逻辑反复要使用的中间结果。
      onNodeClick(params.name, type);
    };

    chart.on('click', handler);
    return () => {
      chart.off('click', handler);
    };
  }, [onNodeClick]);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    const chart = chartInstance.current; // 声明 chart 变量，保存后续逻辑反复要使用的中间结果。
    if (!chart) return; // 判断当前条件是否成立，再决定是否进入后续处理分支。
    if (stocks.length === 0) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      chart.clear();
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    const { nodes, links } = buildGraphData(stocks); // 声明 { nodes, links } 变量，保存后续逻辑反复要使用的中间结果。
    chart.setOption( // 更新 Option 对应的组件状态，驱动界面内容或交互反馈同步变化。
      {
        backgroundColor: '#f6efdf',
        tooltip: {
          trigger: 'item',
          backgroundColor: '#f4ebda',
          borderColor: '#374151',
          borderWidth: 1,
          textStyle: { color: '#e5e7eb' },
          formatter: (params: any) => {
            if (params.dataType !== 'node') return ''; // 判断当前条件是否成立，再决定是否进入后续处理分支。
            if (params.data.category === 0) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
              return `概念: ${params.name}<br/>关联个股: ${params.data.value ?? 0}`; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
            }
            return `个股: ${params.name}<br/>涨幅: ${Number(params.data.value || 0).toFixed(2)}%`; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
          },
        },
        legend: {
          top: 8,
          data: [{ name: '核心概念' }, { name: '涨停个股' }],
          textStyle: { color: '#9ca3af', fontSize: 12 },
        },
        series: [
          {
            type: 'graph',
            layout: 'force',
            data: nodes,
            links,
            categories: [{ name: '核心概念' }, { name: '涨停个股' }],
            roam: true,
            draggable: true,
            label: {
              show: true,
              position: 'right',
              color: '#d1d5db',
              fontSize: 10,
            },
            labelLayout: {
              hideOverlap: true,
              moveOverlap: 'shiftY',
            },
            force: {
              repulsion: [280, 560],
              edgeLength: [70, 190],
              gravity: 0.08,
              friction: 0.25,
            },
            lineStyle: {
              color: '#4b5563',
              width: 1.1,
              curveness: 0.18,
              opacity: 0.55,
            },
            emphasis: {
              focus: 'adjacency',
              lineStyle: {
                width: 2.4,
                opacity: 0.95,
              },
              label: {
                show: true,
                fontSize: 12,
              },
            },
            blur: {
              label: {
                opacity: 0.25,
              },
              lineStyle: {
                opacity: 0.12,
              },
            },
          },
        ],
        animationDuration: 900,
        animationEasingUpdate: 'cubicOut',
      },
      true,
    );
  }, [stocks]);

  return (
    <div className="bg-[#f8f2e4] border border-[#3b2e21] rounded-sm flex flex-col h-full shadow-sm">
      <div className="flex items-center justify-between px-3 py-2 border-b border-[#3b2e21] bg-[#f6efdf]/50">
        <span className="text-xs font-bold text-gray-300 tracking-wide">产业链知识图谱</span>
        <span className="text-[10px] text-gray-600">clustered force layout</span>
      </div>
      <div ref={chartRef} className="flex-1 min-h-[420px]" />
    </div>
  );
};

export default ConceptGraph;

