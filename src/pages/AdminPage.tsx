/*
 * 文件说明：管理后台页面容器页面。
 * 作用：负责组装页面级组件、请求数据并承接导航进入后的主要业务视图。
 */

import React, { useEffect, useState } from 'react'; // 引入页面状态和副作用能力。
import { useNavigate } from 'react-router-dom'; // 用于令牌失效后跳转页面。
import DashboardCard from '../components/common/DashboardCard'; // 统一卡片容器。
import NavBar from '../components/common/NavBar'; // 顶部导航。
import SubNavBar from '../components/common/SubNavBar'; // 管理后台分区切换栏。
import { Icons } from '../components/common/Icons'; // 页面图标集合。
import {
  ADMIN_TOKEN_CHANGED_EVENT,
  clearAdminToken,
  hasAdminToken,
  isAuthError,
} from '../services/apiClient';
import {
  fetchAdminTavilyDiagnostics,
  fetchAdminTavilyUsage,
  fetchAdminCacheStatus,
  triggerAdminExternalWindAnalysis,
  fetchAdminExternalWindStatus,
  fetchAdminStatus,
  fetchAdminSyncLogs,
  triggerAdminExternalWindSync,
  triggerAdminBatchSync,
  triggerAdminSync,
  type AdminBatchSyncResponse,
  type AdminCacheStatusResponse,
  type AdminExternalWindStatus,
  type AdminStatus,
  type AdminSyncRuntime,
  type AdminSyncLogsResponse,
  type AdminTavilyDiagnosticResponse,
  type AdminTavilyUsageResponse,
} from '../services/adminService';
import {
  fetchNewsNowSettings,
  updateNewsNowSettings,
  type NewsNowSettings,
} from '../services/systemService'; // 读取和保存 NewsNow 系统配置。

type AdminTab = 'overview' | 'sync' | 'cache' | 'settings';

const TABS = [ // 管理后台的四个功能分区。
  { key: 'overview', label: '系统概览', icon: Icons.Activity },
  { key: 'sync', label: '同步控制', icon: Icons.History },
  { key: 'cache', label: '缓存摘要', icon: Icons.Layers },
  { key: 'settings', label: '系统设置', icon: Icons.Settings },
] as const;

const EMPTY_SETTINGS: NewsNowSettings = { // NewsNow 设置尚未加载时的空草稿。
  baseUrl: '',
  homeSourceId: '',
  sourceWhitelist: [],
};

const SYNC_STEP_LABELS: Record<string, string> = { // 后端同步步骤到界面名称的映射。
  calendar_backfill: 'Trade Calendar',
  limitup: 'Limit-Up Data',
  fried: 'Broken Board Data',
  dabanke_enrich: 'Dabanke Enrichment',
  chart_snapshot: 'Chart Snapshot',
  market: 'Market Overview',
  news: 'Market News',
  promotion: 'Promotion Stats',
  yesterday: 'Yesterday Performance',
  sector: 'Sector Data',
  jiuyan_action: 'Jiuyan Action',
  jiuyang_action: 'Jiuyan Action',
  dragon: 'Dragon Tiger List',
  dragon_sector: 'Dragon Sector Mapping',
  sentiment: 'Sentiment Metrics',
  market_structure: 'Market Structure',
};

const EXTERNAL_WIND_SECTION_LABELS: Record<string, string> = { // 外围风向缺失分区的中文名称。
  us_indices: '美股主要指数',
  rates: '利率信号',
  fx: '汇率信号',
  us_sector_snapshot: '美股板块快照',
  us_industry_snapshot: '美股行业快照',
  a_share_reference_context: 'A股映射上下文',
};

const EXTERNAL_WIND_INTEGRITY_LABELS: Record<string, string> = { // 外围风向归档完整性问题的中文名称。
  us_close_report: '收盘映射报告',
  a_share_mappings: 'A股映射结果',
  catalyst_supplement: '催化原因补充',
};

function formatBytes(bytes: number): string { // 把字节大小格式化为 B/KB/MB 等可读文本。
  if (!Number.isFinite(bytes) || bytes <= 0) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  let value = bytes;
  let index = 0;
  while (value >= 1024 && index < units.length - 1) {
    value /= 1024;
    index += 1;
  }
  return `${value.toFixed(value >= 100 || index === 0 ? 0 : 1)} ${units[index]}`;
}

function getTodayDate(): string {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(
    now.getDate(),
  ).padStart(2, '0')}`;
}

function splitWhitelist(text: string): string[] { // 把多行或逗号分隔的来源白名单文本拆成数组。
  return text
    .split(/\r?\n|,/)
    .map((item) => item.trim())
    .filter(Boolean);
}

function pickCacheFreshness(latest: Record<string, string | number | boolean>): string { // 从缓存摘要中挑出最能代表“新鲜度”的时间字段。
  const preferredKeys = ['updatedAt', 'fetchedAt', 'snapshotTime', 'updatedTime', 'asOf'];
  for (const key of preferredKeys) {
    if (key in latest) {
      return String(latest[key]);
    }
  }
  return '--';
}

function formatSyncStepLabel(step: string): string {
  return SYNC_STEP_LABELS[step] || step;
}

function formatFailedSteps(steps: string[]): string {
  if (steps.length === 0) return '--';
  return steps.map((step) => formatSyncStepLabel(step)).join(', ');
}

function formatMissingDates(dates: string[], limit = 8): string {
  if (dates.length === 0) return '无';
  const preview = dates.slice(0, limit).join(', ');
  return dates.length > limit ? `${preview} ...` : preview;
}

function formatExternalWindMissingSections(sections: string[]): string {
  if (sections.length === 0) return '无';
  return sections.map((section) => EXTERNAL_WIND_SECTION_LABELS[section] || section).join(' / ');
}

function formatExternalWindIntegrityIssues(issues: string[]): string {
  if (issues.length === 0) return '完整';
  return issues.map((item) => EXTERNAL_WIND_INTEGRITY_LABELS[item] || item).join(' / ');
}

function formatTavilyUsage(usage: Record<string, string | number | boolean | null>): string {
  const entries = Object.entries(usage);
  if (entries.length === 0) return '--';
  return entries
    .map(([key, value]) => `${key}: ${value === null || value === '' ? '--' : String(value)}`)
    .join(' | ');
}

function formatTavilyDiagnosticDetails(details: Record<string, string | number | boolean | null>): string {
  return formatTavilyUsage(details);
}

function formatExternalWindStateLabel(status: AdminExternalWindStatus | null): string {
  if (!status) return '--';
  if (status.complete) return '完整';
  switch (status.archiveState) {
    case 'completed':
      return status.missingSectionCount > 0 ? '部分完成' : '已归档';
    case 'analyzing':
      return '分析中';
    case 'ready_for_analysis':
      return '待分析';
    case 'ready_for_analysis_forced':
      return '强制待分析';
    case 'collecting':
      return '采集中';
    default:
      return '待处理';
  }
}

function externalWindStateTone(status: AdminExternalWindStatus | null): string {
  if (!status) return 'border-slate-600 bg-slate-800/20 text-slate-300';
  if (status.complete) return 'border-green-700 bg-green-900/20 text-green-300';
  if (status.archiveState === 'completed') {
    return 'border-yellow-700 bg-yellow-900/20 text-yellow-300';
  }
  if (
    status.archiveState === 'analyzing' ||
    status.archiveState === 'ready_for_analysis' ||
    status.archiveState === 'ready_for_analysis_forced'
  ) {
    return 'border-blue-700 bg-blue-900/20 text-blue-300';
  }
  return 'border-yellow-700 bg-yellow-900/20 text-yellow-300';
}

function formatSyncSourceLabel(source: string | null | undefined): string {
  switch (source) {
    case 'startup_backfill':
      return '启动补数';
    case 'manual_batch':
      return '批量补同步';
    default:
      return source || '空闲';
  }
}

function syncRuntimeTone(syncRuntime: AdminSyncRuntime | null | undefined): string {
  if (!syncRuntime?.running) return 'border-slate-600 bg-slate-800/20 text-slate-300';
  if (syncRuntime.lastError) return 'border-red-700 bg-red-900/20 text-red-300';
  return 'border-blue-700 bg-blue-900/20 text-blue-300';
}

const AdminPage: React.FC<{ onSearchClick?: () => void }> = ({ onSearchClick }) => {
  const navigate = useNavigate(); // 用于无权限或异常时跳转登录相关页面。
  const [activeTab, setActiveTab] = useState<AdminTab>('overview'); // 当前激活的后台分区。
  const [hasAccess, setHasAccess] = useState(hasAdminToken()); // 当前浏览器里是否已有管理令牌。
  const [accessValidated, setAccessValidated] = useState(false); // 是否已经完成一次权限校验。
  const [status, setStatus] = useState<AdminStatus | null>(null); // 系统总体状态与同步摘要。
  const [syncLogs, setSyncLogs] = useState<AdminSyncLogsResponse | null>(null); // 后端同步日志列表。
  const [cacheStatus, setCacheStatus] = useState<AdminCacheStatusResponse | null>(null); // 各缓存表的摘要状态。
  const [externalWindStatus, setExternalWindStatus] = useState<AdminExternalWindStatus | null>(null); // 外围风向归档状态。
  const [settings, setSettings] = useState<NewsNowSettings>(EMPTY_SETTINGS); // 已保存的 NewsNow 系统设置。
  const [settingsDraft, setSettingsDraft] = useState({
    baseUrl: '',
    homeSourceId: '',
    sourceWhitelistText: '',
  }); // 设置表单的本地编辑草稿。
  const [loading, setLoading] = useState(false); // 首屏加载状态。
  const [refreshing, setRefreshing] = useState(false); // 手动刷新状态。
  const [error, setError] = useState(''); // 页面级错误提示。
  const [message, setMessage] = useState(''); // 页面级成功或状态提示。
  const [syncDate, setSyncDate] = useState(getTodayDate()); // 手动同步指定的业务日期。
  const [missingOnly, setMissingOnly] = useState(true); // 批量补同步时是否仅补缺失日期。
  const [syncSubmitting, setSyncSubmitting] = useState(false); // 单日同步提交状态。
  const [syncResult, setSyncResult] = useState<Record<string, string> | null>(null); // 单日同步结果摘要。
  const [batchSyncSubmitting, setBatchSyncSubmitting] = useState(false); // 批量同步提交状态。
  const [batchSyncResult, setBatchSyncResult] = useState<AdminBatchSyncResponse | null>(null); // 批量同步结果摘要。
  const [externalWindDate, setExternalWindDate] = useState(getTodayDate()); // 外围风向操作目标日期。
  const [externalWindSubmitting, setExternalWindSubmitting] = useState(false); // 外围风向采集提交状态。
  const [externalWindChecking, setExternalWindChecking] = useState(false); // 外围风向状态检查中。
  const [externalWindAnalyzing, setExternalWindAnalyzing] = useState(false); // 外围风向分析任务提交中。
  const [tavilyUsageLoading, setTavilyUsageLoading] = useState(false); // Tavily 用量检查状态。
  const [tavilyUsage, setTavilyUsage] = useState<AdminTavilyUsageResponse | null>(null); // Tavily 用量返回结果。
  const [tavilyDiagnosticsLoading, setTavilyDiagnosticsLoading] = useState(false); // Tavily 诊断检查状态。
  const [tavilyDiagnostics, setTavilyDiagnostics] = useState<AdminTavilyDiagnosticResponse | null>(null); // Tavily 诊断明细。
  const [settingsSaving, setSettingsSaving] = useState(false); // 系统设置保存中状态。

  const loadAll = async (mode: 'initial' | 'refresh' = 'initial') => { // 一次性拉取后台首页所需的全部状态数据。
    if (!hasAdminToken()) { // 本地没有令牌时，不再继续请求受保护接口。
      setHasAccess(false); // 把页面访问态切回未授权。
      setLoading(false); // 结束首屏加载状态，避免页面一直转圈。
      setRefreshing(false); // 同时结束刷新态，避免按钮卡住。
      return; // 直接中断后续后台数据加载流程。
    }
    mode === 'initial' ? setLoading(true) : setRefreshing(true); // 根据触发来源切换首屏加载或刷新中的视觉状态。
    setError(''); // 每次重载前先清空旧错误提示。
    try {
      const [nextStatus, nextLogs, nextCacheStatus, nextSettings] = await Promise.all([ // 并行拉取系统状态、同步日志、缓存摘要和 NewsNow 设置，减少等待时间。
        fetchAdminStatus(), // 读取系统运行状态和同步摘要。
        fetchAdminSyncLogs(), // 读取最近几次同步执行记录。
        fetchAdminCacheStatus(), // 读取缓存表是否新鲜、是否缺失。
        fetchNewsNowSettings(), // 读取资讯系统当前配置。
      ]);
      let nextExternalWindStatus: AdminExternalWindStatus | null = null; // 先给外围风向状态准备空值，避免失败时影响主流程。
      try {
        nextExternalWindStatus = await fetchAdminExternalWindStatus(); // 单独拉取外围风向归档状态。
      } catch (externalWindError) {
        if (isAuthError(externalWindError)) { // 如果这里其实是权限失效，就交给外层统一处理。
          throw externalWindError; // 抛出给外层 catch，触发清理令牌逻辑。
        }
      }
      setStatus(nextStatus); // 更新后台总状态摘要。
      setSyncLogs(nextLogs); // 更新同步日志卡片数据。
      setCacheStatus(nextCacheStatus); // 更新缓存状态卡片数据。
      setExternalWindStatus(nextExternalWindStatus); // 更新外围风向归档状态。
      setSettings(nextSettings); // 保存已生效的系统配置。
      setSettingsDraft({
        baseUrl: nextSettings.baseUrl, // 把接口基地址同步到编辑草稿。
        homeSourceId: nextSettings.homeSourceId, // 把首页默认来源同步到编辑草稿。
        sourceWhitelistText: nextSettings.sourceWhitelist.join('\n'), // 把白名单数组还原为多行文本，方便表单编辑。
      });
      setSyncDate(nextStatus.lastSyncDate || getTodayDate()); // 默认把手动同步日期指向最近同步日，没有就退回今天。
      if ((mode === 'initial' || !externalWindDate) && nextExternalWindStatus?.targetTradeDate) {
        setExternalWindDate(nextExternalWindStatus.targetTradeDate || getTodayDate()); // 初次进入时自动把外围风向目标日期对齐到后端建议值。
      }
      setHasAccess(true); // 标记当前令牌可正常访问后台接口。
      setAccessValidated(true); // 标记至少完成过一次有效权限校验。
    } catch (loadError) {
      if (isAuthError(loadError)) {
        clearAdminToken(); // 令牌无效时先从本地移除，避免后续反复带着坏令牌请求。
        setHasAccess(false); // 页面切回未授权状态。
        setAccessValidated(false); // 同时重置权限已验证标记。
        setError('Admin token is invalid. Please save ADMIN_TOKEN again.'); // 给用户明确提示需要重新录入令牌。
      } else {
        setError('Failed to load admin data. Please check backend service and APIs.'); // 非鉴权错误统一提示检查后端和接口。
      }
    } finally {
      setLoading(false); // 无论成功失败都结束首屏加载状态。
      setRefreshing(false); // 无论成功失败都结束刷新状态。
    }
  };

  useEffect(() => {
    const refreshAccess = () => { // 响应令牌变更事件，实时同步页面访问权限。
      const nextHasAccess = hasAdminToken(); // 重新从本地存储判断当前是否有令牌。
      setHasAccess(nextHasAccess); // 把最新权限状态同步到页面。
      if (!nextHasAccess) {
        setStatus(null); // 失去访问权限后清空后台总状态。
        setSyncLogs(null); // 清空同步日志，避免继续展示旧敏感数据。
        setCacheStatus(null); // 清空缓存摘要。
        setExternalWindStatus(null); // 清空外围风向状态。
        setSettings(EMPTY_SETTINGS); // 清空已加载设置。
        setSyncResult(null); // 清空单日同步结果提示。
        setBatchSyncResult(null); // 清空批量同步结果提示。
        setAccessValidated(false); // 重置权限校验完成标记。
      }
    };
    refreshAccess(); // 页面挂载时先立即执行一次，确保状态同步。
    window.addEventListener(ADMIN_TOKEN_CHANGED_EVENT, refreshAccess); // 监听应用内令牌变更事件。
    window.addEventListener('storage', refreshAccess); // 监听多标签页共享存储变化。
    return () => {
      window.removeEventListener(ADMIN_TOKEN_CHANGED_EVENT, refreshAccess); // 组件卸载时移除事件监听。
      window.removeEventListener('storage', refreshAccess); // 避免重复绑定和内存泄漏。
    };
  }, []);

  useEffect(() => {
    if (hasAccess) void loadAll('initial'); // 令牌可用后立即触发一次完整后台数据加载。
  }, [hasAccess]);

  useEffect(() => {
    if (!hasAccess || !status?.syncRuntime?.running) return; // 只有已授权且后端正在同步时才开启轮询。
    const timer = window.setInterval(() => {
      void loadAll('refresh'); // 同步运行期间每 3 秒刷新一次状态和日志。
    }, 3000);
    return () => window.clearInterval(timer); // 离开页面或同步停止后关闭轮询。
  }, [hasAccess, status?.syncRuntime?.running]);

  const handleRefresh = async () => {
    setMessage(''); // 手动刷新前清空旧成功提示。
    await loadAll('refresh'); // 显式触发一次后台状态刷新。
  };

  const handleTriggerSync = async () => {
    const confirmed = window.confirm( // 同步前先做二次确认，避免误触发后台任务。
      `Run ${missingOnly ? 'missing-only' : 'full'} sync for ${syncDate}?`,
    );
    if (!confirmed) return; // 用户取消时直接中断。
    setSyncSubmitting(true); // 锁定同步按钮，避免重复提交。
    setError(''); // 清空旧错误提示。
    setMessage(''); // 清空旧成功提示。
    setSyncResult(null); // 清空旧同步结果摘要。
    try {
      const result = await triggerAdminSync({ date: syncDate, missingOnly }); // 提交指定日期的手动同步任务。
      setSyncResult(result); // 记录后端返回的步骤执行结果。
      setMessage('Manual sync completed.'); // 给出成功提示。
      await loadAll('refresh'); // 同步完成后刷新状态、日志和缓存摘要。
      setActiveTab('sync'); // 自动切回同步页签，方便查看执行结果。
    } catch (syncError) {
      if (isAuthError(syncError)) {
        clearAdminToken(); // 令牌失效时先清掉本地凭证。
        setHasAccess(false); // 页面切回未授权状态。
        setAccessValidated(false); // 重置已校验标记。
        setError('Sync failed: ADMIN_TOKEN is invalid.'); // 提示用户重新录入令牌。
      } else {
        setError('Sync failed. Please inspect backend logs.'); // 其他错误提示查看后端日志定位。
      }
    } finally {
      setSyncSubmitting(false); // 无论成功失败都恢复同步按钮可点击状态。
    }
  };

  const handleTriggerBatchSync = async () => {
    const pendingCount = status?.syncBacklog?.missingTradeDays ?? 0;
    if (status?.syncRuntime?.running) {
      setMessage('A sync job is already running.');
      setActiveTab('sync');
      await loadAll('refresh');
      return;
    }
    if (pendingCount <= 0) {
      setMessage('There are no missing trade days to backfill.');
      return;
    }
    const confirmed = window.confirm(
      `Backfill ${pendingCount} unfinished trade days now?`,
    );
    if (!confirmed) return;
    setBatchSyncSubmitting(true);
    setError('');
    setMessage('');
    setBatchSyncResult(null);
    try {
      const result = await triggerAdminBatchSync({ missingOnly: true });
      if (result.started || result.running) {
        setMessage(result.message || 'Batch sync request submitted.');
        setActiveTab('sync');
        await loadAll('refresh');
        return;
      }
      setBatchSyncResult(result);
      setMessage(
        `Batch sync completed: processed ${result.targetDates} trade days, ${result.remainingMissingCount} still missing.`,
      );
      await loadAll('refresh');
      setActiveTab('sync');
    } catch (syncError) {
      if (isAuthError(syncError)) {
        clearAdminToken();
        setHasAccess(false);
        setAccessValidated(false);
        setError('Batch sync failed: ADMIN_TOKEN is invalid.');
      } else {
        setError('Batch sync failed. Please inspect backend logs.');
      }
    } finally {
      setBatchSyncSubmitting(false);
    }
  };

  const handleCheckExternalWind = async () => {
    setExternalWindChecking(true);
    setError('');
    setMessage('');
    try {
      const nextStatus = await fetchAdminExternalWindStatus(externalWindDate || undefined);
      setExternalWindStatus(nextStatus);
      setMessage('External wind status refreshed.');
    } catch (loadError) {
      if (isAuthError(loadError)) {
        clearAdminToken();
        setHasAccess(false);
        setAccessValidated(false);
        setError('External wind check failed: ADMIN_TOKEN is invalid.');
      } else {
        setError('External wind check failed. Please inspect the date and backend logs.');
      }
    } finally {
      setExternalWindChecking(false);
    }
  };

  const handleTriggerExternalWindSync = async () => {
    const confirmed = window.confirm(
      `Run external wind refresh for ${externalWindDate || 'current target date'}?`,
    );
    if (!confirmed) return;
    setExternalWindSubmitting(true);
    setError('');
    setMessage('');
    try {
      const nextStatus = await triggerAdminExternalWindSync(externalWindDate || undefined);
      setExternalWindStatus(nextStatus);
      setMessage('External wind refresh completed.');
      await loadAll('refresh');
      setActiveTab('sync');
    } catch (syncError) {
      if (isAuthError(syncError)) {
        clearAdminToken();
        setHasAccess(false);
        setAccessValidated(false);
        setError('External wind refresh failed: ADMIN_TOKEN is invalid.');
      } else {
        setError('External wind refresh failed. Please inspect backend logs.');
      }
    } finally {
      setExternalWindSubmitting(false);
    }
  };

  const handleTriggerExternalWindAnalysis = async () => {
    const confirmed = window.confirm(
      'Run close report and catalyst supplement now?',
    );
    if (!confirmed) return;
    setExternalWindAnalyzing(true);
    setError('');
    setMessage('');
    try {
      const nextStatus = await triggerAdminExternalWindAnalysis(externalWindDate || undefined);
      setExternalWindStatus(nextStatus);
      setMessage('Close report and catalyst supplement completed.');
      await loadAll('refresh');
      setActiveTab('sync');
    } catch (syncError) {
      if (isAuthError(syncError)) {
        clearAdminToken();
        setHasAccess(false);
        setAccessValidated(false);
        setError('Catalyst task failed: ADMIN_TOKEN is invalid.');
      } else {
        setError('Catalyst task failed. Please confirm the external wind snapshot is complete.');
      }
    } finally {
      setExternalWindAnalyzing(false);
    }
  };

  const handleCheckTavilyUsage = async () => {
    setTavilyUsageLoading(true);
    setError('');
    setMessage('');
    try {
      const nextUsage = await fetchAdminTavilyUsage();
      setTavilyUsage(nextUsage);
      setMessage('Tavily usage has been refreshed.');
    } catch (loadError) {
      if (isAuthError(loadError)) {
        clearAdminToken();
        setHasAccess(false);
        setAccessValidated(false);
        setError('Tavily usage check failed: ADMIN_TOKEN is invalid.');
      } else {
        setError('Tavily usage check failed. Please inspect backend logs.');
      }
    } finally {
      setTavilyUsageLoading(false);
    }
  };

  const handleCheckTavilyDiagnostics = async () => {
    setTavilyDiagnosticsLoading(true);
    setError('');
    setMessage('');
    try {
      const nextDiagnostics = await fetchAdminTavilyDiagnostics();
      setTavilyDiagnostics(nextDiagnostics);
      setMessage('Tavily diagnostics have been refreshed.');
    } catch (loadError) {
      if (isAuthError(loadError)) {
        clearAdminToken();
        setHasAccess(false);
        setAccessValidated(false);
        setError('Tavily diagnostics failed: ADMIN_TOKEN is invalid.');
      } else {
        setError('Tavily diagnostics failed. Please inspect backend logs.');
      }
    } finally {
      setTavilyDiagnosticsLoading(false);
    }
  };

  const handleSaveSettings = async () => {
    setSettingsSaving(true);
    setError('');
    setMessage('');
    try {
      const updated = await updateNewsNowSettings({
        baseUrl: settingsDraft.baseUrl.trim(),
        homeSourceId: settingsDraft.homeSourceId.trim(),
        sourceWhitelist: splitWhitelist(settingsDraft.sourceWhitelistText),
      });
      setSettings(updated);
      setSettingsDraft({
        baseUrl: updated.baseUrl,
        homeSourceId: updated.homeSourceId,
        sourceWhitelistText: updated.sourceWhitelist.join('\n'),
      });
      setMessage('Settings saved.');
    } catch (saveError) {
      if (isAuthError(saveError)) {
        clearAdminToken();
        setHasAccess(false);
        setAccessValidated(false);
        setError('Save failed: ADMIN_TOKEN is invalid.');
      } else {
        setError('Failed to save settings.');
      }
    } finally {
      setSettingsSaving(false);
    }
  };

  const tradeCalendar = (status?.tradeCalendar ?? {}) as Record<string, unknown>;
  const syncLogItems = syncLogs?.items ?? [];
  const cacheItems = cacheStatus?.items ?? [];
  const runtimeSchedule = status?.runtimeSchedule;
  const syncRuntime = status?.syncRuntime;
  const syncBacklog = status?.syncBacklog;
  const latestLog = syncLogItems[0] ?? null;
  const syncStatusLabel = !runtimeSchedule?.backgroundJobsEnabled
    ? '手动模式'
    : latestLog?.complete
      ? '正常'
      : latestLog
        ? '关注'
        : '待运行';
  const syncStatusTone = !runtimeSchedule?.backgroundJobsEnabled
    ? 'border-yellow-700 bg-yellow-900/20 text-yellow-300'
    : latestLog?.complete
      ? 'border-green-700 bg-green-900/20 text-green-300'
      : latestLog
        ? 'border-yellow-700 bg-yellow-900/20 text-yellow-300'
        : 'border-slate-600 bg-slate-800/20 text-slate-300';
  const nextDailyRunLabel = runtimeSchedule?.backgroundJobsEnabled
    ? runtimeSchedule?.dailyNextRunAt || '--'
    : '后台任务已禁用';
  const freshnessLabel = status?.lastSyncDate
    ? `${status.lastSyncDate} / ${status?.conceptEnrichment.coverage || '--'}`
    : '--';
  const externalWindStateLabel = formatExternalWindStateLabel(externalWindStatus);
  const externalWindMissingLabel = formatExternalWindMissingSections(
    externalWindStatus?.missingSections ?? [],
  );
  const externalWindLatestTime =
    externalWindStatus?.finalSyncAt || externalWindStatus?.updatedAt || externalWindStatus?.asOf || '--';
  const externalWindLatestTimeLabel = externalWindStatus?.finalSyncAt
    ? '最近归档时间'
    : '最近更新时间';
  const externalWindIntegrityLabel = formatExternalWindIntegrityIssues(
    externalWindStatus?.integrityIssues ?? [],
  );
  const externalWindCatalystProgress = externalWindStatus
    ? `${externalWindStatus.catalystReadyCount}/${externalWindStatus.catalystExpectedCount || 0}`
    : '--';
  const tavilyUsageOkCount = tavilyUsage?.items.filter((item) => item.ok).length ?? 0;
  const renderSyncRuntimeCard = (className: string) => (
    <DashboardCard title="同步进程" icon={Icons.Activity} className={className}>
      <div className="space-y-4 text-xs">
        <div className="flex items-center justify-between gap-3">
          <span className={`inline-flex px-2.5 py-1 rounded-full border text-[11px] font-bold ${syncRuntimeTone(syncRuntime)}`}>
            {syncRuntime?.running ? '运行中' : '空闲'}
          </span>
          <span className="font-mono text-[11px] text-gray-500">{formatSyncSourceLabel(syncRuntime?.source)}</span>
        </div>
        <div className="grid grid-cols-2 gap-2">
          <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-2 py-2">
            <div className="text-gray-500">当前日期</div>
            <div className="font-mono text-gray-300">{syncRuntime?.currentDate || '--'}</div>
          </div>
          <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-2 py-2">
            <div className="text-gray-500">当前步骤</div>
            <div className="font-mono text-gray-300">
              {syncRuntime?.currentStep ? formatSyncStepLabel(syncRuntime.currentStep) : '--'}
            </div>
          </div>
          <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-2 py-2">
            <div className="text-gray-500">日期进度</div>
            <div className="font-mono text-gray-300">
              {syncRuntime?.totalDates ? `${syncRuntime.completedDates}/${syncRuntime.totalDates}` : '--'}
            </div>
          </div>
          <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-2 py-2">
            <div className="text-gray-500">步骤进度</div>
            <div className="font-mono text-gray-300">
              {syncRuntime?.totalSteps ? `${syncRuntime.completedSteps}/${syncRuntime.totalSteps}` : '--'}
            </div>
          </div>
        </div>
        <div className="space-y-1 text-[11px] text-gray-500">
          <div>
            启动时间：<span className="font-mono text-gray-300">{syncRuntime?.startedAt || '--'}</span>
          </div>
          <div>
            最近更新：<span className="font-mono text-gray-300">{syncRuntime?.updatedAt || '--'}</span>
          </div>
          <div className="break-words">
            剩余日期：<span className="text-gray-300">{formatMissingDates(syncRuntime?.pendingDates ?? [], 12)}</span>
          </div>
          <div className="break-words">
            提示信息：<span className="text-gray-300">{syncRuntime?.message || '--'}</span>
          </div>
          {syncRuntime?.lastError ? (
            <div className="break-words text-red-300">
              最近错误：{syncRuntime.lastError}
            </div>
          ) : null}
        </div>
        <button
          onClick={() => void handleTriggerExternalWindAnalysis()}
          disabled={externalWindAnalyzing || !externalWindDate}
          className="hidden"
        >
          {externalWindAnalyzing
            ? '执行中...'
            : '生成报告并补充催化原因'}
        </button>
      </div>
    </DashboardCard>
  );

  const renderExternalWindCard = (className: string) => (
    <DashboardCard title="外围风向" icon={Icons.Wind} className={className}>
      <div className="space-y-4 text-xs">
        <p className="text-gray-500 leading-6">
          这里单独管理外围风向归档，不混入日同步步骤。先检查当前或指定交易日的缺口，再决定是否手动补采并生成归档。
        </p>
        <div className="rounded border border-[#d9cbb2] bg-[#f6efdf] p-3 space-y-3">
          <div className="flex items-center justify-between gap-3">
            <div className="text-gray-500">归档状态</div>
            <span className={`inline-flex px-2.5 py-1 rounded-full border text-[11px] font-bold ${externalWindStateTone(externalWindStatus)}`}>
              {externalWindStateLabel}
            </span>
          </div>
          <div className="grid grid-cols-2 gap-2 text-[11px]">
            <div className="rounded border border-[#eadfcb] bg-[#f8f2e4] px-2 py-2">
              <div className="text-gray-500">A股目标日</div>
              <div className="font-mono text-gray-300">{externalWindStatus?.targetTradeDate || '--'}</div>
            </div>
            <div className="rounded border border-[#eadfcb] bg-[#f8f2e4] px-2 py-2">
              <div className="text-gray-500">对应美股日</div>
              <div className="font-mono text-gray-300">{externalWindStatus?.usTradeDate || '--'}</div>
            </div>
            <div className="rounded border border-[#eadfcb] bg-[#f8f2e4] px-2 py-2">
              <div className="text-gray-500">缺口项数</div>
              <div className="font-mono text-gray-300">{externalWindStatus?.missingSectionCount ?? '--'}</div>
            </div>
            <div className="rounded border border-[#eadfcb] bg-[#f8f2e4] px-2 py-2">
              <div className="text-gray-500">完整性</div>
              <div className="font-mono text-gray-300">
                {externalWindStatus?.dataIntegrityComplete ? '完整' : '不完整'}
              </div>
            </div>
            <div className="rounded border border-[#eadfcb] bg-[#f8f2e4] px-2 py-2">
              <div className="text-gray-500">催化缓存</div>
              <div className="font-mono text-gray-300">{externalWindCatalystProgress}</div>
            </div>
            <div className="rounded border border-[#eadfcb] bg-[#f8f2e4] px-2 py-2">
              <div className="text-gray-500">{externalWindLatestTimeLabel}</div>
              <div className="font-mono text-gray-300">{externalWindLatestTime}</div>
            </div>
          </div>
          <div className="space-y-1 text-[11px]">
            <div className="text-gray-500">
              最新可生成交易日：<span className="font-mono text-gray-300">{externalWindStatus?.latestExpectedTradeDate || '--'}</span>
            </div>
            <div className="text-gray-500 break-words">
              缺口项：<span className="text-gray-300">{externalWindMissingLabel}</span>
            </div>
            <div className="text-gray-500">
              触发方式：<span className="font-mono text-gray-300">{externalWindStatus?.analysisTrigger || '--'}</span>
            </div>
            <div className="text-gray-500 break-words">
              完整性问题：<span className="text-gray-300">{externalWindIntegrityLabel}</span>
            </div>
            <div className="text-gray-500">
              催化焦点日期：<span className="font-mono text-gray-300">{externalWindStatus?.catalystFocusDate || '--'}</span>
            </div>
            {externalWindStatus?.staleSnapshot ? (
              <div className="text-yellow-300">
                当前库里有旧周期快照，但不属于最新外围风向周期，已按待补采处理。
              </div>
            ) : null}
          </div>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div className="space-y-2">
            <label className="block text-gray-500">目标交易日</label>
            <input
              type="date"
              value={externalWindDate}
              onChange={(event) => setExternalWindDate(event.target.value)}
              className="w-full bg-[#f4ebda] border border-[#3b2e21] rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-blue-500"
            />
          </div>
          <div className="space-y-2">
            <label className="block text-gray-500">快照状态</label>
            <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2 font-mono text-gray-300">
              {externalWindStatus?.staleSnapshot
                ? '旧周期'
                : externalWindStatus?.snapshotPresent
                  ? '已存在'
                  : '缺失'}
            </div>
          </div>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
          <button
            onClick={() => void handleCheckExternalWind()}
            disabled={externalWindChecking || !externalWindDate}
            className="px-3 py-2 rounded border border-[#3b2e21] text-sm text-gray-200 hover:border-blue-500 hover:text-white disabled:opacity-60 transition-colors"
          >
            {externalWindChecking ? '检测中...' : '检测缺口'}
          </button>
          <button
            onClick={() => void handleCheckExternalWind()}
            disabled={externalWindChecking || !externalWindDate}
            className="px-3 py-2 rounded border border-[#3b2e21] text-sm text-gray-200 hover:border-blue-500 hover:text-white disabled:opacity-60 transition-colors"
          >
            {externalWindChecking ? '检测中...' : '检查完整性'}
          </button>
          <button
            onClick={() => void handleTriggerExternalWindSync()}
            disabled={externalWindSubmitting || !externalWindDate}
            className="px-3 py-2 rounded bg-blue-600 text-white hover:bg-blue-500 disabled:opacity-60 transition-colors text-sm font-semibold"
          >
            {externalWindSubmitting ? '执行中...' : '手动补采并归档'}
          </button>
          <button
            onClick={() => void handleCheckTavilyUsage()}
            disabled={tavilyUsageLoading}
            className="px-3 py-2 rounded border border-[#3b2e21] text-sm text-gray-200 hover:border-blue-500 hover:text-white disabled:opacity-60 transition-colors"
          >
            {tavilyUsageLoading ? '检测中...' : '检查 Tavily 用量'}
          </button>
          <button
            onClick={() => void handleCheckTavilyDiagnostics()}
            disabled={tavilyDiagnosticsLoading}
            className="px-3 py-2 rounded border border-[#3b2e21] text-sm text-gray-200 hover:border-blue-500 hover:text-white disabled:opacity-60 transition-colors"
          >
            {tavilyDiagnosticsLoading ? '检测中...' : '运行 Tavily 诊断'}
          </button>
        </div>
        <button
          onClick={() => void handleTriggerExternalWindAnalysis()}
          disabled={externalWindAnalyzing || !externalWindDate}
          className="w-full px-3 py-2 rounded bg-[#8d5a14] text-white hover:bg-[#a56a18] disabled:opacity-60 transition-colors text-sm font-semibold"
        >
          {externalWindAnalyzing
            ? '执行中...'
            : '生成报告并补充催化原因'}
        </button>
        <div className="space-y-2 rounded border border-[#eadfcb] bg-[#f8f2e4] px-3 py-3">
          <div className="flex items-center justify-between gap-3">
            <div className="text-[11px] text-gray-500">
              Tavily Key 数：<span className="font-mono text-gray-300">{tavilyUsage?.configuredKeys ?? '--'}</span>
              {'  '}可用：<span className="font-mono text-gray-300">{tavilyUsage ? `${tavilyUsageOkCount}/${tavilyUsage.items.length}` : '--'}</span>
            </div>
            <div className="text-[11px] text-gray-500">
              检测时间：<span className="font-mono text-gray-300">{tavilyUsage?.checkedAt || '--'}</span>
            </div>
          </div>
          {tavilyUsage?.items?.length ? (
            <div className="space-y-2">
              {tavilyUsage.items.map((item) => (
                <div
                  key={item.keyIndex}
                  className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2 text-[11px]"
                >
                  <div className="flex items-center justify-between gap-3">
                    <div className="font-mono text-gray-300">
                      Key {item.keyIndex}: {item.keyLabel}
                    </div>
                    <div className={item.ok ? 'text-green-300' : 'text-yellow-300'}>
                      {item.ok ? `正常 / ${item.statusCode}` : `异常 / ${item.statusCode || '--'}`}
                    </div>
                  </div>
                  <div className="mt-1 break-words text-gray-500">
                    {item.ok ? formatTavilyUsage(item.usage) : item.error || '--'}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-[11px] text-gray-500">尚未加载用量数据。</div>
          )}
        </div>
        <div className="space-y-2 rounded border border-[#eadfcb] bg-[#f8f2e4] px-3 py-3">
          <div className="flex items-center justify-between gap-3">
            <div className="text-[11px] text-gray-500">
              Tavily 诊断：<span className="font-mono text-gray-300">{tavilyDiagnostics?.configuredKeys ?? '--'}</span>
            </div>
            <div className="text-[11px] text-gray-500">
              检测时间：<span className="font-mono text-gray-300">{tavilyDiagnostics?.checkedAt || '--'}</span>
            </div>
          </div>
          {tavilyDiagnostics?.items?.length ? (
            <div className="space-y-2">
              {tavilyDiagnostics.items.map((item) => (
                <div
                  key={`diag-${item.keyIndex}`}
                  className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2 text-[11px]"
                >
                  <div className="font-mono text-gray-300">
                    Key {item.keyIndex}: {item.keyLabel}
                  </div>
                  <div className="mt-1 text-gray-500 break-words">
                    用量接口：{item.usageProbe.ok
                      ? `正常 / ${item.usageProbe.statusCode} / ${formatTavilyDiagnosticDetails(item.usageProbe.details)}`
                      : `异常 / ${item.usageProbe.statusCode || '--'} / ${item.usageProbe.error || '--'}`}
                  </div>
                  <div className="mt-1 text-gray-500 break-words">
                    搜索接口：{item.searchProbe.ok
                      ? `正常 / ${item.searchProbe.statusCode} / ${formatTavilyDiagnosticDetails(item.searchProbe.details)}`
                      : `异常 / ${item.searchProbe.statusCode || '--'} / ${item.searchProbe.error || '--'}`}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-[11px] text-gray-500">尚未运行诊断。</div>
          )}
        </div>
      </div>
    </DashboardCard>
  );

  return (
    <div className="h-full flex flex-col bg-[#efe3cf] text-[#1f1a15] overflow-hidden">
      <NavBar onSearchClick={onSearchClick} />
      <SubNavBar
        tabs={TABS as unknown as Array<{ key: string; label: string; icon?: React.FC<{ size?: number; className?: string }> }>}
        activeTab={activeTab}
        onTabChange={(key) => setActiveTab(key as AdminTab)}
        leftActions={
          <button
            onClick={() => navigate('/')}
            className="flex items-center gap-1.5 px-3 py-1 text-xs rounded border border-[#3b2e21] text-gray-400 hover:text-white hover:border-blue-500 transition-colors"
          >
            <Icons.ArrowLeft size={11} />
            返回前台
          </button>
        }
        rightActions={
          <>
            <span
              className={`flex items-center gap-1 text-[11px] ${
                accessValidated ? 'text-green-500' : 'text-yellow-400'
              }`}
            >
              <Icons.Briefcase size={11} />
              {accessValidated ? '管理令牌已验证' : hasAccess ? '已检测到本地管理令牌' : '缺少管理令牌'}
            </span>
            <button
              onClick={() => void handleRefresh()}
              disabled={loading || refreshing || !hasAccess}
              className="px-2.5 py-1 rounded border border-[#3b2e21] text-[11px] text-gray-400 hover:text-white hover:border-blue-500 disabled:opacity-60 transition-colors"
            >
              {refreshing ? '刷新中...' : '刷新'}
            </button>
          </>
        }
      />

      {!hasAccess ? (
        <div className="flex-1 p-4">
          <div className="max-w-3xl mx-auto h-full flex items-center justify-center">
            <DashboardCard title="后台访问受保护" icon={Icons.AlertTriangle} className="w-full max-w-2xl">
              <div className="h-full flex flex-col justify-center gap-4 text-sm text-gray-400">
                <p>当前没有可用的 `ADMIN_TOKEN`。这个页面是系统管理控制台，只面向管理员开放。</p>
                <p className="text-xs text-gray-500 leading-6">
                  请先在右上角设置里保存后端 `ADMIN_TOKEN`，再进入后台查看系统概览、同步控制、缓存摘要和 NewsNow 设置。
                </p>
                <div className="flex gap-2">
                  <button
                    onClick={() => navigate('/')}
                    className="px-3 py-1.5 rounded bg-blue-600 text-white hover:bg-blue-500 transition-colors"
                  >
                    返回首页
                  </button>
                </div>
              </div>
            </DashboardCard>
          </div>
        </div>
      ) : (
        <div className="flex-1 p-3 overflow-hidden min-h-0">
          {error && (
            <div className="mb-3 rounded border border-red-800 bg-red-900/20 px-3 py-2 text-[11px] text-red-300 flex items-center gap-1.5">
              <Icons.AlertTriangle size={12} />
              {error}
            </div>
          )}
          {message && (
            <div className="mb-3 rounded border border-green-800 bg-green-900/20 px-3 py-2 text-[11px] text-green-300">
              {message}
            </div>
          )}

          <div className="h-full overflow-y-auto custom-scrollbar pr-1 space-y-3">
            {loading ? (
              <div className="h-96 flex items-center justify-center text-sm text-gray-500">正在加载后台控制台...</div>
            ) : (
              <>
                {activeTab === 'overview' && (
                  <>
                    <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-3">
                      <DashboardCard title="同步状态" icon={Icons.Activity} className="min-h-32">
                        <div className="space-y-3 text-xs">
                          <span className={`inline-flex px-2.5 py-1 rounded-full border text-[11px] font-bold ${syncStatusTone}`}>
                            {syncStatusLabel}
                          </span>
                          <div className="grid grid-cols-2 gap-2">
                            <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-2 py-2">
                              <div className="text-gray-500">最新交易日</div>
                              <div className="font-mono text-gray-300">{status?.lastSyncDate || '--'}</div>
                            </div>
                            <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-2 py-2">
                              <div className="text-gray-500">最近完成度</div>
                              <div className="font-mono text-gray-300">
                                {latestLog ? `${latestLog.successCount}/${latestLog.totalCount}` : '--'}
                              </div>
                            </div>
                          </div>
                        </div>
                      </DashboardCard>

                      <DashboardCard title="上一次执行" icon={Icons.Clock} className="min-h-32">
                        <div className="space-y-3 text-xs">
                          <div>
                            <div className="text-gray-500">上一次日终执行</div>
                            <div className="font-mono text-gray-300">{runtimeSchedule?.dailyLastRunAt || '--'}</div>
                          </div>
                          <div>
                            <div className="text-gray-500">上一次盘中刷新</div>
                            <div className="font-mono text-gray-300">{runtimeSchedule?.intradayLastRunAt || '--'}</div>
                          </div>
                        </div>
                      </DashboardCard>

                      <DashboardCard title="下一次计划" icon={Icons.History} className="min-h-32">
                        <div className="space-y-3 text-xs">
                          <div>
                            <div className="text-gray-500">下一次日终执行</div>
                            <div className="font-mono text-gray-300">{nextDailyRunLabel}</div>
                          </div>
                          <div className="grid grid-cols-2 gap-2">
                            <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-2 py-2">
                              <div className="text-gray-500">计划时间</div>
                              <div className="font-mono text-gray-300">{runtimeSchedule?.dailyPlanTime || '--'}</div>
                            </div>
                            <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-2 py-2">
                              <div className="text-gray-500">重试间隔</div>
                              <div className="font-mono text-gray-300">{runtimeSchedule?.dailyRetryIntervalMinutes ?? '--'} min</div>
                            </div>
                          </div>
                        </div>
                      </DashboardCard>

                      <DashboardCard title="数据新鲜度" icon={Icons.Award} className="min-h-32">
                        <div className="space-y-3 text-xs">
                          <div>
                            <div className="text-gray-500">最新数据</div>
                            <div className="font-mono text-gray-300">{freshnessLabel}</div>
                          </div>
                          <div className="grid grid-cols-2 gap-2">
                            <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-2 py-2">
                              <div className="text-gray-500">交易日历</div>
                              <div className="font-mono text-gray-300">{tradeCalendar.loaded ? '已就绪' : '缺失'}</div>
                            </div>
                            <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-2 py-2">
                              <div className="text-gray-500">后台任务</div>
                              <div className="font-mono text-gray-300">{runtimeSchedule?.backgroundJobsEnabled ? '已启用' : '已禁用'}</div>
                            </div>
                            <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-2 py-2 col-span-2">
                              <div className="text-gray-500">待补交易日</div>
                              <div className="font-mono text-gray-300">
                                {syncBacklog ? `${syncBacklog.missingTradeDays} / ${syncBacklog.trackedTradeDays}` : '--'}
                              </div>
                            </div>
                          </div>
                        </div>
                      </DashboardCard>
                    </div>

                    <div className="grid grid-cols-1 xl:grid-cols-[0.95fr_1.35fr] gap-3">
                      <div className="space-y-3">
                      <DashboardCard title="手动同步" icon={Icons.History} className="min-h-80">
                        <div className="space-y-4 text-xs">
                          <p className="text-gray-500 leading-6">
                            这里提供首页的手动同步入口，适合在自动任务未覆盖或需要立即补齐指定交易日时使用。
                          </p>
                          <div className="rounded border border-[#d9cbb2] bg-[#f6efdf] p-3 space-y-2">
                            <div className="flex items-center justify-between gap-3">
                              <div className="text-gray-500">待补交易日</div>
                              <div className="font-mono text-gray-300">
                                {syncBacklog ? `${syncBacklog.missingTradeDays} / ${syncBacklog.trackedTradeDays}` : '--'}
                              </div>
                            </div>
                            <div className="text-[11px] text-gray-500 leading-6">
                              {syncBacklog?.trackedStartDate
                                ? `统计范围：${syncBacklog.trackedStartDate} 至 ${syncBacklog.targetEndDate}`
                                : '当前还没有可统计的历史同步范围。'}
                            </div>
                            <div className="text-[11px] text-gray-400 break-words">
                              {syncBacklog
                                ? `待补日期：${formatMissingDates(syncBacklog.missingDates)}`
                                : '待补日期：--'}
                            </div>
                            <button
                              onClick={() => void handleTriggerBatchSync()}
                              disabled={
                                batchSyncSubmitting ||
                                Boolean(syncRuntime?.running) ||
                                (syncBacklog?.missingTradeDays ?? 0) <= 0
                              }
                              className="w-full px-3 py-2 rounded border border-[#3b2e21] text-sm text-gray-200 hover:border-blue-500 hover:text-white disabled:opacity-60 transition-colors"
                            >
                              {batchSyncSubmitting
                                ? '执行中...'
                                : '批量补齐所有缺失交易日'}
                            </button>
                          </div>
                          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                            <div className="space-y-2">
                              <label className="block text-gray-500">目标交易日</label>
                              <input
                                type="date"
                                value={syncDate}
                                onChange={(event) => setSyncDate(event.target.value)}
                                className="w-full bg-[#f4ebda] border border-[#3b2e21] rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-blue-500"
                              />
                            </div>
                            <div className="space-y-2">
                              <label className="block text-gray-500">盘中窗口</label>
                              <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2 font-mono text-gray-300">
                                {runtimeSchedule?.intradayWindows?.join(' / ') || '--'}
                              </div>
                            </div>
                          </div>
                          <label className="flex items-center gap-2 text-gray-300">
                            <input
                              type="checkbox"
                              checked={missingOnly}
                              onChange={(event) => setMissingOnly(event.target.checked)}
                            />
                            仅补齐缺失步骤（推荐）
                          </label>
                          <div className="text-[11px] text-gray-500 leading-6">
                            仅影响所选交易日。取消勾选后会重跑该交易日已配置的同步步骤，但不会清空数据表。
                          </div>
                          <button
                            onClick={() => void handleTriggerSync()}
                            disabled={syncSubmitting || !syncDate}
                            className="w-full px-3 py-3 rounded bg-blue-600 text-white hover:bg-blue-500 disabled:opacity-60 transition-colors text-sm font-semibold"
                          >
                            {syncSubmitting ? '执行中...' : '执行手动同步'}
                          </button>
                          {syncResult && (
                            <div className="rounded border border-[#d9cbb2] bg-[#f6efdf] p-3 space-y-2">
                              <div className="text-gray-500">本次结果</div>
                              {Object.entries(syncResult).slice(0, 6).map(([step, result]) => (
                                <div key={step} className="flex items-center justify-between gap-3">
                                  <span className="text-gray-300">{formatSyncStepLabel(step)}</span>
                                  <span className="font-mono text-[11px] text-gray-400">{result}</span>
                                </div>
                              ))}
                            </div>
                          )}
                        </div>
                      </DashboardCard>
                      {renderSyncRuntimeCard('min-h-80')}
                      {renderExternalWindCard('min-h-80')}
                      </div>

                      <DashboardCard title="运行日志" icon={Icons.FileText} className="min-h-80">
                        <div className="space-y-3 text-xs">
                          {syncLogItems.length === 0 && (
                            <div className="text-gray-500">暂无最近日志。</div>
                          )}
                          {syncLogItems.slice(0, 5).map((item) => (
                            <div key={item.id} className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-3 space-y-2">
                              <div className="flex items-center justify-between gap-3">
                                <div>
                                  <div className="text-gray-200 font-semibold">{item.date}</div>
                                  <div className="text-[11px] text-gray-500 font-mono">{item.timestamp}</div>
                                </div>
                                <span
                                  className={`px-2 py-1 rounded text-[11px] font-bold ${
                                    item.complete
                                      ? 'bg-green-900/40 text-green-300 border border-green-700'
                                      : 'bg-yellow-900/40 text-yellow-300 border border-yellow-700'
                                  }`}
                                >
                                  {item.complete ? '完成' : '关注'}
                                </span>
                              </div>
                              <div className="grid grid-cols-2 md:grid-cols-3 gap-2 text-[11px]">
                                <div className="rounded border border-[#eadfcb] bg-[#f8f2e4] px-2 py-2">
                                  <div className="text-gray-500">完成度</div>
                                  <div className="font-mono text-gray-300">{item.successCount}/{item.totalCount}</div>
                                </div>
                                <div className="rounded border border-[#eadfcb] bg-[#f8f2e4] px-2 py-2">
                                  <div className="text-gray-500">异常步骤</div>
                                  <div className="font-mono text-gray-300">{item.failedSteps.length}</div>
                                </div>
                                <div className="rounded border border-[#eadfcb] bg-[#f8f2e4] px-2 py-2 md:col-span-1 col-span-2">
                                  <div className="text-gray-500">备注</div>
                                  <div className="font-mono text-gray-300 truncate">
                                    {item.failedSteps.length > 0 ? formatFailedSteps(item.failedSteps) : '无'}
                                  </div>
                                </div>
                              </div>
                            </div>
                          ))}
                        </div>
                      </DashboardCard>
                    </div>
                  </>
                )}
                {activeTab === 'sync' && (
                  <div className="grid grid-cols-1 xl:grid-cols-[0.95fr_1.35fr] gap-3">
                    <div className="space-y-3">
                    <DashboardCard title="手动同步" icon={Icons.History} className="min-h-96">
                      <div className="space-y-4 text-xs">
                        <p className="text-gray-500 leading-6">
                          这里只保留受控的手动同步入口，用于补齐某个交易日的数据；危险的清理操作不在页面暴露。
                        </p>
                        <div className="rounded border border-[#d9cbb2] bg-[#f6efdf] p-3 space-y-2">
                          <div className="flex items-center justify-between gap-3">
                            <div className="text-gray-500">待补交易日</div>
                            <div className="font-mono text-gray-300">
                              {syncBacklog ? `${syncBacklog.missingTradeDays} / ${syncBacklog.trackedTradeDays}` : '--'}
                            </div>
                          </div>
                          <div className="text-[11px] text-gray-500 leading-6">
                            {syncBacklog?.trackedStartDate
                              ? `统计范围：${syncBacklog.trackedStartDate} 至 ${syncBacklog.targetEndDate}`
                              : '当前还没有可统计的历史同步范围。'}
                          </div>
                          <div className="text-[11px] text-gray-400 break-words">
                            {syncBacklog
                              ? `待补日期：${formatMissingDates(syncBacklog.missingDates, 12)}`
                              : '待补日期：--'}
                          </div>
                          <button
                            onClick={() => void handleTriggerBatchSync()}
                            disabled={
                              batchSyncSubmitting ||
                              Boolean(syncRuntime?.running) ||
                              (syncBacklog?.missingTradeDays ?? 0) <= 0
                            }
                            className="w-full px-3 py-2 rounded border border-[#3b2e21] text-sm text-gray-200 hover:border-blue-500 hover:text-white disabled:opacity-60 transition-colors"
                          >
                            {batchSyncSubmitting
                              ? '执行中...'
                              : '批量补齐所有缺失交易日'}
                          </button>
                        </div>
                        <div className="space-y-2">
                          <label className="block text-gray-500">目标交易日</label>
                          <input
                            type="date"
                            value={syncDate}
                            onChange={(event) => setSyncDate(event.target.value)}
                            className="w-full bg-[#f4ebda] border border-[#3b2e21] rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-blue-500"
                          />
                        </div>
                        <label className="flex items-center gap-2 text-gray-300">
                          <input
                            type="checkbox"
                            checked={missingOnly}
                            onChange={(event) => setMissingOnly(event.target.checked)}
                          />
                          仅补齐缺失步骤（推荐）
                        </label>
                        <div className="text-[11px] text-gray-500 leading-6">
                          仅影响所选交易日。取消勾选后会重跑该交易日已配置的同步步骤，但不会清空数据表。
                        </div>
                        <button
                          onClick={() => void handleTriggerSync()}
                          disabled={syncSubmitting || !syncDate}
                          className="w-full px-3 py-2 rounded bg-blue-600 text-white hover:bg-blue-500 disabled:opacity-60 transition-colors"
                        >
                          {syncSubmitting ? '执行中...' : '执行手动同步'}
                        </button>
                        {syncResult && (
                          <div className="rounded border border-[#d9cbb2] bg-[#f6efdf] p-3 space-y-2">
                            <div className="text-gray-500">本次结果</div>
                            {Object.entries(syncResult).map(([step, result]) => (
                              <div key={step} className="flex items-center justify-between gap-3">
                                <span className="text-gray-300">{formatSyncStepLabel(step)}</span>
                                <span className="font-mono text-[11px] text-gray-400">{result}</span>
                              </div>
                            ))}
                          </div>
                        )}
                        {batchSyncResult && (
                          <div className="rounded border border-[#d9cbb2] bg-[#f6efdf] p-3 space-y-2">
                            <div className="text-gray-500">批量结果</div>
                            <div className="grid grid-cols-3 gap-2 text-[11px]">
                              <div className="rounded border border-[#eadfcb] bg-[#f8f2e4] px-2 py-2">
                                <div className="text-gray-500">处理日期数</div>
                                <div className="font-mono text-gray-300">{batchSyncResult.targetDates}</div>
                              </div>
                              <div className="rounded border border-[#eadfcb] bg-[#f8f2e4] px-2 py-2">
                                <div className="text-gray-500">完成日期数</div>
                                <div className="font-mono text-gray-300">{batchSyncResult.completedDates}</div>
                              </div>
                              <div className="rounded border border-[#eadfcb] bg-[#f8f2e4] px-2 py-2">
                                <div className="text-gray-500">剩余缺口</div>
                                <div className="font-mono text-gray-300">{batchSyncResult.remainingMissingCount}</div>
                              </div>
                            </div>
                            <div className="text-[11px] text-gray-400 break-words">
                              仍未完成：{formatMissingDates(batchSyncResult.remainingMissingDates, 12)}
                            </div>
                            <div className="space-y-1">
                              {batchSyncResult.items.map((item) => (
                                <div key={item.date} className="flex items-center justify-between gap-3">
                                  <span className="text-gray-300">{item.date}</span>
                                  <span className="font-mono text-[11px] text-gray-400">
                                    {item.complete ? '完成' : formatFailedSteps(item.failedSteps)}
                                  </span>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    </DashboardCard>
                    {renderSyncRuntimeCard('min-h-96')}
                    {renderExternalWindCard('min-h-96')}
                    </div>

                    <DashboardCard title="最近同步日志" icon={Icons.Activity} className="min-h-96">
                      <div className="space-y-3 text-xs">
                        {syncLogItems.length === 0 && <div className="text-gray-500">暂无同步日志。</div>}
                        {syncLogItems.map((item) => (
                          <div key={item.id} className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-3 space-y-2">
                            <div className="flex items-center justify-between gap-3">
                              <div>
                                <div className="text-gray-200 font-semibold">{item.date}</div>
                                <div className="text-[11px] text-gray-500 font-mono">{item.timestamp}</div>
                              </div>
                              <span
                                className={`px-2 py-1 rounded text-[11px] font-bold ${
                                  item.complete
                                    ? 'bg-green-900/40 text-green-300 border border-green-700'
                                    : 'bg-yellow-900/40 text-yellow-300 border border-yellow-700'
                                }`}
                              >
                                {item.complete ? '完成' : '未完成'}
                              </span>
                            </div>

                            <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-[11px]">
                              <div className="rounded border border-[#eadfcb] bg-[#f8f2e4] px-2 py-2">
                                <div className="text-gray-500">成功步骤数</div>
                                <div className="font-mono text-gray-300">{item.successCount}</div>
                              </div>
                              <div className="rounded border border-[#eadfcb] bg-[#f8f2e4] px-2 py-2">
                                <div className="text-gray-500">总步骤数</div>
                                <div className="font-mono text-gray-300">{item.totalCount}</div>
                              </div>
                              <div className="rounded border border-[#eadfcb] bg-[#f8f2e4] px-2 py-2 col-span-2">
                                <div className="text-gray-500">非成功步骤</div>
                                <div className="font-mono text-gray-300">
                                  {formatFailedSteps(item.failedSteps)}
                                </div>
                              </div>
                            </div>

                            <div className="space-y-1">
                              {Object.entries(item.results).map(([step, result]) => (
                                <div key={step} className="flex items-center justify-between gap-3">
                                  <span className="text-gray-400">{formatSyncStepLabel(step)}</span>
                                  <span className="font-mono text-[11px] text-gray-500">{result}</span>
                                </div>
                              ))}
                            </div>
                          </div>
                        ))}
                      </div>
                    </DashboardCard>
                  </div>
                )}
                {activeTab === 'cache' && (
                  <div className="grid grid-cols-1 xl:grid-cols-2 gap-3">
                    <div className="xl:col-span-2 rounded border border-[#d9cbb2] bg-[#f6efdf] px-3 py-2 text-[11px] text-gray-500">
                      这里展示的是缓存表摘要和最新样本，不直接等价于系统健康状态判断。
                    </div>
                    {cacheItems.map((item) => (
                      <DashboardCard key={item.name} title={item.name} icon={Icons.Layers} className="min-h-72">
                        <div className="space-y-3 text-xs">
                          <div className="grid grid-cols-2 gap-2">
                            <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2">
                            <div className="text-gray-500">表名</div>
                              <div className="font-mono text-gray-300 break-all">{item.table}</div>
                            </div>
                            <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2">
                              <div className="text-gray-500">记录数</div>
                              <div className="font-mono text-gray-300">{item.count}</div>
                            </div>
                          </div>

                          <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2">
                            <div className="text-gray-500">最近更新时间</div>
                            <div className="font-mono text-gray-300 break-all">{pickCacheFreshness(item.latest)}</div>
                          </div>

                          <div>
                            <div className="text-gray-500 mb-2">最新样本</div>
                            <div className="space-y-2">
                              {Object.entries(item.latest).length === 0 && <div className="text-gray-500">暂无样本。</div>}
                              {Object.entries(item.latest).map(([key, value]) => (
                                <div key={key} className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2 flex items-start justify-between gap-3">
                                  <span className="text-gray-400">{key}</span>
                                  <span className="font-mono text-[11px] text-gray-300 text-right break-all">{String(value)}</span>
                                </div>
                              ))}
                            </div>
                          </div>
                        </div>
                      </DashboardCard>
                    ))}
                  </div>
                )}
                {activeTab === 'settings' && (
                  <div className="grid grid-cols-1 xl:grid-cols-[1.1fr_0.9fr] gap-3">
                    <DashboardCard title="NewsNow 源配置" icon={Icons.Settings} className="min-h-96">
                      <div className="space-y-4 text-xs">
                        <p className="text-gray-500 leading-6">
                          这里展示 NewsNow 源配置，只影响首页快讯抓取以及允许进入缓存的 source 范围。
                        </p>
                        <div className="space-y-2">
                          <label className="block text-gray-500">基础地址</label>
                          <input
                            type="text"
                            value={settingsDraft.baseUrl}
                            onChange={(event) => setSettingsDraft((prev) => ({ ...prev, baseUrl: event.target.value }))}
                            className="w-full bg-[#f4ebda] border border-[#3b2e21] rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-blue-500"
                          />
                        </div>
                        <div className="space-y-2">
                          <label className="block text-gray-500">首页源 ID</label>
                          <input
                            type="text"
                            value={settingsDraft.homeSourceId}
                            onChange={(event) => setSettingsDraft((prev) => ({ ...prev, homeSourceId: event.target.value }))}
                            className="w-full bg-[#f4ebda] border border-[#3b2e21] rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-blue-500"
                          />
                        </div>
                        <div className="space-y-2">
                          <label className="block text-gray-500">源白名单</label>
                          <textarea
                            rows={8}
                            value={settingsDraft.sourceWhitelistText}
                            onChange={(event) => setSettingsDraft((prev) => ({ ...prev, sourceWhitelistText: event.target.value }))}
                            className="w-full bg-[#f4ebda] border border-[#3b2e21] rounded px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-blue-500 resize-none"
                            placeholder="每行一个 source id，也支持逗号分隔"
                          />
                        </div>
                        <button
                          onClick={() => void handleSaveSettings()}
                          disabled={settingsSaving}
                          className="px-3 py-2 rounded bg-blue-600 text-white hover:bg-blue-500 disabled:opacity-60 transition-colors"
                        >
                          {settingsSaving ? '保存中...' : '保存 NewsNow 配置'}
                        </button>
                      </div>
                    </DashboardCard>

                    <DashboardCard title="当前生效配置" icon={Icons.Wind} className="min-h-96">
                      <div className="space-y-3 text-xs">
                        <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2">
                          <div className="text-gray-500">基础地址</div>
                          <div className="font-mono text-gray-300 break-all">{settings.baseUrl || '--'}</div>
                        </div>
                        <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2">
                          <div className="text-gray-500">首页源 ID</div>
                          <div className="font-mono text-gray-300 break-all">{settings.homeSourceId || '--'}</div>
                        </div>
                        <div className="rounded border border-[#eadfcb] bg-[#f6efdf] px-3 py-2">
                          <div className="text-gray-500 mb-2">源白名单</div>
                          <div className="space-y-2">
                            {settings.sourceWhitelist.length === 0 && <div className="text-gray-500">当前没有配置白名单。</div>}
                            {settings.sourceWhitelist.map((item) => (
                              <div key={item} className="px-2 py-1 rounded border border-[#d9cbb2] bg-[#f8f2e4] text-gray-300">
                                {item}
                              </div>
                            ))}
                          </div>
                        </div>
                      </div>
                    </DashboardCard>
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default AdminPage;
