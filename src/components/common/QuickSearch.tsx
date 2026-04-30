/*
 * 文件说明：快速搜索组件。
 * 作用：服务于通用界面模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useState, useEffect, useRef, useMemo } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import { useNavigate } from 'react-router-dom'; // 引入路由能力，处理跳转、参数和页面定位。
import { Icons } from './Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { STOCK_DB } from '../../mocks/stockData'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { shouldUseMock } from '../../services/apiClient'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { fetchSnapshot } from '../../services/homeService'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { useTimeMachine } from '../../context/TimeMachineContext'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import type { Stock } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { formatLocalDate } from '../../utils/date'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface QuickSearchProps {
  isOpen: boolean;
  onClose: () => void;
}

const QuickSearch: React.FC<QuickSearchProps> = ({ isOpen, onClose }) => {
  const [query, setQuery] = useState(''); // 声明 query 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [activeIndex, setActiveIndex] = useState(0); // 声明 activeIndex 状态，用来驱动当前组件对应的界面数据和交互结果。
  const isMock = shouldUseMock(); // 声明 is Mock 变量，保存后续逻辑反复要使用的中间结果。
  const [pool, setPool] = useState<Stock[]>(isMock ? STOCK_DB : []); // 声明 pool 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [loadingData, setLoadingData] = useState(false); // 声明 loadingData 状态，用来驱动当前组件对应的界面数据和交互结果。
  const inputRef = useRef<HTMLInputElement>(null); // 保存 inputRef 引用，让组件在多次渲染之间复用同一份可变对象。
  const navigate = useNavigate(); // 声明 navigate 变量，保存后续逻辑反复要使用的中间结果。
  const { selectedDate, todayStr } = useTimeMachine(); // 声明 { selected Date, today Str } 变量，保存后续逻辑反复要使用的中间结果。


  const results = useMemo(() => { // 缓存 results 这份派生结果，避免每次渲染都重复执行相同计算。
    if (!query.trim()) return []; // 判断当前条件是否成立，再决定是否进入后续处理分支。
    const q = query.toLowerCase(); // 声明 q 变量，保存后续逻辑反复要使用的中间结果。
    return pool.filter( // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      (s) =>
        s.code.includes(q) ||
        s.name.toLowerCase().includes(q) ||
        s.concepts.some((c) => c.toLowerCase().includes(q)),
    ).slice(0, 10);
  }, [pool, query]);


  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (isOpen) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      setQuery(''); // 更新 Query 对应的组件状态，驱动界面内容或交互反馈同步变化。
      setActiveIndex(0); // 更新 Active Index 对应的组件状态，驱动界面内容或交互反馈同步变化。
      setTimeout(() => inputRef.current?.focus(), 100); // 更新 Timeout 对应的组件状态，驱动界面内容或交互反馈同步变化。

      if (isMock) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
        setPool(STOCK_DB); // 更新 Pool 对应的组件状态，驱动界面内容或交互反馈同步变化。
        setLoadingData(false); // 更新 Loading Data 对应的组件状态，驱动界面内容或交互反馈同步变化。
        return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      }

      let cancelled = false; // 声明 cancelled 变量，用来在后续分支处理中逐步更新这份临时结果。
      const load = async () => { // 定义异步函数 load，负责请求数据或执行当前交互对应的业务流程。
        setLoadingData(true); // 更新 Loading Data 对应的组件状态，驱动界面内容或交互反馈同步变化。
        try {
          const date =
            selectedDate === 'today'
              ? todayStr || formatLocalDate()
              : selectedDate;
          const snapshot = await fetchSnapshot(date); // 等待这一步异步处理完成后，再继续执行后续逻辑。
          if (!cancelled) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
            setPool(snapshot.stocks); // 更新 Pool 对应的组件状态，驱动界面内容或交互反馈同步变化。
          }
        } catch (error) { // 捕获上方异步请求或业务处理过程中抛出的异常。
          console.error('实时搜索数据加载失败:', error);
          if (!cancelled) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
            setPool([]); // 更新 Pool 对应的组件状态，驱动界面内容或交互反馈同步变化。
          }
        } finally { // 无论前面的成功或失败结果如何，都在这里收尾清理状态。
          if (!cancelled) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
            setLoadingData(false); // 更新 Loading Data 对应的组件状态，驱动界面内容或交互反馈同步变化。
          }
        }
      };
      void load();

      return () => {
        cancelled = true;
      };
    }
  }, [isMock, isOpen, selectedDate, todayStr]);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (!isOpen) return; // 判断当前条件是否成立，再决定是否进入后续处理分支。
    if (results.length === 0) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      setActiveIndex(0); // 更新 Active Index 对应的组件状态，驱动界面内容或交互反馈同步变化。
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }
    setActiveIndex((prev) => Math.min(prev, results.length - 1)); // 更新 Active Index 对应的组件状态，驱动界面内容或交互反馈同步变化。
  }, [isOpen, results]);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (!isOpen || results.length === 0) return; // 判断当前条件是否成立，再决定是否进入后续处理分支。
    const activeItem = document.querySelector<HTMLButtonElement>(
      `[data-quick-search-index="${activeIndex}"]`,
    );
    activeItem?.scrollIntoView({ block: 'nearest' });
  }, [activeIndex, isOpen, results.length]);


  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (!isOpen) return; // 判断当前条件是否成立，再决定是否进入后续处理分支。
    const handler = (e: KeyboardEvent) => { // 定义 handler 这段可复用处理逻辑，集中处理当前组件的业务行为。
      if (e.key === 'Escape') onClose(); // 判断当前条件是否成立，再决定是否进入后续处理分支。
    };
    window.addEventListener('keydown', handler); // 绑定浏览器事件监听，让组件可以响应外部交互或环境变化。
    return () => window.removeEventListener('keydown', handler);
  }, [isOpen, onClose]);

  const handleSelect = (code: string) => { // 定义 handleSelect 这段可复用处理逻辑，集中处理当前组件的业务行为。
    onClose();
    navigate(`/review?code=${code}`);
  };

  const handleInputKeyDown = (event: React.KeyboardEvent<HTMLInputElement>) => { // 定义 handleInputKeyDown 这段可复用处理逻辑，集中处理当前组件的业务行为。
    if (results.length === 0) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    if (event.key === 'ArrowDown') { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      event.preventDefault();
      setActiveIndex((prev) => (prev >= results.length - 1 ? 0 : prev + 1)); // 更新 Active Index 对应的组件状态，驱动界面内容或交互反馈同步变化。
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    if (event.key === 'ArrowUp') { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      event.preventDefault();
      setActiveIndex((prev) => (prev <= 0 ? results.length - 1 : prev - 1)); // 更新 Active Index 对应的组件状态，驱动界面内容或交互反馈同步变化。
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    if (event.key === 'Enter') { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      event.preventDefault();
      const target = results[activeIndex] || results[0]; // 声明 target 变量，保存后续逻辑反复要使用的中间结果。
      if (target) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
        handleSelect(target.code);
      }
    }
  };

  if (!isOpen) return null; // 判断当前条件是否成立，再决定是否进入后续处理分支。

  return (
    <div
      className="fixed inset-0 z-[100] flex items-start justify-center pt-[15vh] bg-black/60 backdrop-blur-sm animate-fade-in"
      onClick={onClose}
    >
      <div
        className="bg-[#f8f2e4] border border-[#3b2e21] rounded-lg shadow-2xl w-[520px] max-w-[90vw] flex flex-col overflow-hidden animate-fade-in-up"
        onClick={(e) => e.stopPropagation()}
      >

        <div className="flex items-center gap-3 px-4 py-3 border-b border-[#3b2e21]">
          <Icons.Search size={18} className="text-gray-500 shrink-0" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value); // 更新 Query 对应的组件状态，驱动界面内容或交互反馈同步变化。
              setActiveIndex(0); // 更新 Active Index 对应的组件状态，驱动界面内容或交互反馈同步变化。
            }}
            onKeyDown={handleInputKeyDown}
            placeholder="搜索股票代码、名称或概念..."
            className="flex-1 bg-transparent text-gray-200 text-sm focus:outline-none placeholder-gray-600"
          />
          <kbd className="text-[10px] text-gray-600 bg-[#eadfcb] px-1.5 py-0.5 rounded border border-[#3b2e21] font-mono">
            ESC
          </kbd>
        </div>


        <div className="max-h-[400px] overflow-y-auto custom-scrollbar">
          {query.trim() === '' ? (
            <div className="px-4 py-8 text-center text-gray-600 text-sm">
              输入代码、名称或概念进行搜索
            </div>
          ) : loadingData ? (
            <div className="px-4 py-8 text-center text-gray-600 text-sm">
              正在加载实时数据...
            </div>
          ) : results.length === 0 ? (
            <div className="px-4 py-8 text-center text-gray-600 text-sm">
              未找到匹配的个股
            </div>
          ) : (
            results.map((stock, index) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
              <button
                key={stock.code}
                data-quick-search-index={index}
                onClick={() => handleSelect(stock.code)}
                onMouseEnter={() => setActiveIndex(index)} // 更新 Active Index 对应的组件状态，驱动界面内容或交互反馈同步变化。
                className={`w-full flex items-center gap-3 px-4 py-2.5 transition-colors text-left border-b border-[#eadfcb]/50 last:border-0 ${
                  index === activeIndex ? 'bg-[#eadfcb]' : 'hover:bg-[#eadfcb]'
                }`}
              >
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-bold text-gray-200">
                      {stock.name}
                    </span>
                    <span className="text-[10px] font-mono text-gray-500">
                      {stock.code}
                    </span>
                    <span
                      className={`text-[10px] px-1.5 rounded font-bold ${
                        stock.board >= 4
                          ? 'bg-red-600 text-white'
                          : stock.board >= 2
                            ? 'bg-blue-600 text-white'
                            : 'bg-[#eadfcb] text-gray-400'
                      }`}
                    >
                      {stock.board}板
                    </span>
                  </div>
                  <div className="flex items-center gap-1.5 mt-0.5">
                    {stock.concepts.slice(0, 3).map((c) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                      <span
                        key={c}
                        className="text-[9px] text-blue-400 border border-blue-900/50 px-1 rounded bg-[#f6efdf]"
                      >
                        {c}
                      </span>
                    ))}
                  </div>
                </div>
                <div className="text-right shrink-0">
                  <div className="text-sm font-mono font-bold text-red-500">
                    +{stock.limitPct.toFixed(2)}%
                  </div>
                  <div className="text-[10px] text-gray-500">{stock.price}</div>
                </div>
                <Icons.ArrowUpRight
                  size={14}
                  className="text-gray-600 shrink-0"
                />
              </button>
            ))
          )}
        </div>


        <div className="flex items-center gap-4 px-4 py-2 border-t border-[#3b2e21] bg-[#f6efdf] text-[9px] text-gray-600">
          <span>
            <kbd className="bg-[#eadfcb] px-1 rounded border border-[#3b2e21] font-mono mr-0.5">
              ↑↓
            </kbd>{' '}
            导航
          </span>
          <span>
            <kbd className="bg-[#eadfcb] px-1 rounded border border-[#3b2e21] font-mono mr-0.5">
              Enter
            </kbd>{' '}
            跳转
          </span>
          <span>
            <kbd className="bg-[#eadfcb] px-1 rounded border border-[#3b2e21] font-mono mr-0.5">
              ESC
            </kbd>{' '}
            关闭
          </span>
        </div>
      </div>
    </div>
  );
};

export default QuickSearch;

