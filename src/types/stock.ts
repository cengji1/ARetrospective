/*
 * 文件说明：股票类型定义文件。
 * 作用：集中声明前端业务数据结构，给页面、组件和接口服务提供类型约束。
 */

// ==========================================
// 核心数据类型定义
// ==========================================

/** 涨停个股 */
export interface Stock {  // 定义 Stock 接口，说明对象应该具备哪些字段。
  code: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  limitPct: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  price: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  amount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  floatVal: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  totalVal: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  turnover: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sealMoney: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  firstTime: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sealTime: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  openCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  board: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  concepts: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  reason: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  analysisTitle?: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  analysis?: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  boardHint?: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  articleUrl?: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

/** 复盘页筛选状态 */
export interface FilterState {  // 定义 FilterState 接口，说明对象应该具备哪些字段。
  boardMin: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  boardMax: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  marketCapMin: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  marketCapMax: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  turnoverMin: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  turnoverMax: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sealMoneyMin: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sealMoneyMax: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  searchQuery: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

/** 排序配置 */
export interface SortConfig {  // 定义 SortConfig 接口，说明对象应该具备哪些字段。
  field: keyof Stock | ''; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  order: 'asc' | 'desc'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

// ==========================================
// 首页数据类型
// ==========================================

export interface MarketIndex {  // 定义 MarketIndex 接口，说明对象应该具备哪些字段。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  value: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  change: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  amount: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  status: 'up' | 'down' | 'flat'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface MarketSentiment {  // 定义 MarketSentiment 接口，说明对象应该具备哪些字段。
  score: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  temperature: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  limitUpCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  limitDownCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  friedRate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  yesterdayPremium: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface HomeMarket {  // 定义 HomeMarket 接口，说明对象应该具备哪些字段。
  indices: MarketIndex[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sentiment: MarketSentiment; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  distribution: { up: number; down: number; flat: number }; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  coreCompare?: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    baselineDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    limitUpDelta: number | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    limitDownDelta: number | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    promotionSuccessDelta: number | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    promotionRateDelta: number | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    totalAmountDelta: number | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  } | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface IntradayCandidate {  // 定义 IntradayCandidate 接口，说明对象应该具备哪些字段。
  code: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  snapshotTime: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  latestPrice: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  pctChange: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  openPct: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  highPct: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  turnover: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  amount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  volume: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  limitUpPrice: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  distanceToLimit: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  hitLimitUp: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  candidateScore: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  signal: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  auctionPrice: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  auctionAmount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  auctionVolume: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  auctionAtLimit: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  auctionTime: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface IntradayAuctionOverview {  // 定义 IntradayAuctionOverview 接口，说明对象应该具备哪些字段。
  totalCandidates: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  atLimitCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  hitLimitCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  auctionLimitCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  maxAuctionAmount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  maxAuctionCode: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  maxAuctionName: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface IntradaySnapshotData {  // 定义 IntradaySnapshotData 接口，说明对象应该具备哪些字段。
  requestedDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  actualDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  snapshotTime: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  marketOpen: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  stale: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  candidates: IntradayCandidate[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  auctionOverview: IntradayAuctionOverview; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface AuctionPoolSummary {  // 定义 AuctionPoolSummary 接口，说明对象应该具备哪些字段。
  tag: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  label: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  count: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface AuctionOverview {  // 定义 AuctionOverview 接口，说明对象应该具备哪些字段。
  totalStocks: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  availableQuoteCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  auctionMetricCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  auctionMetricsAvailable: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  auctionMetricsStatus: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  auctionMetricsMessage: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  limitOpenCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  hitLimitCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  strongOpenCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  upOpenCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  flatOpenCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  downOpenCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  avgOpenPct: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  avgLatestPct: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  maxAuctionAmount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  maxAuctionCode: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  maxAuctionName: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface AuctionStockRow {  // 定义 AuctionStockRow 接口，说明对象应该具备哪些字段。
  code: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  poolTags: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  primaryPoolTag: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sector: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  floatVal: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  yesterdayBoard: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  previousClose: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  openPrice: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  openPct: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  latestPrice: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  latestPct: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sectorAuctionPct: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  limitUpPrice: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  auctionPrice: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  auctionAmount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  auctionVolume: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  auctionTime: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  pct0915: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  pct0920: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  pct0925: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sealAmount0915: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sealAmount0920: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sealAmount0925: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  auctionAtLimit: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  hitLimitUp: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  liveAmount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  turnover: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  reason: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  signal: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface AuctionSectorRow {  // 定义 AuctionSectorRow 接口，说明对象应该具备哪些字段。
  sector: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  stockCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  limitOpenCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  hitLimitCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  strongOpenCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  avgOpenPct: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  avgLatestPct: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  avgAuctionAmount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderCode: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderName: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderOpenPct: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface AuctionSnapshotData {  // 定义 AuctionSnapshotData 接口，说明对象应该具备哪些字段。
  requestedDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  actualDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  previousTradeDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  previousPreviousTradeDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  snapshotTime: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  marketOpen: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  stale: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  poolSummaries: AuctionPoolSummary[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  overview: AuctionOverview; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  stocks: AuctionStockRow[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sectors: AuctionSectorRow[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface LadderStock {  // 定义 LadderStock 接口，说明对象应该具备哪些字段。
  code: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  concept: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface LadderTier {  // 定义 LadderTier 接口，说明对象应该具备哪些字段。
  board: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  stocks: LadderStock[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface SectorHeatmap {  // 定义 SectorHeatmap 接口，说明对象应该具备哪些字段。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  change: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  flow: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  strength: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface NewsItem {  // 定义 NewsItem 接口，说明对象应该具备哪些字段。
  time: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  title: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  type: 'red' | 'warn' | 'normal'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface SentimentHistory {  // 定义 SentimentHistory 接口，说明对象应该具备哪些字段。
  date: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  score: number;        // 情绪分
  limitUpCount: number; // 涨停家数
  friedRate: number;    // 炸板率
  premium: number;      // 昨日涨停今日溢价（%）
}

export interface FriedStock extends Stock {  // 定义 FriedStock 接口，说明对象应该具备哪些字段。
  maxLimitPct: number; // 最高涨幅（通常是 10%）
  breakTime: string;   // 首次炸板时间
}

// ==========================================
// 龙虎榜数据类型
// ==========================================

export interface DragonSeat {  // 定义 DragonSeat 接口，说明对象应该具备哪些字段。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  amount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  tag: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface DragonSeats {  // 定义 DragonSeats 接口，说明对象应该具备哪些字段。
  buySeats: DragonSeat[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sellSeats: DragonSeat[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface StockHistoryRecord {  // 定义 StockHistoryRecord 接口，说明对象应该具备哪些字段。
  date: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  type: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  nextOpen: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  nextClose: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  name?: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface StockHistory {  // 定义 StockHistory 接口，说明对象应该具备哪些字段。
  winRate: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  avgPremium: number | string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  records: StockHistoryRecord[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface DragonTigerItem {  // 定义 DragonTigerItem 接口，说明对象应该具备哪些字段。
  code: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  price: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  limitPct: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  reason: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  netAmount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  type: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  score: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  composition: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    institution: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    youzi: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    north: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    retail: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  };
  stockHistory: StockHistory; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  day1: DragonSeats; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  day3: DragonSeats; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  boardPeriod?: 'day1' | 'day3'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  boardLabel?: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  featuredYouziNames?: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  hasTwang?: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sectors?: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  primarySector?: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sidebarSeatMarks?: Array<{ // 执行当前语句，完成该位置对应的数据处理或流程控制。
    name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    side: '买' | '卖' | 'T'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  }>; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  dominantSeatCategory?: '游资' | '机构' | '散户' | '量化' | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface DragonSectorSummary {  // 定义 DragonSectorSummary 接口，说明对象应该具备哪些字段。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  stockCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  codes: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  totalNetAmount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  institutionNetAmount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  youziNetAmount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  retailNetAmount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  quantNetAmount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  northNetAmount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

// ==========================================
// 市场生态数据类型
// ==========================================

/** 连板晋级统计 */
export interface PromotionStat {  // 定义 PromotionStat 接口，说明对象应该具备哪些字段。
  fromBoard: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  toBoard: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  total: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  success: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  rate: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

/** 昨日涨停池统计 */
export interface YesterdayLimitUpStats {  // 定义 YesterdayLimitUpStats 接口，说明对象应该具备哪些字段。
  date: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  totalCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  avgPct: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  successRate: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  failRate: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  greenRate: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  profitEffect: 'Strong' | 'Neutral' | 'Weak'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

/** 个股诊断 */
export interface StockDiagnosis {  // 定义 StockDiagnosis 接口，说明对象应该具备哪些字段。
  code: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  score: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  dimensions: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    emotion: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    money: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    trend: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    sector: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    hotspot: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    position: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  };
  comment: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface StockDiagnosisEvidence {  // 定义 StockDiagnosisEvidence 接口，说明对象应该具备哪些字段。
  id: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  title: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  source: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  publishedAt: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  url: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  entityType: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  entityKey: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface StockAiDiagnosis {  // 定义 StockAiDiagnosis 接口，说明对象应该具备哪些字段。
  requestedDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  actualDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  code: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  mode: 'rules_only' | 'longcat_enhanced'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  engineLabel: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  score: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  localConfidence: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  confidence: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  canSearchWeb: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  webSearchUsed: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  llmUsed: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  abstain: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  dimensions: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
    emotion: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    money: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    trend: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    sector: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    hotspot: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
    position: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  };
  tags: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  comment: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  llmSummary: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  bullCase: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  bearCase: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  catalysts: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  risks: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  evidenceIds: number[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  evidence: StockDiagnosisEvidence[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  updatedAt: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface StockThemeTag {  // 定义 StockThemeTag 接口，说明对象应该具备哪些字段。
  key: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  label: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  score: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface StockThemeCatalyst {  // 定义 StockThemeCatalyst 接口，说明对象应该具备哪些字段。
  themeKey: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  themeLabel: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  direction: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  usDriver: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface StockThemeEvidence {  // 定义 StockThemeEvidence 接口，说明对象应该具备哪些字段。
  id: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  title: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  rawText: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sourceType: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  factType: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  actionType: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sourceDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  freshnessBucket: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  counterparty: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  quantitySignals: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  themeCandidates: StockThemeTag[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sourceStrengthScore: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  directnessScore: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  evidenceScore: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface StockThemeAnalysisSnapshot {  // 定义 StockThemeAnalysisSnapshot 接口，说明对象应该具备哪些字段。
  requestedDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  actualDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  mode: 'close' | 'external'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  code: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  version: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  themeStatus: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  primaryThemeKey: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  primaryThemeLabel: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  parentThemeKey: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  parentThemeLabel: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  confidence: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  timingRole: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderStatus: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderCode: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderName: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderFirstTime: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  coreEligible: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  companyEvidenceScore: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  marketConfirmationScore: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  catalystAlignmentScore: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  themeAlignmentScore: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  themeNote: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  peerContext: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  primaryTheme: StockThemeTag | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  secondaryThemes: StockThemeTag[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  backgroundThemes: StockThemeTag[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  driverEvidence: StockThemeEvidence[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  linkedExternalCatalysts: StockThemeCatalyst[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  updatedAt: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface StockThemeBoardStock {  // 定义 StockThemeBoardStock 接口，说明对象应该具备哪些字段。
  code: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  name: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  board: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  amount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  floatVal: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  firstTime: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  sealTime: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  openCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  reason: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  concepts: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  themeStatus: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  primaryThemeKey: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  primaryThemeLabel: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  parentThemeKey: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  parentThemeLabel: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  confidence: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  timingRole: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderStatus: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderCode: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderName: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderFirstTime: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  coreEligible: boolean; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  companyEvidenceScore: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  marketConfirmationScore: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  themeAlignmentScore: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  themeNote: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  displayThemeKey: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  displayThemeLabel: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  memberTier: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  driverEvidence: StockThemeEvidence[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface StockThemeBoardGroup {  // 定义 StockThemeBoardGroup 接口，说明对象应该具备哪些字段。
  groupKey: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  themeKey: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  themeLabel: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  groupKind: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  themeStatus: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  parentThemeKey: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  parentThemeLabel: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  dominantParentLabels: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  catalystType: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  catalystSummary: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  catalystTags: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  manualBoardName: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  manualBoardReason: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  themeHeatScore: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  stockCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  coreStockCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  maxBoard: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  firstLimitTime: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderCode: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderName: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderFirstTime: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderStatus: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  memberCounts: Record<string, number>;  // 渲染 <string> 元素或组件，组成当前页面的一部分界面。
  roleCounts: Record<string, number>;  // 渲染 <string> 元素或组件，组成当前页面的一部分界面。
  stocks: StockThemeBoardStock[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface StockThemeBattleLeg {  // 定义 StockThemeBattleLeg 接口，说明对象应该具备哪些字段。
  legKey: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  legLabel: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  legRole: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  themeCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  stockCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  pureStockCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  maxBoard: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderName: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leaderFirstTime: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  catalystSummary: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  displayLenses: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  themeKeys: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface StockThemeBattle {  // 定义 StockThemeBattle 接口，说明对象应该具备哪些字段。
  battleKey: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  battleLabel: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  axis: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  attentionScore: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  cohesionScore: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  aggregationMode: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  rankingIndex: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  displayLenses: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  primaryLens: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  secondaryLenses: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  themeCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  totalStockCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  pureStockCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  maxBoard: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  topThemeLabel: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  topLeaderName: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leadLeg: StockThemeBattleLeg | null; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  diffusionLegs: StockThemeBattleLeg[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  parallelLegs: StockThemeBattleLeg[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  leadSummary: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  diffusionSummary: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  parallelSummary: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  summarySentence: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  manualBoardName: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  manualBoardReason: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface StockThemeBoardSummary {  // 定义 StockThemeBoardSummary 接口，说明对象应该具备哪些字段。
  themeCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  strongThemeCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  emergingThemeCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  uncertainStockCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  totalStockCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  battleCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  eventGroupCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  dayTopology: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  rankingShape: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  topBattleLabel: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  topThemeLabel: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  topLeaderName: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  topBattleSentence: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  highestBoard: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  manualBoardSource: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  manualBoardCount: number; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  manualBoardTopLabels: string[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

export interface StockThemeBoardSnapshot {  // 定义 StockThemeBoardSnapshot 接口，说明对象应该具备哪些字段。
  requestedDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  actualDate: string; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  mode: 'close'; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  summary: StockThemeBoardSummary; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  battles: StockThemeBattle[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  eventAxis: StockThemeBoardGroup[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  themes: StockThemeBoardGroup[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
  uncertainStocks: StockThemeBoardStock[]; // 执行当前语句，完成该位置对应的数据处理或流程控制。
}

