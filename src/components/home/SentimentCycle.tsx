/*
 * 文件说明：情绪周期组件。
 * 作用：服务于首页短线看盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useEffect, useMemo, useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import { detectCyclePhase, type CyclePhase } from '../../utils/sentimentAlgo'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { generateSentimentHistory } from '../../mocks/sentimentHistory'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { useTimeMachine } from '../../context/TimeMachineContext'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { shouldUseMock } from '../../services/apiClient'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { fetchSnapshot } from '../../services/homeService'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

const CYCLE_ORDER: { phase: CyclePhase; label: string; badge: string }[] = [
  { phase: 'freezing', label: '冰点', badge: '冰' },
  { phase: 'chaos', label: '混沌', badge: '混' },
  { phase: 'brewing', label: '发酵', badge: '发' },
  { phase: 'consensus', label: '一致', badge: '一' },
  { phase: 'climax', label: '高潮', badge: '高' },
  { phase: 'ebb', label: '退潮', badge: '退' },
];

type CycleDisplay = {
  phase: CyclePhase;
  label: string;
  description: string;
  suggestion: string;
  color: string;
  confidence: number;
};

const EMPTY_RESULT: CycleDisplay = {
  phase: 'chaos',
  label: '待同步',
  description: '暂无实时周期数据，请先完成当日同步。',
  suggestion: '等待同步后再根据周期制定节奏。',
  color: '#6b7280',
  confidence: 0,
};

interface SentimentCycleProps {
  cycleResult?: {
    phase: string;
    label: string;
    description: string;
    suggestion: string;
    color: string;
    confidence: number;
  } | null;
}

const SentimentCycle: React.FC<SentimentCycleProps> = ({ cycleResult }) => {
  const { selectedDate, todayStr } = useTimeMachine(); // 声明 { selected Date, today Str } 变量，保存后续逻辑反复要使用的中间结果。
  const isMock = shouldUseMock(); // 声明 is Mock 变量，保存后续逻辑反复要使用的中间结果。
  const [result, setResult] = useState<CycleDisplay>(EMPTY_RESULT); // 声明 result 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [loading, setLoading] = useState(false); // 声明 loading 状态，用来驱动当前组件对应的界面数据和交互结果。

  const normalizedProp = useMemo(() => { // 缓存 normalizedProp 这份派生结果，避免每次渲染都重复执行相同计算。
    if (!cycleResult) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return null; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }
    return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      phase: (cycleResult.phase || 'chaos') as CyclePhase,
      label: cycleResult.label,
      description: cycleResult.description,
      suggestion: cycleResult.suggestion,
      color: cycleResult.color,
      confidence: cycleResult.confidence,
    } as CycleDisplay;
  }, [cycleResult]);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (normalizedProp) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      setResult(normalizedProp); // 更新 Result 对应的组件状态，驱动界面内容或交互反馈同步变化。
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    const fallbackMock = () => { // 定义 fallbackMock 这段可复用处理逻辑，集中处理当前组件的业务行为。
      const computed = detectCyclePhase(generateSentimentHistory(selectedDate, 10)); // 声明 computed 变量，保存后续逻辑反复要使用的中间结果。
      setResult({ // 更新 Result 对应的组件状态，驱动界面内容或交互反馈同步变化。
        phase: computed.phase,
        label: computed.label,
        description: computed.description,
        suggestion: computed.suggestion,
        color: computed.color,
        confidence: computed.confidence,
      });
    };

    if (isMock) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      fallbackMock();
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    let cancelled = false; // 声明 cancelled 变量，用来在后续分支处理中逐步更新这份临时结果。
    const load = async () => { // 定义异步函数 load，负责请求数据或执行当前交互对应的业务流程。
      setLoading(true); // 更新 Loading 对应的组件状态，驱动界面内容或交互反馈同步变化。
      try {
        const date = selectedDate === 'today' ? todayStr : selectedDate; // 声明 date 变量，保存后续逻辑反复要使用的中间结果。
        const snapshot = await fetchSnapshot(date); // 等待这一步异步处理完成后，再继续执行后续逻辑。
        if (!cancelled && snapshot.cycleResult) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setResult({ // 更新 Result 对应的组件状态，驱动界面内容或交互反馈同步变化。
            phase: snapshot.cycleResult.phase as CyclePhase,
            label: snapshot.cycleResult.label,
            description: snapshot.cycleResult.description,
            suggestion: snapshot.cycleResult.suggestion,
            color: snapshot.cycleResult.color,
            confidence: snapshot.cycleResult.confidence,
          });
        } else if (!cancelled) {
          setResult(EMPTY_RESULT); // 更新 Result 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      } catch (error) { // 捕获上方异步请求或业务处理过程中抛出的异常。
        console.error('加载情绪周期失败:', error);
        if (!cancelled) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setResult(EMPTY_RESULT); // 更新 Result 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      } finally { // 无论前面的成功或失败结果如何，都在这里收尾清理状态。
        if (!cancelled) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setLoading(false); // 更新 Loading 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      }
    };

    void load();
    return () => {
      cancelled = true;
    };
  }, [isMock, normalizedProp, selectedDate, todayStr]);

  const activeIdx = CYCLE_ORDER.findIndex((c) => c.phase === result.phase); // 声明 active Idx 变量，保存后续逻辑反复要使用的中间结果。

  return (
    <div className="flex h-full flex-col justify-between">
      <div className="mt-1 grid grid-cols-6 items-start gap-1">
        {CYCLE_ORDER.map((item, idx) => { // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
          const isActive = idx === activeIdx; // 声明 is Active 变量，保存后续逻辑反复要使用的中间结果。
          const isPast = idx < activeIdx; // 声明 is Past 变量，保存后续逻辑反复要使用的中间结果。
          return (
            <div key={item.phase} className="flex flex-col items-center">
              <div className="mb-1 flex w-full items-center">
                <div
                  className={`h-[2px] flex-1 ${idx === 0 ? 'opacity-0' : isPast || isActive ? 'bg-gray-500' : 'bg-[#eadfcb]'}`}
                />
                <div
                  className={`mx-0.5 flex h-8 w-8 items-center justify-center rounded-full text-[10px] font-bold transition-all ${
                    isActive
                      ? 'scale-110 ring-2 ring-offset-1 ring-offset-[#f6efdf] text-white'
                      : isPast
                        ? 'opacity-75 text-gray-200'
                        : 'opacity-45 text-gray-500'
                  }`}
                  style={{
                    backgroundColor: isActive ? `${result.color}50` : '#1f2733',
                    border: `1px solid ${isActive ? result.color : '#2f3a4b'}`,
                  }}
                >
                  {item.badge}
                </div>
                <div
                  className={`h-[2px] flex-1 ${idx === CYCLE_ORDER.length - 1 ? 'opacity-0' : isPast ? 'bg-gray-500' : 'bg-[#eadfcb]'}`}
                />
              </div>
              <span className={`text-[10px] ${isActive ? 'text-gray-100' : 'text-gray-500'}`}>
                {item.label}
              </span>
            </div>
          );
        })}
      </div>

      <div className="mt-3 text-center">
        <div className="mb-1 flex items-center justify-center gap-2">
          <div className="h-2 w-2 rounded-full animate-pulse" style={{ backgroundColor: result.color }} />
          <span className="text-base font-bold" style={{ color: result.color }}>
            {result.label}
          </span>
          {loading && <span className="rounded bg-[#eadfcb] px-1 text-[9px] text-gray-500">同步中</span>}
        </div>
        <div className="px-1 text-[10px] leading-relaxed text-gray-400">{result.description}</div>
      </div>

      <div
        className="rounded border px-3 py-1.5 text-center"
        style={{
          borderColor: `${result.color}40`,
          backgroundColor: `${result.color}10`,
        }}
      >
        <div className="mb-0.5 text-[9px] text-gray-500">操盘建议</div>
        <div className="text-[11px] font-bold" style={{ color: result.color }}>
          {result.suggestion}
        </div>
      </div>
    </div>
  );
};

export default SentimentCycle;

