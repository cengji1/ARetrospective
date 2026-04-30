/*
 * 文件说明：交易日记组件。
 * 作用：服务于我的复盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useEffect, useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import { useTimeMachine } from '../../context/TimeMachineContext'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import {
  createTrade,
  fetchDiary,
  fetchTrades,
  removeTradeById,
  saveDiary,
} from '../../services/userService';
import type { TradeRecord } from '../../types/my'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import TradeRecordForm from './TradeRecordForm'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

const TradeJournal: React.FC = () => {
  const { selectedDate, todayStr } = useTimeMachine(); // 声明 { selected Date, today Str } 变量，保存后续逻辑反复要使用的中间结果。
  const dateStr = selectedDate === 'today' ? todayStr : selectedDate; // 声明 date Str 变量，保存后续逻辑反复要使用的中间结果。
  const [showForm, setShowForm] = useState(false); // 声明 showForm 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [note, setNote] = useState(''); // 声明 note 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [trades, setTrades] = useState<TradeRecord[]>([]); // 声明 trades 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [isLoading, setIsLoading] = useState(false); // 声明 isLoading 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [lastSavedDiary, setLastSavedDiary] = useState(''); // 声明 lastSavedDiary 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [error, setError] = useState(''); // 声明 error 状态，用来驱动当前组件对应的界面数据和交互结果。

  const dayPnl = trades
    .filter((item) => item.type === 'sell' && item.pnl !== undefined) // 按当前条件过滤列表，只保留后续界面需要展示的那部分数据。
    .reduce((sum, item) => sum + (item.pnl || 0), 0);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    let cancelled = false; // 声明 cancelled 变量，用来在后续分支处理中逐步更新这份临时结果。
    const load = async () => { // 定义异步函数 load，负责请求数据或执行当前交互对应的业务流程。
      setIsLoading(true); // 更新 Is Loading 对应的组件状态，驱动界面内容或交互反馈同步变化。
      setError(''); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
      try {
        const [loadedTrades, diary] = await Promise.all([ // 并行执行多项异步请求，减少整体等待时间。
          fetchTrades(dateStr),
          fetchDiary(dateStr),
        ]);
        if (!cancelled) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setTrades(loadedTrades); // 更新 Trades 对应的组件状态，驱动界面内容或交互反馈同步变化。
          setNote(diary.content); // 更新 Note 对应的组件状态，驱动界面内容或交互反馈同步变化。
          setLastSavedDiary(diary.content); // 更新 Last Saved Diary 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      } catch (loadError) { // 捕获上方异步请求或业务处理过程中抛出的异常。
        console.error('加载交易日记数据失败:', loadError);
        if (!cancelled) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setTrades([]); // 更新 Trades 对应的组件状态，驱动界面内容或交互反馈同步变化。
          setNote(''); // 更新 Note 对应的组件状态，驱动界面内容或交互反馈同步变化。
          setLastSavedDiary(''); // 更新 Last Saved Diary 对应的组件状态，驱动界面内容或交互反馈同步变化。
          setError('交易记录或复盘笔记加载失败，请稍后重试。'); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      } finally { // 无论前面的成功或失败结果如何，都在这里收尾清理状态。
        if (!cancelled) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setIsLoading(false); // 更新 Is Loading 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      }
    };
    void load();

    return () => {
      cancelled = true;
    };
  }, [dateStr]);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    const timer = window.setTimeout(() => { // 更新 Timeout 对应的组件状态，驱动界面内容或交互反馈同步变化。
      if (isLoading || note === lastSavedDiary) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
        return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      }

      const persist = async () => { // 定义异步函数 persist，负责请求数据或执行当前交互对应的业务流程。
        try {
          await saveDiary(dateStr, note); // 等待这一步异步处理完成后，再继续执行后续逻辑。
          setLastSavedDiary(note); // 更新 Last Saved Diary 对应的组件状态，驱动界面内容或交互反馈同步变化。
          setError(''); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
        } catch (saveError) { // 捕获上方异步请求或业务处理过程中抛出的异常。
          console.error('保存复盘日记失败:', saveError);
          setError('复盘笔记保存失败，请稍后重试。'); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      };
      void persist();
    }, 500);

    return () => window.clearTimeout(timer);
  }, [dateStr, isLoading, lastSavedDiary, note]);

  const handleAddTrade = (trade: Omit<TradeRecord, 'id' | 'createdAt'>) => { // 定义 handleAddTrade 这段可复用处理逻辑，集中处理当前组件的业务行为。
    const persist = async () => { // 定义异步函数 persist，负责请求数据或执行当前交互对应的业务流程。
      try {
        const created = await createTrade(trade); // 等待这一步异步处理完成后，再继续执行后续逻辑。
        setTrades((prev) => [created, ...prev]); // 更新 Trades 对应的组件状态，驱动界面内容或交互反馈同步变化。
        setError(''); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
      } catch (saveError) { // 捕获上方异步请求或业务处理过程中抛出的异常。
        console.error('新增交易记录失败:', saveError);
        setError('新增交易记录失败，请稍后重试。'); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
      }
    };
    void persist();
  };

  const handleRemoveTrade = (id: string) => { // 定义 handleRemoveTrade 这段可复用处理逻辑，集中处理当前组件的业务行为。
    const persist = async () => { // 定义异步函数 persist，负责请求数据或执行当前交互对应的业务流程。
      try {
        await removeTradeById(id); // 等待这一步异步处理完成后，再继续执行后续逻辑。
        setTrades((prev) => prev.filter((item) => item.id !== id)); // 更新 Trades 对应的组件状态，驱动界面内容或交互反馈同步变化。
        setError(''); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
      } catch (saveError) { // 捕获上方异步请求或业务处理过程中抛出的异常。
        console.error('删除交易记录失败:', saveError);
        setError('删除交易记录失败，请稍后重试。'); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
      }
    };
    void persist();
  };

  return (
    <div className="h-full overflow-y-auto custom-scrollbar p-4 space-y-4">
      <div className="bg-[#f8f2e4] rounded-lg border border-[#3b2e21]">
        <div className="flex items-center justify-between px-4 py-2.5 border-b border-[#3b2e21]">
          <div className="flex items-center gap-2">
            <Icons.FileText size={14} className="text-blue-400" />
            <span className="text-xs font-bold text-gray-200">今日操作记录</span>
            <span className="text-[10px] text-gray-500">{dateStr}</span>
          </div>
          <button
            onClick={() => setShowForm(true)} // 更新 Show Form 对应的组件状态，驱动界面内容或交互反馈同步变化。
            className="flex items-center gap-1 px-2.5 py-1 text-[10px] rounded bg-blue-600 text-white hover:bg-blue-500 transition-colors font-bold"
          >
            + 新增记录
          </button>
        </div>

        {error && (
          <div className="px-4 py-2 border-b border-yellow-800/40 bg-yellow-900/20 text-[11px] text-yellow-300">
            {error}
          </div>
        )}

        {isLoading ? (
          <div className="px-4 py-8 text-center text-gray-600 text-xs">加载中...</div>
        ) : trades.length === 0 ? (
          <div className="px-4 py-8 text-center text-gray-600 text-xs">暂无操作记录，点击"新增记录"开始</div>
        ) : (
          <div className="divide-y divide-[#eadfcb]">
            {trades.map((item) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
              <div key={item.id} className="px-4 py-3 flex items-start gap-3">
                <span
                  className={`text-[10px] px-1.5 py-0.5 rounded font-bold shrink-0 mt-0.5 ${
                    item.type === 'buy'
                      ? 'bg-red-900/40 text-red-400'
                      : 'bg-green-900/40 text-green-400'
                  }`}
                >
                  {item.type === 'buy' ? '买入' : '卖出'}
                </span>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-bold text-gray-200">{item.name}</span>
                    <span className="text-[10px] font-mono text-gray-500">{item.code}</span>
                  </div>
                  <div className="flex items-center gap-3 mt-1 text-[10px] text-gray-500">
                    <span>价格 <span className="text-gray-300 font-mono">{item.price}</span></span>
                    <span>数量 <span className="text-gray-300 font-mono">{item.quantity}股</span></span>
                    <span>金额 <span className="text-gray-300 font-mono">{(item.price * item.quantity).toLocaleString()}</span></span>
                    {item.pnl !== undefined && (
                      <span className={item.pnl >= 0 ? 'text-red-400' : 'text-green-400'}>
                        盈亏 <span className="font-mono font-bold">{item.pnl >= 0 ? '+' : ''}{item.pnl}</span>
                      </span>
                    )}
                  </div>
                  {item.reason && (
                    <div className="mt-1 text-[10px] text-gray-500">
                      {item.type === 'buy' ? '买入' : '卖出'}理由: {item.reason}
                    </div>
                  )}
                </div>
                <button
                  onClick={() => handleRemoveTrade(item.id)}
                  className="text-gray-700 hover:text-red-400 shrink-0 mt-1"
                >
                  <Icons.X size={12} />
                </button>
              </div>
            ))}
          </div>
        )}

        {trades.some((item) => item.type === 'sell') && (
          <div className="px-4 py-2.5 border-t border-[#3b2e21] flex items-center justify-between">
            <span className="text-xs text-gray-500">今日盈亏</span>
            <span
              className={`text-sm font-mono font-bold ${
                dayPnl >= 0 ? 'text-red-400' : 'text-green-400'
              }`}
            >
              {dayPnl >= 0 ? '+' : ''}{dayPnl.toLocaleString()} 元
            </span>
          </div>
        )}
      </div>

      <div className="bg-[#f8f2e4] rounded-lg border border-[#3b2e21]">
        <div className="flex items-center gap-2 px-4 py-2.5 border-b border-[#3b2e21]">
          <Icons.FileText size={14} className="text-yellow-500" />
          <span className="text-xs font-bold text-gray-200">复盘笔记</span>
          <span className="text-[9px] text-gray-600">自动保存</span>
        </div>
        <textarea
          value={note}
          onChange={(event) => setNote(event.target.value)} // 更新 Note 对应的组件状态，驱动界面内容或交互反馈同步变化。
          placeholder="今天市场怎么样？我学到了什么？明天要注意什么？..."
          className="w-full min-h-[150px] bg-transparent px-4 py-3 text-xs text-gray-300 leading-relaxed resize-y focus:outline-none placeholder-gray-700"
        />
      </div>

      {showForm && (
        <TradeRecordForm
          date={dateStr}
          onSubmit={handleAddTrade}
          onClose={() => setShowForm(false)} // 更新 Show Form 对应的组件状态，驱动界面内容或交互反馈同步变化。
        />
      )}
    </div>
  );
};

export default TradeJournal;
