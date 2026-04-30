/*
 * 文件说明：性能测试页面容器页面。
 * 作用：负责组装页面级组件、请求数据并承接导航进入后的主要业务视图。
 */

import React, { useEffect, useMemo, useRef, useState } from 'react'; // 引入页面状态、缓存计算和副作用能力。
import NavBar from '../components/common/NavBar'; // 顶部导航。
import SubNavBar from '../components/common/SubNavBar'; // 性能测试模式切换标签。
import DashboardCard from '../components/common/DashboardCard'; // 统一卡片容器。
import { Icons } from '../components/common/Icons'; // 图标集合。
import { fetchSystemStatus } from '../services/systemService'; // 获取系统状态，用于读取最新同步日期。
import {
  DEFAULT_CONCURRENCY_ENDPOINT_KEYS,
  DEFAULT_LATENCY_ENDPOINT_KEYS,
  PERFORMANCE_ENDPOINT_OPTIONS,
  runPerformanceTest,
  type PerformanceBenchmarkItem,
  type PerformanceSectionResult,
  type PerformanceSuiteResult,
} from '../services/performanceTestService';
import { formatLocalDate } from '../utils/date'; // 生成默认测试日期。

function clamp(value: number, min: number, max: number): number { // 限制数字输入在允许范围内。
  if (Number.isNaN(value)) return min;
  return Math.max(min, Math.min(max, value));
}

function formatMs(value: number | null | undefined): string {
  if (value === null || value === undefined) return '-';
  return value.toFixed(1);
}

function formatPercent(value: number | null | undefined): string {
  if (value === null || value === undefined) return '-';
  return `${value.toFixed(1)}%`;
}

function toggleKey(keys: string[], key: string): string[] {
  return keys.includes(key)
    ? keys.filter((item) => item !== key)
    : [...keys, key];
}

function buildLatencyMarkdown(section: PerformanceSectionResult): string { // 把时延测试结果整理成论文可用 Markdown 表格。
  const header = [
    '接口名称',
    '平均(ms)',
    '最小(ms)',
    '最大(ms)',
    '成功',
    '失败',
    '成功率',
    '评级',
  ];
  const rows = section.items.map((item) => [
    item.name,
    formatMs(item.averageMs),
    formatMs(item.minMs),
    formatMs(item.maxMs),
    String(item.success),
    String(item.failed),
    formatPercent(item.successRate),
    item.rating || '-',
  ]);

  return [
    `表5-1 响应时间测试结果（每接口连续${section.repeatCount || 0}次）`,
    '',
    `| ${header.join(' | ')} |`,
    `| ${header.map(() => '---').join(' | ')} |`,
    ...rows.map((row) => `| ${row.join(' | ')} |`),
    `| 全接口平均 | ${formatMs(section.overallAverageMs)} | - | - | ${section.totalSuccess} | ${section.totalFailed} | ${formatPercent(section.totalRequests > 0 ? (section.totalSuccess / section.totalRequests) * 100 : 0)} | - |`,
  ].join('\n');
}

function buildConcurrencyMarkdown(section: PerformanceSectionResult): string { // 把并发测试结果整理成论文可用 Markdown 表格。
  const header = [
    '接口名称',
    '成功',
    '失败',
    '成功率',
    '平均(ms)',
    '最大(ms)',
  ];
  const rows = section.items.map((item) => [
    item.name,
    String(item.success),
    String(item.failed),
    formatPercent(item.successRate),
    formatMs(item.averageMs),
    formatMs(item.maxMs),
  ]);

  return [
    `表5-2 并发处理能力测试结果（${section.concurrency || 0}并发用户）`,
    '',
    `| ${header.join(' | ')} |`,
    `| ${header.map(() => '---').join(' | ')} |`,
    ...rows.map((row) => `| ${row.join(' | ')} |`),
    `| 整体 | ${section.totalSuccess} | ${section.totalFailed} | ${formatPercent(section.totalRequests > 0 ? (section.totalSuccess / section.totalRequests) * 100 : 0)} | ${formatMs(section.overallAverageMs)} | - |`,
  ].join('\n');
}

function buildMarkdownReport(result: PerformanceSuiteResult | null): string { // 汇总整套性能测试结果为报告文本。
  if (!result) {
    return '';
  }

  const blocks = [
    `测试时间：${result.executedAt}`,
    `测试目标日期：${result.targetDate}`,
    `测试基地址：${result.baseUrl}`,
    '',
    '5.4.1 响应时间测试',
    result.latency
      ? `本次测试对 ${result.latency.endpointCount} 个接口分别连续请求 ${result.latency.repeatCount || 0} 次，得到全接口平均响应时间 ${formatMs(result.latency.overallAverageMs)}ms。`
      : '本次未执行响应时间测试。',
    '',
  ];

  if (result.latency) {
    blocks.push(buildLatencyMarkdown(result.latency), '');
  }

  blocks.push(
    '5.4.2 并发处理能力测试',
    result.concurrency
      ? `本次测试以 ${result.concurrency.concurrency || 0} 并发用户访问 ${result.concurrency.endpointCount} 个核心接口，整体成功率 ${formatPercent(result.concurrency.totalRequests > 0 ? (result.concurrency.totalSuccess / result.concurrency.totalRequests) * 100 : 0)}，全接口平均响应时间 ${formatMs(result.concurrency.overallAverageMs)}ms。`
      : '本次未执行并发处理能力测试。',
  );

  if (result.concurrency) {
    blocks.push('', buildConcurrencyMarkdown(result.concurrency));
  }

  return blocks.join('\n');
}

const PerformanceResultTable: React.FC<{
  title: string;
  icon: React.FC<{ size?: number; className?: string }>;
  items: PerformanceBenchmarkItem[];
  showRating?: boolean;
}> = ({ title, icon, items, showRating = false }) => (
  <DashboardCard title={title} icon={icon} className="min-h-[420px]">
    <div className="h-full overflow-auto custom-scrollbar">
      <table className="min-w-[980px] w-full text-left border-collapse text-xs">
        <thead>
          <tr className="border-b border-[#eadfcb] text-gray-500">
            <th className="py-2 pr-3 font-normal">接口名称</th>
            <th className="py-2 pr-3 font-normal">路径</th>
            <th className="py-2 pr-3 font-normal text-right">平均(ms)</th>
            <th className="py-2 pr-3 font-normal text-right">最小(ms)</th>
            <th className="py-2 pr-3 font-normal text-right">最大(ms)</th>
            <th className="py-2 pr-3 font-normal text-right">成功</th>
            <th className="py-2 pr-3 font-normal text-right">失败</th>
            <th className="py-2 pr-3 font-normal text-right">成功率</th>
            {showRating && <th className="py-2 pr-3 font-normal">评级</th>}
            <th className="py-2 font-normal">异常样本</th>
          </tr>
        </thead>
        <tbody>
          {items.length === 0 && (
            <tr>
              <td
                colSpan={showRating ? 10 : 9}
                className="py-6 text-center text-gray-500"
              >
                暂无测试结果
              </td>
            </tr>
          )}
          {items.map((item) => (
            <tr key={item.key} className="border-b border-[#eadfcb]/60 align-top">
              <td className="py-2 pr-3 text-gray-200">{item.name}</td>
              <td className="py-2 pr-3 font-mono text-[11px] text-gray-500">{item.path}</td>
              <td className="py-2 pr-3 text-right font-mono text-gray-300">{formatMs(item.averageMs)}</td>
              <td className="py-2 pr-3 text-right font-mono text-gray-300">{formatMs(item.minMs)}</td>
              <td className="py-2 pr-3 text-right font-mono text-gray-300">{formatMs(item.maxMs)}</td>
              <td className="py-2 pr-3 text-right font-mono text-green-500">{item.success}</td>
              <td className="py-2 pr-3 text-right font-mono text-red-500">{item.failed}</td>
              <td className="py-2 pr-3 text-right font-mono text-gray-300">{formatPercent(item.successRate)}</td>
              {showRating && (
                <td className="py-2 pr-3">
                  <span
                    className={`inline-flex rounded border px-2 py-0.5 text-[11px] ${
                      item.rating === '优秀'
                        ? 'border-green-700 bg-green-900/20 text-green-300'
                        : item.rating === '良好'
                          ? 'border-blue-700 bg-blue-900/20 text-blue-300'
                          : item.rating === '一般'
                            ? 'border-yellow-700 bg-yellow-900/20 text-yellow-300'
                            : 'border-red-700 bg-red-900/20 text-red-300'
                    }`}
                  >
                    {item.rating || '-'}
                  </span>
                </td>
              )}
              <td className="py-2 text-[11px] text-gray-500">
                {item.errorSamples.length > 0 ? item.errorSamples.join(' / ') : '-'}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  </DashboardCard>
);

const PerformanceTestPage: React.FC<{ onSearchClick?: () => void }> = ({
  onSearchClick,
}) => {
  const [targetDate, setTargetDate] = useState(formatLocalDate()); // 本次测试针对的业务日期。
  const [lastSyncDate, setLastSyncDate] = useState(''); // 最近一次系统同步日期，用于提示测试基线。
  const [repeatCount, setRepeatCount] = useState(10); // 时延测试每个接口重复次数。
  const [concurrency, setConcurrency] = useState(10); // 并发测试的并发用户数。
  const [sentimentDays, setSentimentDays] = useState(10); // 情绪接口回溯天数。
  const [marketHistoryDays, setMarketHistoryDays] = useState(20); // 市场历史接口回溯天数。
  const [newsLimit, setNewsLimit] = useState(20); // 新闻接口拉取条数。
  const [latencyEndpoints, setLatencyEndpoints] = useState<string[]>(DEFAULT_LATENCY_ENDPOINT_KEYS); // 参与时延测试的接口集合。
  const [concurrencyEndpoints, setConcurrencyEndpoints] = useState<string[]>(DEFAULT_CONCURRENCY_ENDPOINT_KEYS); // 参与并发测试的接口集合。
  const [loadingDefaults, setLoadingDefaults] = useState(true); // 初始参数加载状态。
  const [runningMode, setRunningMode] = useState<'latency' | 'concurrency' | 'full' | ''>(''); // 当前正在执行的测试模式。
  const [error, setError] = useState(''); // 页面错误提示。
  const [message, setMessage] = useState(''); // 页面成功或状态提示。
  const [result, setResult] = useState<PerformanceSuiteResult | null>(null); // 最近一次测试的完整结果。
  const controllerRef = useRef<AbortController | null>(null); // 保存当前测试请求的取消控制器。

  useEffect(() => {
    let cancelled = false;
    const loadDefaults = async () => { // 初始化时用系统状态填充默认测试日期。
      setLoadingDefaults(true);
      try {
        const status = await fetchSystemStatus();
        if (cancelled) return;
        const resolvedDate = status.lastSyncDate || formatLocalDate();
        setLastSyncDate(status.lastSyncDate || '');
        setTargetDate(resolvedDate);
      } catch {
        if (!cancelled) {
          setLastSyncDate('');
        }
      } finally {
        if (!cancelled) {
          setLoadingDefaults(false);
        }
      }
    };
    void loadDefaults();
    return () => {
      cancelled = true;
      controllerRef.current?.abort();
    };
  }, []);

  const latencyResult = result?.latency ?? null;
  const concurrencyResult = result?.concurrency ?? null;
  const markdownReport = useMemo(() => buildMarkdownReport(result), [result]);

  const handleRun = async (mode: 'latency' | 'concurrency' | 'full') => { // 按当前参数发起性能测试任务。
    controllerRef.current?.abort();
    const controller = new AbortController();
    controllerRef.current = controller;

    setRunningMode(mode);
    setError('');
    setMessage(
      mode === 'full'
        ? '后端正在执行完整性能测试，请等待全部接口完成。'
        : mode === 'latency'
          ? '后端正在执行响应时间测试。'
          : '后端正在执行并发处理能力测试。',
    );

    try {
      const payload = await runPerformanceTest(
        {
          mode,
          targetDate,
          repeatCount,
          concurrency,
          sentimentDays,
          marketHistoryDays,
          newsLimit,
          latencyEndpoints,
          concurrencyEndpoints,
        },
        { signal: controller.signal },
      );
      setResult((prev) => ({
        ...payload,
        latency: payload.latency ?? prev?.latency ?? null,
        concurrency: payload.concurrency ?? prev?.concurrency ?? null,
      }));
      setMessage('测试完成，结果已更新。');
    } catch (runError) {
      const nextError = runError instanceof Error ? runError.message : '测试执行失败';
      if (nextError.toLowerCase().includes('aborted')) {
        setMessage('测试请求已停止，后端若已开始执行可能仍在继续。');
      } else {
        setError(nextError);
      }
    } finally {
      if (controllerRef.current === controller) {
        controllerRef.current = null;
      }
      setRunningMode('');
    }
  };

  const handleStop = () => {
    controllerRef.current?.abort();
    controllerRef.current = null;
    setRunningMode('');
  };

  const handleCopy = async () => { // 复制测试报告 Markdown，便于直接贴入论文或文档。
    if (!markdownReport) return;
    try {
      await navigator.clipboard.writeText(markdownReport);
      setMessage('Markdown 结果已复制。');
    } catch {
      setError('复制失败，请手动复制下方文本。');
    }
  };

  return (
    <div className="h-full flex flex-col bg-[#efe3cf] text-[#1f1a15] overflow-hidden">
      <NavBar onSearchClick={onSearchClick} />
      <SubNavBar
        rightActions={
          <>
            <span className="flex items-center gap-1 text-[11px] text-gray-500">
              <Icons.Activity size={11} />
              {runningMode ? 'Python 测试执行中' : '等待测试'}
            </span>
            <span className="text-[11px] font-mono text-gray-500">
              目标日期 {targetDate}
            </span>
          </>
        }
      />

      <div className="flex-1 overflow-y-auto custom-scrollbar p-4">
        <div className="max-w-[1480px] mx-auto space-y-4">
          <div className="grid grid-cols-1 xl:grid-cols-[1.15fr_0.85fr] gap-4">
            <DashboardCard title="测试配置" icon={Icons.Settings} className="min-h-[320px]">
              <div className="space-y-4 text-xs">
                <div className="rounded border border-[#d9cbb2] bg-[#f6efdf] px-3 py-2 text-[11px] text-gray-500 leading-6">
                  本页采用“网页触发 + 后端 Python 真测”的方式执行测试。响应时间测试按接口连续请求，
                  并发测试由后端同时发起多个请求，结果更接近论文中的 Python 实测方法。
                </div>

                <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-3">
                  <label className="space-y-1">
                    <span className="block text-gray-500">目标日期</span>
                    <input
                      type="date"
                      value={targetDate}
                      onChange={(event) => setTargetDate(event.target.value)}
                      className="w-full bg-[#f4ebda] border border-[#3b2e21] rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-blue-500"
                    />
                  </label>
                  <label className="space-y-1">
                    <span className="block text-gray-500">响应次数</span>
                    <input
                      type="number"
                      min={1}
                      max={50}
                      value={repeatCount}
                      onChange={(event) =>
                        setRepeatCount(clamp(Number(event.target.value), 1, 50))
                      }
                      className="w-full bg-[#f4ebda] border border-[#3b2e21] rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-blue-500"
                    />
                  </label>
                  <label className="space-y-1">
                    <span className="block text-gray-500">并发用户</span>
                    <input
                      type="number"
                      min={1}
                      max={50}
                      value={concurrency}
                      onChange={(event) =>
                        setConcurrency(clamp(Number(event.target.value), 1, 50))
                      }
                      className="w-full bg-[#f4ebda] border border-[#3b2e21] rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-blue-500"
                    />
                  </label>
                  <label className="space-y-1">
                    <span className="block text-gray-500">情绪历史天数</span>
                    <input
                      type="number"
                      min={1}
                      max={60}
                      value={sentimentDays}
                      onChange={(event) =>
                        setSentimentDays(clamp(Number(event.target.value), 1, 60))
                      }
                      className="w-full bg-[#f4ebda] border border-[#3b2e21] rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-blue-500"
                    />
                  </label>
                  <label className="space-y-1">
                    <span className="block text-gray-500">趋势历史天数</span>
                    <input
                      type="number"
                      min={5}
                      max={90}
                      value={marketHistoryDays}
                      onChange={(event) =>
                        setMarketHistoryDays(clamp(Number(event.target.value), 5, 90))
                      }
                      className="w-full bg-[#f4ebda] border border-[#3b2e21] rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-blue-500"
                    />
                  </label>
                  <label className="space-y-1">
                    <span className="block text-gray-500">新闻条数</span>
                    <input
                      type="number"
                      min={1}
                      max={100}
                      value={newsLimit}
                      onChange={(event) =>
                        setNewsLimit(clamp(Number(event.target.value), 1, 100))
                      }
                      className="w-full bg-[#f4ebda] border border-[#3b2e21] rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-blue-500"
                    />
                  </label>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <button
                    onClick={() => void handleRun('full')}
                    disabled={Boolean(runningMode) || !targetDate}
                    className="px-3 py-2 rounded bg-[#b72914] text-[#fff4e8] hover:bg-[#a32211] disabled:opacity-60 transition-colors"
                  >
                    一键跑完整测试
                  </button>
                  <button
                    onClick={() => void handleRun('latency')}
                    disabled={Boolean(runningMode) || !targetDate}
                    className="px-3 py-2 rounded border border-[#3b2e21] text-gray-200 hover:border-blue-500 hover:text-white disabled:opacity-60 transition-colors"
                  >
                    只跑响应时间
                  </button>
                  <button
                    onClick={() => void handleRun('concurrency')}
                    disabled={Boolean(runningMode) || !targetDate}
                    className="px-3 py-2 rounded border border-[#3b2e21] text-gray-200 hover:border-blue-500 hover:text-white disabled:opacity-60 transition-colors"
                  >
                    只跑并发测试
                  </button>
                  <button
                    onClick={handleStop}
                    disabled={!runningMode}
                    className="px-3 py-2 rounded border border-red-700 text-red-300 hover:bg-red-900/20 disabled:opacity-50 transition-colors"
                  >
                    停止等待
                  </button>
                  <button
                    onClick={() => {
                      if (lastSyncDate) {
                        setTargetDate(lastSyncDate);
                      }
                    }}
                    disabled={!lastSyncDate || Boolean(runningMode)}
                    className="px-3 py-2 rounded border border-[#3b2e21] text-gray-500 hover:text-white hover:border-blue-500 disabled:opacity-50 transition-colors"
                  >
                    使用最后同步日
                  </button>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-[11px]">
                  <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2">
                    <div className="text-gray-500">最后同步日期</div>
                    <div className="font-mono text-gray-300">
                      {loadingDefaults ? '加载中...' : lastSyncDate || '-'}
                    </div>
                  </div>
                  <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2">
                    <div className="text-gray-500">测试状态</div>
                    <div className="text-gray-300">
                      {runningMode
                        ? `执行中：${runningMode === 'full' ? '完整测试' : runningMode}`
                        : '空闲'}
                    </div>
                  </div>
                  <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2">
                    <div className="text-gray-500">最近一次结果</div>
                    <div className="font-mono text-gray-300">
                      {result?.executedAt || '-'}
                    </div>
                  </div>
                </div>

                {message && (
                  <div className="rounded border border-blue-700 bg-blue-900/20 px-3 py-2 text-[11px] text-blue-300">
                    {message}
                  </div>
                )}
                {error && (
                  <div className="rounded border border-red-700 bg-red-900/20 px-3 py-2 text-[11px] text-red-300">
                    {error}
                  </div>
                )}
              </div>
            </DashboardCard>

            <DashboardCard title="接口选择" icon={Icons.Layers} className="min-h-[320px]">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 h-full">
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="text-xs font-semibold text-gray-200">响应时间接口</div>
                      <div className="text-[11px] text-gray-500">默认对应 5.4.1 表格</div>
                    </div>
                    <button
                      onClick={() => setLatencyEndpoints(DEFAULT_LATENCY_ENDPOINT_KEYS)}
                      className="text-[11px] text-blue-400 hover:text-blue-300"
                    >
                      恢复默认
                    </button>
                  </div>
                  <div className="space-y-2 max-h-[270px] overflow-y-auto custom-scrollbar pr-1">
                    {PERFORMANCE_ENDPOINT_OPTIONS.map((item) => (
                      <label
                        key={`latency-${item.key}`}
                        className="flex items-start gap-2 rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2"
                      >
                        <input
                          type="checkbox"
                          checked={latencyEndpoints.includes(item.key)}
                          onChange={() =>
                            setLatencyEndpoints((prev) => toggleKey(prev, item.key))
                          }
                        />
                        <div className="min-w-0">
                          <div className="text-gray-200">{item.name}</div>
                          <div className="font-mono text-[10px] text-gray-500">{item.path}</div>
                        </div>
                      </label>
                    ))}
                  </div>
                </div>

                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="text-xs font-semibold text-gray-200">并发测试接口</div>
                      <div className="text-[11px] text-gray-500">默认对应 5.4.2 表格</div>
                    </div>
                    <button
                      onClick={() => setConcurrencyEndpoints(DEFAULT_CONCURRENCY_ENDPOINT_KEYS)}
                      className="text-[11px] text-blue-400 hover:text-blue-300"
                    >
                      恢复默认
                    </button>
                  </div>
                  <div className="space-y-2 max-h-[270px] overflow-y-auto custom-scrollbar pr-1">
                    {PERFORMANCE_ENDPOINT_OPTIONS.map((item) => (
                      <label
                        key={`concurrency-${item.key}`}
                        className="flex items-start gap-2 rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2"
                      >
                        <input
                          type="checkbox"
                          checked={concurrencyEndpoints.includes(item.key)}
                          onChange={() =>
                            setConcurrencyEndpoints((prev) => toggleKey(prev, item.key))
                          }
                        />
                        <div className="min-w-0">
                          <div className="text-gray-200">{item.name}</div>
                          <div className="font-mono text-[10px] text-gray-500">{item.path}</div>
                        </div>
                      </label>
                    ))}
                  </div>
                </div>
              </div>
            </DashboardCard>
          </div>

          {(latencyResult || concurrencyResult) && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {latencyResult && (
                <>
                  <DashboardCard title="响应时间总览" icon={Icons.Activity} className="min-h-[150px]">
                    <div className="grid grid-cols-2 gap-3 text-xs">
                      <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2">
                        <div className="text-gray-500">全接口平均</div>
                        <div className="font-mono text-gray-300 text-lg">{formatMs(latencyResult.overallAverageMs)} ms</div>
                      </div>
                      <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2">
                        <div className="text-gray-500">接口数量</div>
                        <div className="font-mono text-gray-300 text-lg">{latencyResult.endpointCount}</div>
                      </div>
                      <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2">
                        <div className="text-gray-500">成功请求</div>
                        <div className="font-mono text-green-500 text-lg">{latencyResult.totalSuccess}</div>
                      </div>
                      <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2">
                        <div className="text-gray-500">失败请求</div>
                        <div className="font-mono text-red-500 text-lg">{latencyResult.totalFailed}</div>
                      </div>
                    </div>
                  </DashboardCard>
                </>
              )}

              {concurrencyResult && (
                <>
                  <DashboardCard title="并发测试总览" icon={Icons.History} className="min-h-[150px]">
                    <div className="grid grid-cols-2 gap-3 text-xs">
                      <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2">
                        <div className="text-gray-500">全接口平均</div>
                        <div className="font-mono text-gray-300 text-lg">{formatMs(concurrencyResult.overallAverageMs)} ms</div>
                      </div>
                      <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2">
                        <div className="text-gray-500">并发数</div>
                        <div className="font-mono text-gray-300 text-lg">{concurrencyResult.concurrency || '-'}</div>
                      </div>
                      <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2">
                        <div className="text-gray-500">成功请求</div>
                        <div className="font-mono text-green-500 text-lg">{concurrencyResult.totalSuccess}</div>
                      </div>
                      <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2">
                        <div className="text-gray-500">失败请求</div>
                        <div className="font-mono text-red-500 text-lg">{concurrencyResult.totalFailed}</div>
                      </div>
                    </div>
                  </DashboardCard>
                </>
              )}

              <DashboardCard title="输出状态" icon={Icons.FileText} className="min-h-[150px]">
                <div className="space-y-3 text-xs">
                  <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2">
                    <div className="text-gray-500">结果生成时间</div>
                    <div className="font-mono text-gray-300">{result?.executedAt || '-'}</div>
                  </div>
                  <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2">
                    <div className="text-gray-500">测试基地址</div>
                    <div className="font-mono text-[11px] text-gray-300 break-all">
                      {result?.baseUrl || '-'}
                    </div>
                  </div>
                </div>
              </DashboardCard>
            </div>
          )}

          {latencyResult && (
            <PerformanceResultTable
              title="响应时间测试结果"
              icon={Icons.Activity}
              items={latencyResult.items}
              showRating
            />
          )}

          {concurrencyResult && (
            <PerformanceResultTable
              title="并发处理能力测试结果"
              icon={Icons.History}
              items={concurrencyResult.items}
            />
          )}

          <DashboardCard title="论文结果导出" icon={Icons.FileText} className="min-h-[320px]">
            <div className="space-y-3 h-full">
              <div className="flex flex-wrap items-center gap-2">
                <button
                  onClick={() => void handleCopy()}
                  disabled={!markdownReport}
                  className="px-3 py-2 rounded border border-[#3b2e21] text-gray-200 hover:border-blue-500 hover:text-white disabled:opacity-50 transition-colors text-xs"
                >
                  复制 Markdown
                </button>
                <span className="text-[11px] text-gray-500">
                  可直接粘贴到论文测试章节，再按你的行文风格做微调。
                </span>
              </div>
              <textarea
                value={markdownReport}
                readOnly
                className="w-full flex-1 min-h-[260px] resize-none rounded border border-[#3b2e21] bg-[#f4ebda] px-3 py-3 text-[12px] leading-6 text-gray-200 focus:outline-none"
                placeholder="先运行测试，这里会生成可复制的 Markdown 表格和摘要。"
              />
            </div>
          </DashboardCard>
        </div>
      </div>
    </div>
  );
};

export default PerformanceTestPage;
