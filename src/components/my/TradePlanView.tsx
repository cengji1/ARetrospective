/*
 * 文件说明：交易计划视图组件。
 * 作用：服务于我的复盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useEffect, useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import { useTimeMachine } from '../../context/TimeMachineContext'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import {
  createWatchPlan,
  fetchWatchPlans,
  removeWatchPlanById,
} from '../../services/userService';
import type { WatchPlan } from '../../types/my'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { addLocalDays } from '../../utils/date'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import PlanItemForm from './PlanItemForm'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

const TradePlanView: React.FC = () => {
  const { selectedDate, todayStr } = useTimeMachine(); // 声明 { selected Date, today Str } 变量，保存后续逻辑反复要使用的中间结果。
  const dateStr = selectedDate === 'today' ? todayStr : selectedDate; // 声明 date Str 变量，保存后续逻辑反复要使用的中间结果。
  const tomorrow = addLocalDays(dateStr, 1); // 声明 tomorrow 变量，保存后续逻辑反复要使用的中间结果。
  const [showForm, setShowForm] = useState(false); // 声明 showForm 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [plans, setPlans] = useState<WatchPlan[]>([]); // 声明 plans 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [isLoading, setIsLoading] = useState(false); // 声明 isLoading 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [error, setError] = useState(''); // 声明 error 状态，用来驱动当前组件对应的界面数据和交互结果。

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    let cancelled = false; // 声明 cancelled 变量，用来在后续分支处理中逐步更新这份临时结果。
    const load = async () => { // 定义异步函数 load，负责请求数据或执行当前交互对应的业务流程。
      setIsLoading(true); // 更新 Is Loading 对应的组件状态，驱动界面内容或交互反馈同步变化。
      setError(''); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
      try {
        const rows = await fetchWatchPlans(tomorrow); // 等待这一步异步处理完成后，再继续执行后续逻辑。
        if (!cancelled) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setPlans(rows); // 更新 Plans 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      } catch (loadError) { // 捕获上方异步请求或业务处理过程中抛出的异常。
        console.error('加载关注计划失败:', loadError);
        if (!cancelled) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setPlans([]); // 更新 Plans 对应的组件状态，驱动界面内容或交互反馈同步变化。
          setError('明日计划加载失败，请稍后重试。'); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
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
  }, [tomorrow]);

  const handleAddPlan = (plan: Omit<WatchPlan, 'id' | 'createdAt'>) => { // 定义 handleAddPlan 这段可复用处理逻辑，集中处理当前组件的业务行为。
    const persist = async () => { // 定义异步函数 persist，负责请求数据或执行当前交互对应的业务流程。
      try {
        const created = await createWatchPlan(plan); // 等待这一步异步处理完成后，再继续执行后续逻辑。
        setPlans((prev) => [created, ...prev]); // 更新 Plans 对应的组件状态，驱动界面内容或交互反馈同步变化。
        setError(''); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
      } catch (saveError) { // 捕获上方异步请求或业务处理过程中抛出的异常。
        console.error('新增关注计划失败:', saveError);
        setError('新增关注计划失败，请稍后重试。'); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
      }
    };
    void persist();
  };

  const handleRemovePlan = (id: string) => { // 定义 handleRemovePlan 这段可复用处理逻辑，集中处理当前组件的业务行为。
    const persist = async () => { // 定义异步函数 persist，负责请求数据或执行当前交互对应的业务流程。
      try {
        await removeWatchPlanById(id); // 等待这一步异步处理完成后，再继续执行后续逻辑。
        setPlans((prev) => prev.filter((item) => item.id !== id)); // 更新 Plans 对应的组件状态，驱动界面内容或交互反馈同步变化。
        setError(''); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
      } catch (saveError) { // 捕获上方异步请求或业务处理过程中抛出的异常。
        console.error('删除关注计划失败:', saveError);
        setError('删除关注计划失败，请稍后重试。'); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
      }
    };
    void persist();
  };

  return (
    <div className="h-full overflow-y-auto custom-scrollbar p-4 space-y-4">
      <div className="bg-[#f8f2e4] rounded-lg border border-[#3b2e21]">
        <div className="flex items-center justify-between px-4 py-2.5 border-b border-[#3b2e21]">
          <div className="flex items-center gap-2">
            <Icons.Sparkles size={14} className="text-yellow-400" />
            <span className="text-xs font-bold text-gray-200">明日关注</span>
            <span className="text-[10px] text-gray-500">{tomorrow}</span>
          </div>
          <button
            onClick={() => setShowForm(true)} // 更新 Show Form 对应的组件状态，驱动界面内容或交互反馈同步变化。
            className="flex items-center gap-1 px-2.5 py-1 text-[10px] rounded bg-blue-600 text-white hover:bg-blue-500 transition-colors font-bold"
          >
            + 添加
          </button>
        </div>

        {error && (
          <div className="px-4 py-2 border-b border-yellow-800/40 bg-yellow-900/20 text-[11px] text-yellow-300">
            {error}
          </div>
        )}

        {isLoading ? (
          <div className="px-4 py-8 text-center text-gray-600 text-xs">加载中...</div>
        ) : plans.length === 0 ? (
          <div className="px-4 py-8 text-center text-gray-600 text-xs">暂无明日关注，点击"添加"制定计划</div>
        ) : (
          <div className="divide-y divide-[#eadfcb]">
            {plans.map((item) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
              <div key={item.id} className="px-4 py-3 flex items-start gap-3">
                <Icons.Sparkles size={14} className="text-yellow-400 shrink-0 mt-0.5" />
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-bold text-gray-200">{item.name}</span>
                    <span className="text-[10px] font-mono text-gray-500">{item.code}</span>
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-blue-600 text-white font-bold">
                      {item.currentBoard}板 → {item.currentBoard + 1}板?
                    </span>
                  </div>
                  {item.reason && <div className="mt-1 text-[10px] text-gray-400">关注理由: {item.reason}</div>}
                  {item.strategy && <div className="mt-0.5 text-[10px] text-blue-400">策略: {item.strategy}</div>}
                </div>
                <button
                  onClick={() => handleRemovePlan(item.id)}
                  className="text-gray-700 hover:text-red-400 shrink-0 mt-1"
                >
                  <Icons.X size={12} />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      {showForm && (
        <PlanItemForm
          date={tomorrow}
          onSubmit={handleAddPlan}
          onClose={() => setShowForm(false)} // 更新 Show Form 对应的组件状态，驱动界面内容或交互反馈同步变化。
        />
      )}
    </div>
  );
};

export default TradePlanView;
