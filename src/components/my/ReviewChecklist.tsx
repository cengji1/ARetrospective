/*
 * 文件说明：复盘清单组件。
 * 作用：服务于我的复盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useEffect, useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import { useNavigate } from 'react-router-dom'; // 引入路由能力，处理跳转、参数和页面定位。
import { useTimeMachine } from '../../context/TimeMachineContext'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { fetchChecklist, saveChecklist } from '../../services/userService'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface CheckItem {
  id: string;
  label: string;
  description: string;
  link: string;
}

const CHECKLIST: CheckItem[] = [
  { id: 'sentiment', label: '查看大盘情绪', description: '今日情绪评分和周期阶段', link: '/' },
  { id: 'limitup', label: '浏览涨停列表', description: '有哪些涨停？分布如何？', link: '/review' },
  { id: 'sector', label: '分析主线板块', description: '最强板块是什么？催化？', link: '/review' },
  { id: 'fried', label: '查看炸板列表', description: '今天大面的是谁？', link: '/review' },
  { id: 'dragon', label: '查看龙虎榜', description: '机构和游资在做什么？', link: '/dragon' },
  { id: 'analysis', label: '深度数据分析', description: '晋级率、基因、趋势', link: '/analysis' },
  { id: 'trades', label: '记录今日操作', description: '买卖记录和盈亏', link: '/my' },
  { id: 'diary', label: '写复盘笔记', description: '今日教训和心得', link: '/my' },
  { id: 'plan', label: '制定明日计划', description: '明天关注哪些个股？', link: '/my' },
];

const ReviewChecklist: React.FC = () => {
  const navigate = useNavigate(); // 声明 navigate 变量，保存后续逻辑反复要使用的中间结果。
  const { selectedDate, todayStr } = useTimeMachine(); // 声明 { selected Date, today Str } 变量，保存后续逻辑反复要使用的中间结果。
  const dateStr = selectedDate === 'today' ? todayStr : selectedDate; // 声明 date Str 变量，保存后续逻辑反复要使用的中间结果。
  const [checkedItems, setCheckedItems] = useState<string[]>([]); // 声明 checkedItems 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [isLoading, setIsLoading] = useState(false); // 声明 isLoading 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [error, setError] = useState(''); // 声明 error 状态，用来驱动当前组件对应的界面数据和交互结果。

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    let cancelled = false; // 声明 cancelled 变量，用来在后续分支处理中逐步更新这份临时结果。
    const load = async () => { // 定义异步函数 load，负责请求数据或执行当前交互对应的业务流程。
      setIsLoading(true); // 更新 Is Loading 对应的组件状态，驱动界面内容或交互反馈同步变化。
      setError(''); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
      try {
        const rows = await fetchChecklist(dateStr); // 等待这一步异步处理完成后，再继续执行后续逻辑。
        if (!cancelled) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setCheckedItems(rows); // 更新 Checked Items 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      } catch (loadError) { // 捕获上方异步请求或业务处理过程中抛出的异常。
        console.error('加载复盘清单失败:', loadError);
        if (!cancelled) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setCheckedItems([]); // 更新 Checked Items 对应的组件状态，驱动界面内容或交互反馈同步变化。
          setError('复盘清单加载失败，请稍后重试。'); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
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

  const isChecked = (itemId: string) => checkedItems.includes(itemId); // 声明 is Checked 变量，保存后续逻辑反复要使用的中间结果。

  const toggle = (itemId: string) => { // 定义 toggle 这段可复用处理逻辑，集中处理当前组件的业务行为。
    const prev = checkedItems; // 声明 prev 变量，保存后续逻辑反复要使用的中间结果。
    const next = prev.includes(itemId)
      ? prev.filter((id) => id !== itemId) // 按当前条件过滤列表，只保留后续界面需要展示的那部分数据。
      : [...prev, itemId];
    setCheckedItems(next); // 更新 Checked Items 对应的组件状态，驱动界面内容或交互反馈同步变化。

    const persist = async () => { // 定义异步函数 persist，负责请求数据或执行当前交互对应的业务流程。
      try {
        await saveChecklist(dateStr, next); // 等待这一步异步处理完成后，再继续执行后续逻辑。
        setError(''); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
      } catch (saveError) { // 捕获上方异步请求或业务处理过程中抛出的异常。
        console.error('保存复盘清单失败:', saveError);
        setCheckedItems(prev); // 更新 Checked Items 对应的组件状态，驱动界面内容或交互反馈同步变化。
        setError('复盘清单保存失败，请稍后重试。'); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
      }
    };
    void persist();
  };

  const checkedCount = CHECKLIST.filter((item) => isChecked(item.id)).length; // 按当前条件过滤列表，只保留后续界面需要展示的那部分数据。
  const progress = Math.round((checkedCount / CHECKLIST.length) * 100); // 声明 progress 变量，保存后续逻辑反复要使用的中间结果。

  return (
    <div className="h-full overflow-y-auto custom-scrollbar p-4">
      <div className="max-w-[600px] mx-auto space-y-3">
        <div className="bg-[#f8f2e4] rounded-lg border border-[#3b2e21] p-4">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-bold text-gray-200">
              今日复盘进度 — {dateStr}
            </span>
            <span className="text-sm font-mono font-bold text-blue-400">
              {checkedCount}/{CHECKLIST.length}
            </span>
          </div>
          <div className="w-full h-2.5 bg-[#eadfcb] rounded-full overflow-hidden">
            <div
              className="h-full rounded-full transition-all duration-500 bg-gradient-to-r from-blue-600 to-green-500"
              style={{ width: `${progress}%` }}
            />
          </div>
          {checkedCount === CHECKLIST.length && (
            <div className="mt-2 text-center text-xs text-green-400 font-bold">
              今日复盘已全部完成！
            </div>
          )}
          {error && (
            <div className="mt-2 text-center text-xs text-yellow-300">
              {error}
            </div>
          )}
        </div>

        {CHECKLIST.map((item, idx) => { // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
          const checked = isChecked(item.id); // 声明 checked 变量，保存后续逻辑反复要使用的中间结果。
          return (
            <div
              key={item.id}
              className={`flex items-center gap-3 px-4 py-3 rounded-lg border transition-all ${
                checked
                  ? 'bg-[#f6efdf] border-[#eadfcb] opacity-60'
                  : 'bg-[#f8f2e4] border-[#3b2e21] hover:border-gray-500'
              }`}
            >
              <button
                onClick={() => toggle(item.id)}
                className={`w-5 h-5 rounded border-2 flex items-center justify-center shrink-0 transition-colors ${
                  checked
                    ? 'bg-green-600 border-green-600'
                    : 'border-gray-600 hover:border-gray-400'
                }`}
              >
                {checked && (
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
                    <polyline points="20 6 9 17 4 12" />
                  </svg>
                )}
              </button>

              <span className="text-[10px] text-gray-600 font-mono w-4 shrink-0">
                {idx + 1}
              </span>

              <div className="flex-1 min-w-0">
                <div className={`text-sm font-bold ${checked ? 'text-gray-500 line-through' : 'text-gray-200'}`}>
                  {item.label}
                </div>
                <div className={`text-[10px] ${checked ? 'text-gray-600' : 'text-gray-500'}`}>
                  {item.description}
                </div>
              </div>

              <button
                onClick={() => navigate(item.link)}
                className="text-gray-600 hover:text-blue-400 transition-colors shrink-0"
                title={`前往${item.label}`}
              >
                <Icons.ArrowUpRight size={14} />
              </button>
            </div>
          );
        })}
      </div>
      {isLoading && (
        <div className="text-center text-xs text-gray-600 mt-2">正在加载已勾选项...</div>
      )}
    </div>
  );
};

export default ReviewChecklist;
