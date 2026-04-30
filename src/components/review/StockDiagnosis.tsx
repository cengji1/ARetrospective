/*
 * 文件说明：个股诊断组件。
 * 作用：服务于涨停复盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useEffect, useMemo, useRef, useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import * as echarts from 'echarts/core'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { RadarChart } from 'echarts/charts'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { TooltipComponent } from 'echarts/components'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { CanvasRenderer } from 'echarts/renderers'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import type { Stock, StockAiDiagnosis } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { generateDiagnosis } from '../../mocks/marketEcoData'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { shouldUseMock } from '../../services/apiClient'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { fetchStockDiagnosis } from '../../services/diagnosisService'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

echarts.use([RadarChart, TooltipComponent, CanvasRenderer]);

interface StockDiagnosisProps {
  stock: Stock;
  date: string;
}

const DIMENSION_LABELS = [
  '\u60c5\u7eea',
  '\u8d44\u91d1',
  '\u8d8b\u52bf',
  '\u677f\u5757',
  '\u98ce\u53e3',
  '\u5730\u4f4d',
];

function buildMockDiagnosis(stock: Stock, date: string): StockAiDiagnosis { // 定义 buildMockDiagnosis 函数，把当前这段处理逻辑封装成可复用入口。
  const diagnosis = generateDiagnosis(stock); // 声明 diagnosis 变量，保存后续逻辑反复要使用的中间结果。
  return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    requestedDate: date,
    actualDate: date,
    code: stock.code,
    name: stock.name,
    mode: 'rules_only',
    engineLabel: '\u89c4\u5219\u5f15\u64ce v2',
    score: diagnosis.score,
    localConfidence: 0.62,
    confidence: 0.62,
    canSearchWeb: false,
    webSearchUsed: false,
    llmUsed: false,
    abstain: true,
    dimensions: diagnosis.dimensions,
    tags: [],
    comment: diagnosis.comment,
    llmSummary: diagnosis.comment,
    bullCase: '',
    bearCase: '',
    catalysts: [],
    risks: [],
    evidenceIds: [],
    evidence: [],
    updatedAt: '',
  };
}

function getScoreTone(score: number): { // 定义 getScoreTone 函数，把当前这段处理逻辑封装成可复用入口。
  textClassName: string;
  barColor: string;
  badgeClassName: string;
} {
  if (score >= 80) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      textClassName: 'text-[#8f3013]',
      barColor: '#b91c1c',
      badgeClassName: 'bg-[#fff1e6] text-[#8f3013]',
    };
  }

  if (score >= 60) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      textClassName: 'text-[#b45309]',
      barColor: '#d97706',
      badgeClassName: 'bg-[#fff7df] text-[#9a6700]',
    };
  }

  return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    textClassName: 'text-[#4b5563]',
    barColor: '#6b7280',
    badgeClassName: 'bg-[#f2f4f7] text-[#4b5563]',
  };
}

const StockDiagnosisCard: React.FC<StockDiagnosisProps> = ({ stock, date }) => {
  const chartRef = useRef<HTMLDivElement>(null); // 保存 chartRef 引用，让组件在多次渲染之间复用同一份可变对象。
  const chartInstance = useRef<echarts.ECharts | null>(null); // 保存 chartInstance 引用，让组件在多次渲染之间复用同一份可变对象。
  const [diagnosis, setDiagnosis] = useState<StockAiDiagnosis | null>(null); // 声明 diagnosis 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [loading, setLoading] = useState(false); // 声明 loading 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [error, setError] = useState(''); // 声明 error 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [isDesktop, setIsDesktop] = useState( // 声明 isDesktop 状态，用来驱动当前组件对应的界面数据和交互结果。
    () => typeof window === 'undefined' || window.innerWidth >= 1024,
  );
  const [showRadar, setShowRadar] = useState(false); // 声明 showRadar 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [showAllDimensions, setShowAllDimensions] = useState(false); // 声明 showAllDimensions 状态，用来驱动当前组件对应的界面数据和交互结果。

  const fallbackDiagnosis = useMemo(() => buildMockDiagnosis(stock, date), [date, stock]); // 缓存 fallbackDiagnosis 这份派生结果，避免每次渲染都重复执行相同计算。
  const activeDiagnosis = diagnosis ?? fallbackDiagnosis; // 声明 active Diagnosis 变量，保存后续逻辑反复要使用的中间结果。
  const scoreTone = getScoreTone(activeDiagnosis.score); // 声明 score Tone 变量，保存后续逻辑反复要使用的中间结果。
  const dimensionItems = [
    { label: '\u60c5\u7eea', value: activeDiagnosis.dimensions.emotion },
    { label: '\u8d44\u91d1', value: activeDiagnosis.dimensions.money },
    { label: '\u8d8b\u52bf', value: activeDiagnosis.dimensions.trend },
    { label: '\u677f\u5757', value: activeDiagnosis.dimensions.sector },
    { label: '\u98ce\u53e3', value: activeDiagnosis.dimensions.hotspot },
    { label: '\u5730\u4f4d', value: activeDiagnosis.dimensions.position },
  ];
  const visibleDimensions =
    isDesktop || showAllDimensions ? dimensionItems : dimensionItems.slice(0, 3);
  const hiddenDimensionCount = Math.max(0, dimensionItems.length - visibleDimensions.length); // 声明 hidden Dimension Count 变量，保存后续逻辑反复要使用的中间结果。
  const showRadarPanel = isDesktop || showRadar; // 声明 show Radar Panel 变量，保存后续逻辑反复要使用的中间结果。

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    const updateViewport = () => { // 定义 updateViewport 这段可复用处理逻辑，集中处理当前组件的业务行为。
      setIsDesktop(window.innerWidth >= 1024); // 更新 Is Desktop 对应的组件状态，驱动界面内容或交互反馈同步变化。
    };

    updateViewport();
    window.addEventListener('resize', updateViewport); // 绑定浏览器事件监听，让组件可以响应外部交互或环境变化。
    return () => {
      window.removeEventListener('resize', updateViewport); // 移除前面绑定的浏览器事件监听，避免组件卸载后残留副作用。
    };
  }, []);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    setShowRadar(false); // 更新 Show Radar 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setShowAllDimensions(false); // 更新 Show All Dimensions 对应的组件状态，驱动界面内容或交互反馈同步变化。
  }, [stock.code, date]);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (!showRadarPanel || !chartRef.current) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return undefined; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    chartInstance.current = echarts.init(chartRef.current);
    const handleResize = () => chartInstance.current?.resize(); // 声明 handle Resize 变量，保存后续逻辑反复要使用的中间结果。
    window.addEventListener('resize', handleResize); // 绑定浏览器事件监听，让组件可以响应外部交互或环境变化。
    return () => {
      window.removeEventListener('resize', handleResize); // 移除前面绑定的浏览器事件监听，避免组件卸载后残留副作用。
      chartInstance.current?.dispose();
      chartInstance.current = null;
    };
  }, [showRadarPanel]);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    let disposed = false; // 声明 disposed 变量，用来在后续分支处理中逐步更新这份临时结果。
    setDiagnosis(null); // 更新 Diagnosis 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setError(''); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。

    if (shouldUseMock()) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      setDiagnosis(buildMockDiagnosis(stock, date)); // 更新 Diagnosis 对应的组件状态，驱动界面内容或交互反馈同步变化。
      return () => {
        disposed = true;
      };
    }

    setLoading(true); // 更新 Loading 对应的组件状态，驱动界面内容或交互反馈同步变化。
    fetchStockDiagnosis(date, stock.code)
      .then((data) => {
        if (disposed) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
        }
        setDiagnosis(data); // 更新 Diagnosis 对应的组件状态，驱动界面内容或交互反馈同步变化。
      })
      .catch((err) => {
        if (disposed) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
        }
        const message =
          err instanceof Error ? err.message : '\u8bca\u65ad\u670d\u52a1\u6682\u4e0d\u53ef\u7528';
        setError(message); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
        setDiagnosis(buildMockDiagnosis(stock, date)); // 更新 Diagnosis 对应的组件状态，驱动界面内容或交互反馈同步变化。
      })
      .finally(() => {
        if (!disposed) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setLoading(false); // 更新 Loading 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      });

    return () => {
      disposed = true;
    };
  }, [date, stock]);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (!showRadarPanel || !chartInstance.current) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    const { dimensions } = activeDiagnosis; // 声明 { dimensions } 变量，保存后续逻辑反复要使用的中间结果。
    const values = [
      dimensions.emotion,
      dimensions.money,
      dimensions.trend,
      dimensions.sector,
      dimensions.hotspot,
      dimensions.position,
    ];

    chartInstance.current.setOption({ // 更新 Option 对应的组件状态，驱动界面内容或交互反馈同步变化。
      radar: {
        indicator: DIMENSION_LABELS.map((name) => ({ name, max: 100 })), // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
        shape: 'polygon',
        radius: '66%',
        axisName: {
          color: '#6b563f',
          fontSize: 10,
        },
        axisLine: { lineStyle: { color: '#d9c7ac' } },
        splitLine: { lineStyle: { color: '#eadfcf' } },
        splitArea: { areaStyle: { color: ['transparent'] } },
      },
      tooltip: {
        backgroundColor: '#fffaf2',
        borderColor: '#d9c7ac',
        textStyle: { color: '#2f2318', fontSize: 11 },
      },
      series: [
        {
          type: 'radar',
          data: [
            {
              value: values,
              name: stock.name,
              areaStyle: {
                color:
                  activeDiagnosis.mode === 'longcat_enhanced'
                    ? 'rgba(16, 185, 129, 0.16)'
                    : 'rgba(180, 83, 9, 0.18)',
              },
              lineStyle: {
                color:
                  activeDiagnosis.mode === 'longcat_enhanced' ? '#059669' : '#b45309',
                width: 2,
              },
              itemStyle: {
                color:
                  activeDiagnosis.mode === 'longcat_enhanced' ? '#059669' : '#b45309',
              },
            },
          ],
          animationDuration: 800,
        },
      ],
    });
  }, [activeDiagnosis, stock.name, showRadarPanel]);

  const confidenceLabel = `${Math.round(activeDiagnosis.confidence * 100)}%`; // 声明 confidence Label 变量，保存后续逻辑反复要使用的中间结果。
  const modeLabel =
    activeDiagnosis.mode === 'longcat_enhanced'
      ? '\u589e\u5f3a\u8bca\u65ad'
      : activeDiagnosis.llmUsed
        ? '\u6a21\u578b\u8f85\u52a9'
        : '\u672c\u5730\u89c4\u5219';
  const evidenceLabel = activeDiagnosis.webSearchUsed
    ? `\u7f51\u9875\u8bc1\u636e ${activeDiagnosis.evidence.length} \u6761`
    : activeDiagnosis.llmUsed
      ? '\u6a21\u578b\u589e\u5f3a'
      : '\u672c\u5730\u89c4\u5219';
  return (
    <div className="rounded-[24px] border border-[#dbc8ad] bg-[#fbf6ed] p-4 shadow-[0_16px_40px_rgba(56,35,20,0.08)]">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <span className="inline-flex rounded-full bg-[#f6ead5] p-2 text-[#8f3013]">
            <Icons.Sparkles size={16} />
          </span>
          <div>
            <div className="text-[11px] font-medium tracking-[0.18em] text-[#a38363]">
              {'AI \u8bca\u65ad'}
            </div>
            <div className="mt-1 text-sm font-semibold text-[#2f2318]">
              {'\u5f3a\u5f31\u7ed3\u6784\u8bc4\u5206'}
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-full border border-[#ead9bf] bg-[#fffaf2] px-3 py-1 text-[11px] text-[#7a5838]">
            {activeDiagnosis.engineLabel || 'AI'}
          </span>
          <span className={`rounded-full px-3 py-1 text-[11px] ${scoreTone.badgeClassName}`}>
            {modeLabel}
          </span>
        </div>
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-[160px_minmax(0,1fr)]">
        {showRadarPanel ? (
          <div className="rounded-[20px] bg-[radial-gradient(circle_at_top,rgba(255,255,255,0.85),transparent_55%),#f7efdf] p-2">
            <div ref={chartRef} className="h-[124px] w-full sm:h-[152px]" />
          </div>
        ) : (
          <button
            type="button"
            onClick={() => setShowRadar(true)} // 更新 Show Radar 对应的组件状态，驱动界面内容或交互反馈同步变化。
            className="rounded-[20px] border border-[#ead9bf] bg-[#fffaf2] px-4 py-3 text-left lg:hidden"
          >
            <div className="flex items-center justify-between gap-3">
              <div>
                <div className="text-[11px] font-medium tracking-[0.18em] text-[#a38363]">
                  雷达图
                </div>
                <div className="mt-1 text-sm font-semibold text-[#2f2318]">
                  点击展开六维结构
                </div>
              </div>
              <span className="rounded-full border border-[#d9c7ac] bg-[#f8efdf] p-2 text-[#7a5838]">
                <Icons.ChevronDown size={14} />
              </span>
            </div>
          </button>
        )}

        <div className="min-w-0">
          <div className="flex flex-wrap items-end gap-4">
            <div>
              <div className="text-[11px] text-[#8d7458]">{'\u7efc\u5408\u8bc4\u5206'}</div>
              <div
                className={`mt-1 font-mono text-[38px] font-semibold leading-none ${scoreTone.textClassName}`}
              >
                {activeDiagnosis.score}
              </div>
            </div>

            <div className="min-w-[180px] flex-1">
              <div className="flex items-center justify-between text-[11px] text-[#8d7458]">
                <span>{`\u53ef\u4fe1\u5ea6 ${confidenceLabel}`}</span>
                <span>{loading ? '\u8bca\u65ad\u66f4\u65b0\u4e2d' : evidenceLabel}</span>
              </div>
              <div className="mt-2 h-2.5 overflow-hidden rounded-full bg-[#eadfcf]">
                <div
                  className="h-full rounded-full transition-all duration-500"
                  style={{
                    width: `${activeDiagnosis.score}%`,
                    backgroundColor: scoreTone.barColor,
                  }}
                />
              </div>
            </div>
          </div>

          {activeDiagnosis.tags.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-2">
              {activeDiagnosis.tags.slice(0, 4).map((tag) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                <span
                  key={tag}
                  className="rounded-full border border-[#ead9bf] bg-[#fffaf2] px-3 py-1 text-[11px] text-[#7a5838]"
                >
                  {tag}
                </span>
              ))}
            </div>
          )}

          <div className="mt-4 grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
            {visibleDimensions.map((item) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
              <div
                key={item.label}
                className="rounded-[16px] border border-[#ead9bf] bg-[#fffaf2] px-3 py-3"
              >
                <div className="text-[11px] text-[#8d7458]">{item.label}</div>
                <div className="mt-1 font-mono text-lg font-semibold text-[#2f2318]">
                  {item.value}
                </div>
                <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-[#eadfcf]">
                  <div
                    className="h-full rounded-full bg-[#b45309]"
                    style={{ width: `${item.value}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
          {!isDesktop && hiddenDimensionCount > 0 ? (
            <button
              type="button"
              onClick={() => setShowAllDimensions((value) => !value)} // 更新 Show All Dimensions 对应的组件状态，驱动界面内容或交互反馈同步变化。
              className="mt-3 inline-flex items-center gap-1 rounded-full border border-[#d9c7ac] bg-[#f8efdf] px-3 py-1 text-[11px] text-[#7a5838]"
            >
              {showAllDimensions ? '收起维度' : `展开剩余 ${hiddenDimensionCount} 维`}
              <Icons.ChevronDown
                size={12}
                className={`transition-transform ${showAllDimensions ? 'rotate-180' : ''}`}
              />
            </button>
          ) : null}

          <div className="mt-3 text-[13px] leading-6 text-[#4d3a2a]">
            {activeDiagnosis.llmSummary || activeDiagnosis.comment}
          </div>

          {activeDiagnosis.risks[0] && (
            <div className="mt-3 rounded-[16px] border border-[#f2d4b6] bg-[#fff3e4] px-3 py-3 text-[12px] leading-5 text-[#8f3013]">
              {`\u98ce\u9669\u63d0\u793a\uff1a${activeDiagnosis.risks[0]}`}
            </div>
          )}

          {error && (
            <div className="mt-3 text-[11px] text-[#8d7458]">
              {`\u5df2\u56de\u9000\u5230\u672c\u5730\u89c4\u5219\uff1a${error}`}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default StockDiagnosisCard;
