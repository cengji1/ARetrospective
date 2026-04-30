/*
 * 文件说明：外围风向页面容器页面。
 * 作用：负责组装页面级组件、请求数据并承接导航进入后的主要业务视图。
 */

import React, { useEffect, useMemo, useState } from 'react'; // 引入页面状态、派生计算和副作用能力。
import NavBar from '../components/common/NavBar'; // 顶部导航。
import SubNavBar from '../components/common/SubNavBar'; // 外围风向视图切换栏。
import {
  fetchExternalWind,
  type ExternalSignalItem,
  type ExternalUsIndustryMove,
  type ExternalUsSectorMove,
  type ExternalWindData,
} from '../services/systemService';
import { useTimeMachine } from '../context/TimeMachineContext'; // 获取当前应查看的交易日期。

const EMPTY_DATA: ExternalWindData = { // 外围风向接口无数据时的兜底结构。
  asOf: '',
  tradeDate: '',
  finalized: false,
  archiveState: 'pending',
  missingSections: [],
  finalSyncAt: '',
  usCloseReport: '',
  usCloseReportGeneratedAt: '',
  usCloseReportUsTradeDate: '',
  usCloseReportSources: [],
  marketBoardSource: '',
  usIndices: [],
  rates: [],
  fx: [],
  usSectorWinners: [],
  usSectorLosers: [],
  usIndustryWinners: [],
  usIndustryLosers: [],
  aShareFocusDate: '',
  positiveMappings: [],
  negativeMappings: [],
};

const ENGLISH_NAME_TRANSLATIONS: Array<[string, string]> = [ // 常见英文行业、指数名称到中文的对照表。
  ['Energy Minerals', '能源矿业'],
  ['Producer Manufacturing', '生产制造'],
  ['Transportation', '交通运输'],
  ['Electronic Technology', '电子科技'],
  ['Non-Energy Minerals', '非能源矿业'],
  ['Consumer Durables', '耐用消费品'],
  ['Consumer Non-Durables', '非耐用消费品'],
  ['Retail Trade', '零售贸易'],
  ['Retail trade', '零售贸易'],
  ['Process Industries', '流程工业'],
  ['Process industries', '流程工业'],
  ['Technology Services', '科技服务'],
  ['Health Technology', '医疗科技'],
  ['Communications', '通信服务'],
  ['Utilities', '公用事业'],
  ['Commercial Services', '商业服务'],
  ['Finance', '金融'],
  ['Industrial Services', '工业服务'],
  ['Distribution Services', '分销服务'],
  ['Consumer Services', '消费服务'],
  ['Food Retail', '食品零售'],
  ['Chemicals: Agricultural', '农业化学品'],
  ['Integrated Oil', '综合石油'],
  ['Food: Major Diversified', '多元食品'],
  ['Agricultural Commodities/Milling', '农产品与制粉'],
  ['Trucking', '卡车运输'],
  ['Electronic Production Equipment', '电子生产设备'],
  ['Electronic Components', '电子元件'],
  ['Industrial Machinery', '工业机械'],
  ['Computer Peripherals', '计算机外设'],
  ['S&P 500', '标普500'],
  ['Nasdaq', '纳斯达克'],
  ['Dow Jones', '道琼斯'],
  ['DXY', '美元指数'],
  ['USD/CNH', '美元/离岸人民币'],
  ['USD/CNY', '美元/人民币'],
  ['VIX', '波动率指数'],
];

const TRANSLATION_MAP = new Map( // 把对照表转成可快速查找的映射。
  ENGLISH_NAME_TRANSLATIONS.map(([en, zh]) => [en.trim().toLowerCase(), zh]),
);

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

function appendTranslation(label: string): string { // 给英文标签追加中文翻译，避免界面只显示英文。
  const raw = String(label || '').trim();
  if (!raw || !/[A-Za-z]/.test(raw) || raw.includes('（')) {
    return raw;
  }
  const zh = TRANSLATION_MAP.get(raw.toLowerCase());
  return zh ? `${raw}（${zh}）` : raw;
}

function translateEnglishSegments(text: string): string { // 扫描整段文本，把已知英文片段替换为中英对照。
  let result = String(text || '');
  const sortedEntries = [...ENGLISH_NAME_TRANSLATIONS].sort((a, b) => b[0].length - a[0].length);

  sortedEntries.forEach(([en, zh]) => {
    const pattern = new RegExp(`${escapeRegExp(en)}(?!（)`, 'gi');
    result = result.replace(pattern, (match) => `${match}（${zh}）`);
  });

  return result;
}

function formatMetricText(value: string): string {
  return String(value || '')
    .replace(/(\d+(?:\.\d+)?)\s*T USD\b/gi, '$1万亿美元')
    .replace(/(\d+(?:\.\d+)?)\s*B USD\b/gi, '$1十亿美元')
    .replace(/(\d+(?:\.\d+)?)\s*M USD\b/gi, '$1百万美元')
    .replace(/(\d+(?:\.\d+)?)\s*B\b/gi, '$1十亿')
    .replace(/(\d+(?:\.\d+)?)\s*M\b/gi, '$1百万');
}

function formatPct(value: number): string {
  return `${value >= 0 ? '+' : ''}${value.toFixed(2)}%`;
}

function formatAshareAmount(value: number): string {
  if (!Number.isFinite(value) || value <= 0) {
    return '--';
  }
  return `${value.toFixed(2)}亿`;
}

function stockTimingRoleLabel(role: string): string {
  switch (String(role || '').toLowerCase()) {
    case 'leader':
      return '龙头';
    case 'core':
      return '中军';
    case 'elastic':
      return '弹性';
    case 'late_follower':
      return '后排';
    case 'isolated':
      return '孤立异动';
    default:
      return role || '--';
  }
}

function stockLeaderStatusLabel(status: string): string {
  switch (String(status || '').toLowerCase()) {
    case 'clear_leader':
      return '明确龙头';
    case 'contested_leader':
      return '竞争龙头';
    case 'first_mover_only':
      return '先手试盘';
    case 'no_clear_leader':
      return '暂无明确龙头';
    default:
      return status || '--';
  }
}

function toneClass(status: 'up' | 'down' | 'flat'): string {
  if (status === 'up') return 'text-[#bf3a20]';
  if (status === 'down') return 'text-[#2f7a57]';
  return 'text-[#1f1a15]';
}

function changeTone(value: number): string {
  return value >= 0 ? 'text-[#bf3a20]' : 'text-[#2f7a57]';
}

function normalizeReportBody(value: string): string { // 清洗报告正文里的 markdown 痕迹并补齐中文翻译。
  const raw = String(value || '').trim();
  if (!raw) {
    return '';
  }

  const normalized = raw
    .replace(/^#\s.*\r?\n+/, '')
    .replace(/^##\s+/gm, '')
    .replace(/`/g, '')
    .replace(/^- /gm, '• ');

  return translateEnglishSegments(normalized.trim());
}

function isMissing(payload: ExternalWindData, section: string): boolean {
  return payload.missingSections.includes(section);
}

function missingValue(payload: ExternalWindData, section: string, value: string): string {
  return isMissing(payload, section) ? '未获取' : (value || '--');
}

function Panel({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle?: string;
  children: React.ReactNode;
}) {
  return (
    <section className="rounded-[24px] border border-[#8c7a64] bg-[#f8f2e4] p-5">
      <div>
        <h3 className="text-[16px] font-semibold text-[#1f1a15]">{title}</h3>
        {subtitle ? <p className="mt-1 text-[12px] leading-6 text-[#6b5a47]">{subtitle}</p> : null}
      </div>
      <div className="mt-4">{children}</div>
    </section>
  );
}

function ArchiveStat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-[18px] border border-[#8c7a64] bg-[#f6efdf] px-4 py-3">
      <div className="text-[10px] uppercase tracking-[0.16em] text-[#8e2a1b]">{label}</div>
      <div className="mt-2 text-[14px] font-semibold leading-6 text-[#1f1a15]">{value || '--'}</div>
    </div>
  );
}

function SummaryTile({
  eyebrow,
  title,
  value,
  tone = 'flat',
}: {
  eyebrow: string;
  title: string;
  value: string;
  tone?: 'up' | 'down' | 'flat';
}) {
  return (
    <div className="rounded-[18px] border border-[#8c7a64] bg-[#f6efdf] px-4 py-4">
      <div className="text-[10px] uppercase tracking-[0.16em] text-[#8e2a1b]">{eyebrow}</div>
      <div className="mt-2 text-[13px] leading-6 text-[#6b5a47]">{title}</div>
      <div className={`mt-3 text-[19px] font-semibold ${toneClass(tone)}`}>{value || '--'}</div>
    </div>
  );
}

function SignalColumn({
  title,
  rows,
  emptyText = '未获取',
}: {
  title: string;
  rows: ExternalSignalItem[];
  emptyText?: string;
}) {
  return (
    <div className="rounded-[18px] border border-[#8c7a64] bg-[#f6efdf] p-4">
      <div className="text-[13px] font-semibold text-[#1f1a15]">{title}</div>
      <div className="mt-3 space-y-3">
        {rows.length > 0 ? (
          rows.map((row) => (
            <div
              key={`${title}-${row.name}-${row.updatedAt}`}
              className="rounded-[14px] border border-[rgba(140,122,100,0.55)] bg-[rgba(248,242,228,0.72)] px-3 py-2"
            >
              <div className="flex items-baseline justify-between gap-3">
                <div className="min-w-0 truncate text-[12px] font-semibold leading-5 text-[#1f1a15]">
                  {appendTranslation(row.name)}
                </div>
                <div className="min-w-[116px] text-right text-[16px] font-semibold leading-5 tabular-nums text-[#1f1a15]">
                  {row.value || '--'}
                </div>
              </div>
              <div className="mt-0.5 flex items-baseline justify-between gap-3">
                <div className="min-w-0 text-[11px] leading-4 tabular-nums text-[#6b5a47]">
                  {row.updatedAt || '--'}
                </div>
                <div
                  className={`min-w-[116px] text-right text-[11px] font-medium leading-4 tabular-nums ${toneClass(row.status)}`}
                >
                  {row.change || '--'}
                </div>
              </div>
            </div>
          ))
        ) : (
          <div className="rounded-[14px] border border-dashed border-[#8c7a64] px-3 py-6 text-[12px] text-[#6b5a47]">
            {emptyText}
          </div>
        )}
      </div>
    </div>
  );
}

function RankCard({
  label,
  subLabel,
  changePct,
  details,
  reason,
}: {
  label: string;
  subLabel?: string;
  changePct: number;
  details: string[];
  reason: string;
}) {
  return (
    <article className="rounded-[16px] border border-[#8c7a64] bg-[#f6efdf] px-4 py-4">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="text-[13px] font-semibold leading-6 text-[#1f1a15]">
            {appendTranslation(label)}
          </div>
          {subLabel ? (
            <div className="mt-1 text-[11px] leading-5 text-[#6b5a47]">{appendTranslation(subLabel)}</div>
          ) : null}
        </div>
        <div className={`shrink-0 text-[16px] font-semibold ${changeTone(changePct)}`}>
          {formatPct(changePct)}
        </div>
      </div>
      <div className="mt-3 grid gap-1 text-[11px] leading-5 text-[#6b5a47]">
        {details.map((detail) => (
          <div key={`${label}-${detail}`}>{detail}</div>
        ))}
      </div>
      <div className="mt-3 rounded-[12px] bg-[rgba(59,46,33,0.05)] px-3 py-2 text-[12px] leading-6 text-[#3f3124]">
        {translateEnglishSegments(reason || '催化原因暂未补充，当前先保留硬数据快照。')}
      </div>
    </article>
  );
}

function RankGrid({
  title,
  rows,
  mode,
  emptyText = '未获取',
}: {
  title: string;
  rows: Array<ExternalUsSectorMove | ExternalUsIndustryMove>;
  mode: 'sector' | 'industry';
  emptyText?: string;
}) {
  const topRows = rows.slice(0, 6);

  return (
    <div className="rounded-[18px] border border-[#8c7a64] bg-[#f6efdf] p-4">
      <div className="text-[13px] font-semibold text-[#1f1a15]">{title}</div>
      {topRows.length > 0 ? (
        <div className="mt-3 grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {topRows.map((row, index) => {
            if (mode === 'sector') {
              const sectorRow = row as ExternalUsSectorMove;
              const details = [
                sectorRow.marketCap ? `市值 ${formatMetricText(sectorRow.marketCap)}` : '市值 --',
                sectorRow.volume ? `成交 ${formatMetricText(sectorRow.volume)}` : '成交 --',
                `行业 ${sectorRow.industries || 0} 个`,
                `股票 ${sectorRow.stocks || 0} 只`,
              ];

              return (
                <RankCard
                  key={`${title}-${sectorRow.sector}-${index}`}
                  label={sectorRow.sector}
                  changePct={sectorRow.changePct}
                  details={details}
                  reason={sectorRow.reason}
                />
              );
            }

            const industryRow = row as ExternalUsIndustryMove;
            const details = [
              `所属板块 ${appendTranslation(industryRow.sector) || '--'}`,
              industryRow.marketCap ? `市值 ${formatMetricText(industryRow.marketCap)}` : '市值 --',
              industryRow.volume ? `成交 ${formatMetricText(industryRow.volume)}` : '成交 --',
              `股票 ${industryRow.stockCount || 0} 只`,
            ];

            return (
              <RankCard
                key={`${title}-${industryRow.industry}-${index}`}
                label={industryRow.industry}
                changePct={industryRow.changePct}
                details={details}
                reason={industryRow.reason}
              />
            );
          })}
        </div>
      ) : (
        <div className="mt-3 rounded-[14px] border border-dashed border-[#8c7a64] px-3 py-6 text-[12px] text-[#6b5a47]">
          {emptyText}
        </div>
      )}
    </div>
  );
}

function MappingCard({
  title,
  items,
  emptyText = '暂无映射方向',
}: {
  title: string;
  items: ExternalWindData['positiveMappings'];
  emptyText?: string;
}) {
  return (
    <div className="rounded-[18px] border border-[#8c7a64] bg-[#f6efdf] p-4">
      <div className="text-[13px] font-semibold text-[#1f1a15]">{title}</div>
      {items.length > 0 ? (
        <div className="mt-3 grid gap-3 xl:grid-cols-2">
          {items.map((item) => (
            <article
              key={item.mappingId}
              className="rounded-[16px] border border-[rgba(140,122,100,0.55)] bg-[rgba(248,242,228,0.72)] px-4 py-4"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <div className="text-[14px] font-semibold leading-6 text-[#1f1a15]">
                    {translateEnglishSegments(item.theme || '--')}
                  </div>
                  <div className="mt-1 text-[11px] leading-5 text-[#6b5a47]">
                    参考A股日期 {item.focusTradeDate || '--'}
                  </div>
                </div>
                <span className="rounded-full border border-[#8c7a64] px-2 py-1 text-[10px] text-[#8e2a1b]">
                  {item.strength || '观察'}
                </span>
              </div>

              <div className="mt-3 text-[12px] leading-6 text-[#3f3124]">
                {translateEnglishSegments(item.summary || item.usDriver || '--')}
              </div>

              <div className="mt-3 grid gap-2 text-[11px] leading-5 text-[#6b5a47]">
                <div>
                  美股驱动：{translateEnglishSegments(item.usDriver || '--')}
                </div>
                <div>
                  A股板块：
                  {item.aShareSectors.length > 0 ? item.aShareSectors.join('、') : item.aShareSectorHint || '--'}
                </div>
              </div>

              <div className="mt-3 flex flex-wrap gap-2">
                {item.coreStocks.length > 0 ? (
                  item.coreStocks.map((stock) => (
                    <div
                      key={`${item.mappingId}-${stock.code}-${stock.role}`}
                      className="rounded-[12px] border border-[#8c7a64] bg-[#f8f2e4] px-3 py-2 text-[11px] leading-5 text-[#3f3124]"
                    >
                      <div className="font-medium text-[#1f1a15]">
                        {stock.role} {stock.name}({stock.code})
                      </div>
                      <div>
                        {stock.sector || '--'} | {stock.board > 0 ? `${stock.board}板` : '非连板'} | 成交
                        {formatAshareAmount(stock.amount)}
                      </div>
                      <div className="text-[#6b5a47]">
                        主驱动 {translateEnglishSegments(stock.primaryThemeLabel || '--')} | 角色{' '}
                        {stockTimingRoleLabel(stock.timingRole)} | 归因 {stock.themeAlignmentScore || 0}
                      </div>
                      <div className="text-[#8e2a1b]">
                        {stock.coreEligible ? '核心观察股' : '候选观察股'} |{' '}
                        {stockLeaderStatusLabel(stock.leaderStatus)}
                      </div>
                      {stock.themeNote ? (
                        <div className="mt-1 rounded-[10px] border border-[rgba(140,122,100,0.45)] bg-[rgba(248,242,228,0.72)] px-2 py-1 text-[10px] leading-4 text-[#6b5a47]">
                          {translateEnglishSegments(stock.themeNote)}
                        </div>
                      ) : null}
                    </div>
                  ))
                ) : (
                  <div className="rounded-[12px] border border-dashed border-[#8c7a64] px-3 py-2 text-[11px] text-[#6b5a47]">
                    暂无足够匹配的A股核心股
                  </div>
                )}
              </div>

              <div className="mt-3 space-y-2 text-[11px] leading-5 text-[#6b5a47]">
                <div>
                  盘前确认：{(item.watchPoints || []).slice(0, 2).join('；') || '--'}
                </div>
                <div>
                  风险提示：{(item.risks || []).slice(0, 2).join('；') || '--'}
                </div>
              </div>
            </article>
          ))}
        </div>
      ) : (
        <div className="mt-3 rounded-[14px] border border-dashed border-[#8c7a64] px-3 py-6 text-[12px] text-[#6b5a47]">
          {emptyText}
        </div>
      )}
    </div>
  );
}

const ExternalWindPage: React.FC = () => {
  const { selectedDate } = useTimeMachine(); // 当前页面查看的 A 股交易日期。
  const [payload, setPayload] = useState<ExternalWindData>(EMPTY_DATA); // 外围风向完整返回结果。
  const [loading, setLoading] = useState(false); // 页面加载状态。
  const [error, setError] = useState(''); // 页面错误提示。

  const queryDate = selectedDate === 'today' ? undefined : selectedDate; // today 交给后端自行解析，历史日期直接带参。

  useEffect(() => {
    let cancelled = false;

    const load = async () => { // 根据时间机器日期加载外围风向归档数据。
      setLoading(true);
      setError('');
      try {
        const next = await fetchExternalWind(queryDate);
        if (!cancelled) {
          setPayload(next);
        }
      } catch {
        if (!cancelled) {
          setError('外围风向归档加载失败，请稍后重试。');
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    };

    void load();
    return () => {
      cancelled = true;
    };
  }, [queryDate]);

  const strongestSector = payload.usSectorWinners[0];
  const weakestSector = payload.usSectorLosers[0];
  const strongestIndustry = payload.usIndustryWinners[0];
  const weakestIndustry = payload.usIndustryLosers[0];
  const sectorEmptyText = isMissing(payload, 'us_sector_snapshot') ? '未获取' : '暂无归档数据';
  const industryEmptyText = isMissing(payload, 'us_industry_snapshot') ? '未获取' : '暂无归档数据';
  const mappingEmptyText = isMissing(payload, 'a_share_reference_context') ? '未获取' : '暂无映射方向';

  const marketTone = useMemo(() => {
    if (isMissing(payload, 'us_indices') || isMissing(payload, 'rates')) {
      return '未获取';
    }
    const upCount = payload.usIndices.filter((row) => row.status === 'up').length;
    const downCount = payload.usIndices.filter((row) => row.status === 'down').length;
    const us10y = payload.rates.find((row) => row.name.includes('美国10Y'));

    if (downCount > upCount && us10y?.status === 'up') {
      return '风险偏好承压';
    }
    if (upCount > downCount && us10y?.status !== 'up') {
      return '风险偏好修复';
    }
    return '结构分化';
  }, [payload.missingSections, payload.rates, payload.usIndices]);

  const actualTradeDate = payload.tradeDate || queryDate || '最近归档交易日';
  const reportBody = useMemo(() => normalizeReportBody(payload.usCloseReport), [payload.usCloseReport]);
  const reportStatus = useMemo(() => {
    if (payload.archiveState === 'completed') {
      return payload.missingSections.length > 0 ? '部分归档' : '已归档';
    }
    if (payload.archiveState === 'analyzing') {
      return '报告生成中';
    }
    if (
      payload.archiveState === 'ready_for_analysis' ||
      payload.archiveState === 'ready_for_analysis_forced'
    ) {
      return '等待生成';
    }
    if (payload.archiveState === 'collecting') {
      return '数据收集中';
    }
    return loading ? '加载中' : '待归档';
  }, [loading, payload.archiveState, payload.missingSections.length]);
  const reportStatusClass =
    payload.archiveState === 'completed' && payload.missingSections.length === 0
      ? 'text-green-500'
      : 'text-yellow-500';
  const marketBoardSourceValue =
    isMissing(payload, 'us_sector_snapshot') && isMissing(payload, 'us_industry_snapshot')
      ? '未获取'
      : (payload.marketBoardSource || '--');

  return (
    <div className="app-page">
      <NavBar />
      <SubNavBar
        leftActions={
          <div className="text-[11px] text-gray-500">
            外围风向现在只展示美股收盘后的静态归档，用于 A 股盘前判断与历史复盘。
          </div>
        }
        rightActions={
          <>
            <span className="text-[11px] text-gray-500">
              A股交易日 <span className="font-mono text-gray-300">{actualTradeDate}</span>
            </span>
            <span className={`text-[11px] ${reportStatusClass}`}>
              {reportStatus}
            </span>
          </>
        }
      />

      <div className="flex-1 overflow-y-auto custom-scrollbar px-4 py-4 md:px-6 md:py-6">
        <div className="mx-auto max-w-[1380px] space-y-5">
          <section className="rounded-[28px] border border-[#3b2e21] bg-[#f8f2e4] p-5 md:p-6">
            <div className="rounded-[22px] border border-[#8c7a64] bg-[#f6efdf] px-5 py-5">
              <p className="text-[11px] uppercase tracking-[0.18em] text-[#8e2a1b]">
                Overseas Close Archive
              </p>
              <h2 className="mt-2 text-[30px] font-semibold leading-[1.1] text-[#1f1a15] md:text-[36px]">
                外围风向归档
              </h2>
              <p className="mt-3 max-w-[920px] text-[13px] leading-7 text-[#6b5a47]">
                页面重点收敛为三层内容：先看收盘映射报告，再看昨夜美股总览，最后看核心信号与板块行业强弱。
                这样保留完整要素的同时，避免页面过宽过长。
              </p>
            </div>

            <div className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
              <ArchiveStat label="A股交易日" value={actualTradeDate} />
              <ArchiveStat label="对应美股日" value={missingValue(payload, 'us_close_report', payload.usCloseReportUsTradeDate)} />
              <ArchiveStat label="A股参考日" value={payload.aShareFocusDate || '--'} />
              <ArchiveStat label="归档状态" value={reportStatus} />
              <ArchiveStat label="数据来源" value={marketBoardSourceValue} />
              <ArchiveStat label="归档时间" value={payload.finalSyncAt || '--'} />
              <ArchiveStat label="报告时间" value={missingValue(payload, 'us_close_report', payload.usCloseReportGeneratedAt)} />
            </div>

            {error ? (
              <div className="mt-4 rounded-[18px] border border-[#b35a4f] bg-[#f2d9d4] px-4 py-3 text-[12px] text-[#8e2a1b]">
                {error}
              </div>
            ) : null}
          </section>

          <section className="grid gap-5 xl:grid-cols-[minmax(0,1.35fr)_360px]">
            <Panel title="收盘映射报告" subtitle="报告保持为单篇文章，便于顺序阅读。">
              {reportBody ? (
                <article className="rounded-[18px] border border-[#8c7a64] bg-[#f6efdf] px-5 py-5">
                  <div className="whitespace-pre-wrap text-[13px] leading-7 text-[#3f3124]">
                    {reportBody}
                  </div>
                </article>
              ) : (
                <div className="rounded-[18px] border border-dashed border-[#8c7a64] px-4 py-10 text-[12px] text-[#6b5a47]">
                  {payload.archiveState === 'completed' ? '最终报告未生成。' : '基础数据仍在收集，报告尚未生成。'}
                </div>
              )}
            </Panel>

            <Panel title="昨日美股总览" subtitle="把最值得先看的判断压缩到这里。">
              <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-1">
                <SummaryTile eyebrow="市场基调" title="昨夜总体判断" value={marketTone} />
                <SummaryTile
                  eyebrow="最强板块"
                  title={appendTranslation(strongestSector?.sector || sectorEmptyText)}
                  value={strongestSector ? formatPct(strongestSector.changePct) : sectorEmptyText}
                  tone={strongestSector ? (strongestSector.changePct >= 0 ? 'up' : 'down') : 'flat'}
                />
                <SummaryTile
                  eyebrow="最弱板块"
                  title={appendTranslation(weakestSector?.sector || sectorEmptyText)}
                  value={weakestSector ? formatPct(weakestSector.changePct) : sectorEmptyText}
                  tone={weakestSector ? (weakestSector.changePct >= 0 ? 'up' : 'down') : 'flat'}
                />
                <SummaryTile
                  eyebrow="最强行业"
                  title={appendTranslation(strongestIndustry?.industry || industryEmptyText)}
                  value={strongestIndustry ? formatPct(strongestIndustry.changePct) : industryEmptyText}
                  tone={strongestIndustry ? (strongestIndustry.changePct >= 0 ? 'up' : 'down') : 'flat'}
                />
                <SummaryTile
                  eyebrow="最弱行业"
                  title={appendTranslation(weakestIndustry?.industry || industryEmptyText)}
                  value={weakestIndustry ? formatPct(weakestIndustry.changePct) : industryEmptyText}
                  tone={weakestIndustry ? (weakestIndustry.changePct >= 0 ? 'up' : 'down') : 'flat'}
                />
              </div>
            </Panel>
          </section>

          <Panel
            title="A股映射主线"
            subtitle={`核心股从 ${payload.aShareFocusDate || '--'} 的A股收盘数据里筛选，LongCat再做隔夜映射解释。`}
          >
            <div className="space-y-4">
              <MappingCard title="正向映射" items={payload.positiveMappings} emptyText={mappingEmptyText} />
              <MappingCard title="负向映射" items={payload.negativeMappings} emptyText={mappingEmptyText} />
            </div>
          </Panel>

          <Panel title="核心信号" subtitle="把指数、利率、汇率压成一组模块，名称和值统一左右对齐。">
            <div className="grid gap-4 xl:grid-cols-3">
              <SignalColumn title="美股主要指数" rows={payload.usIndices} emptyText={isMissing(payload, 'us_indices') ? '未获取' : '暂无归档数据'} />
              <SignalColumn title="利率信号" rows={payload.rates} emptyText={isMissing(payload, 'rates') ? '未获取' : '暂无归档数据'} />
              <SignalColumn title="汇率信号" rows={payload.fx} emptyText={isMissing(payload, 'fx') ? '未获取' : '暂无归档数据'} />
            </div>
          </Panel>

          <Panel title="板块强弱" subtitle="每个模块取前6条，按两排三列展示，便于横向比较。">
            <div className="space-y-4">
              <RankGrid title="板块涨幅前列" rows={payload.usSectorWinners} mode="sector" emptyText={sectorEmptyText} />
              <RankGrid title="板块跌幅前列" rows={payload.usSectorLosers} mode="sector" emptyText={sectorEmptyText} />
            </div>
          </Panel>

          <Panel title="行业强弱" subtitle="行业层也统一为前6条的两排三列展示。">
            <div className="space-y-4">
              <RankGrid title="行业涨幅前列" rows={payload.usIndustryWinners} mode="industry" emptyText={industryEmptyText} />
              <RankGrid title="行业跌幅前列" rows={payload.usIndustryLosers} mode="industry" emptyText={industryEmptyText} />
            </div>
          </Panel>
        </div>
      </div>
    </div>
  );
};

export default ExternalWindPage;
