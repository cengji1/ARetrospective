/*
 * 文件说明：AI 报告弹窗组件。
 * 作用：服务于首页短线看盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useEffect, useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { generateDailyReport } from '../../utils/reportGenerator'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import type {
  FriedStock,
  HomeMarket,
  LadderTier,
  NewsItem,
  PromotionStat,
  Stock,
} from '../../types/stock';

interface AiReportModalProps {
  isOpen: boolean;
  onClose: () => void;
  market: HomeMarket;
  ladder: LadderTier[];
  stocks: Stock[];
  promotionStats: PromotionStat[];
  friedStocks: FriedStock[];
  newsFeed: NewsItem[];
  dragonRows: { code: string; name: string }[];
  cycleResult?: {
    phase: string;
    label: string;
    description: string;
    suggestion: string;
    color: string;
    confidence: number;
  } | null;
  reportDate?: string;
  requestedDate?: string;
  marketDataAvailable?: boolean;
}

const AiReportModal: React.FC<AiReportModalProps> = ({
  isOpen,
  onClose,
  market,
  ladder,
  stocks,
  promotionStats,
  friedStocks,
  newsFeed,
  dragonRows,
  cycleResult,
  reportDate,
  requestedDate,
  marketDataAvailable,
}) => {
  const [report, setReport] = useState(''); // 声明 report 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [copied, setCopied] = useState(false); // 声明 copied 状态，用来驱动当前组件对应的界面数据和交互结果。

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (!isOpen) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    setReport( // 更新 Report 对应的组件状态，驱动界面内容或交互反馈同步变化。
      generateDailyReport({
        market,
        ladder,
        stocks,
        promotionStats,
        friedStocks,
        newsFeed,
        dragonRows,
        cycleResult,
        date: reportDate,
        requestedDate,
        marketDataAvailable,
      }),
    );
    setCopied(false); // 更新 Copied 对应的组件状态，驱动界面内容或交互反馈同步变化。
  }, [
    cycleResult,
    dragonRows,
    friedStocks,
    isOpen,
    ladder,
    market,
    marketDataAvailable,
    newsFeed,
    promotionStats,
    reportDate,
    requestedDate,
    stocks,
  ]);

  const handleCopy = () => { // 定义 handleCopy 这段可复用处理逻辑，集中处理当前组件的业务行为。
    navigator.clipboard.writeText(report);
    setCopied(true); // 更新 Copied 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setTimeout(() => setCopied(false), 2000); // 更新 Timeout 对应的组件状态，驱动界面内容或交互反馈同步变化。
  };

  if (!isOpen) return null; // 判断当前条件是否成立，再决定是否进入后续处理分支。

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
      <div className="bg-[#f8f2e4] border border-[#3b2e21] rounded-lg shadow-2xl w-full max-w-lg flex flex-col max-h-[85vh] animate-fade-in-up">
        <div className="flex items-center justify-between px-4 py-3 border-b border-[#3b2e21] bg-gradient-to-r from-blue-900/20 to-purple-900/20">
          <div className="flex items-center gap-2 text-blue-400">
            <Icons.Sparkles size={18} />
            <h2 className="font-bold text-base">
              {'AI \u667a\u80fd\u590d\u76d8\u65e5\u62a5'}
            </h2>
          </div>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-white transition-colors"
          >
            <Icons.X size={20} />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-4 custom-scrollbar">
          <pre className="whitespace-pre-wrap font-sans text-sm text-gray-300 leading-relaxed bg-[#f6efdf] p-4 rounded border border-[#eadfcb]">
            {report}
          </pre>
        </div>

        <div className="p-4 border-t border-[#3b2e21] flex justify-end gap-3 bg-[#f8f2e4]">
          <button
            onClick={onClose}
            className="px-4 py-2 text-xs font-bold text-gray-400 hover:text-white transition-colors"
          >
            {'\u5173\u95ed'}
          </button>
          <button
            onClick={handleCopy}
            className={`px-4 py-2 text-xs font-bold rounded flex items-center gap-2 transition-all ${
              copied
                ? 'bg-green-600 text-white shadow-[0_0_10px_rgba(22,163,74,0.4)]'
                : 'bg-blue-600 hover:bg-blue-500 text-white shadow-[0_0_10px_rgba(37,99,235,0.4)]'
            }`}
          >
            {copied ? (
              <>
                <Icons.Activity size={14} /> {'\u5df2\u590d\u5236'}
              </>
            ) : (
              <>
                <Icons.FileText size={14} /> {'\u4e00\u952e\u590d\u5236'}
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
};

export default AiReportModal;
