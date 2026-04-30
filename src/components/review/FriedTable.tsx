/*
 * 文件说明：炸板表格组件。
 * 作用：服务于涨停复盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useEffect, useMemo, useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import type { FriedStock } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { fetchSnapshot } from '../../services/homeService'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { useTimeMachine } from '../../context/TimeMachineContext'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { shouldUseMock } from '../../services/apiClient'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { FRIED_DB } from '../../mocks/sentimentData'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

type FriedGroup = {
  family: string;
  sector: string;
  items: FriedStock[];
};

const FAMILY_ORDER = [
  '科技成长',
  '周期资源',
  '高端制造',
  '大消费',
  '医药健康',
  '金融地产',
  '其他',
];

const FAMILY_RULES: { family: string; keywords: string[] }[] = [
  { family: '科技成长', keywords: ['芯片', '半导体', '软件', '通信', '互联网', '计算机', '电子', '传媒', 'AI', '算力'] },
  { family: '周期资源', keywords: ['化工', '煤炭', '有色', '钢铁', '油气', '玻璃', '建材', '矿'] },
  { family: '高端制造', keywords: ['机械', '设备', '汽车', '电池', '光伏', '军工', '工程', '家电', '电力'] },
  { family: '大消费', keywords: ['食品', '饮料', '零售', '服装', '旅游', '酒店', '农业', '消费'] },
  { family: '医药健康', keywords: ['医药', '生物', '医疗'] },
  { family: '金融地产', keywords: ['银行', '证券', '保险', '地产', '建筑', '物业'] },
];

function familyBySector(sector: string): string { // 定义 familyBySector 函数，把当前这段处理逻辑封装成可复用入口。
  const text = sector.toLowerCase(); // 声明 text 变量，保存后续逻辑反复要使用的中间结果。
  for (const rule of FAMILY_RULES) {
    if (rule.keywords.some((keyword) => text.includes(keyword.toLowerCase()))) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return rule.family; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }
  }
  return '其他'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function sectorOf(stock: FriedStock): string { // 定义 sectorOf 函数，把当前这段处理逻辑封装成可复用入口。
  return stock.concepts?.[0] || '未分类'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

const FriedTable: React.FC = () => {
  const { selectedDate, todayStr } = useTimeMachine(); // 声明 { selected Date, today Str } 变量，保存后续逻辑反复要使用的中间结果。
  const isMock = shouldUseMock(); // 声明 is Mock 变量，保存后续逻辑反复要使用的中间结果。
  const [fried, setFried] = useState<FriedStock[]>([]); // 声明 fried 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [loading, setLoading] = useState(false); // 声明 loading 状态，用来驱动当前组件对应的界面数据和交互结果。

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    let cancelled = false; // 声明 cancelled 变量，用来在后续分支处理中逐步更新这份临时结果。
    const load = async () => { // 定义异步函数 load，负责请求数据或执行当前交互对应的业务流程。
      setLoading(true); // 更新 Loading 对应的组件状态，驱动界面内容或交互反馈同步变化。
      try {
        const date = selectedDate === 'today' ? todayStr : selectedDate; // 声明 date 变量，保存后续逻辑反复要使用的中间结果。
        const snapshot = await fetchSnapshot(date); // 等待这一步异步处理完成后，再继续执行后续逻辑。
        const rows = snapshot.friedStocks.length > 0
          ? snapshot.friedStocks
          : (isMock ? (FRIED_DB as FriedStock[]) : []);
        if (!cancelled) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setFried(rows); // 更新 Fried 对应的组件状态，驱动界面内容或交互反馈同步变化。
        }
      } catch (error) { // 捕获上方异步请求或业务处理过程中抛出的异常。
        console.error('加载炸板数据失败:', error);
        if (!cancelled) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
          setFried(isMock ? (FRIED_DB as FriedStock[]) : []); // 更新 Fried 对应的组件状态，驱动界面内容或交互反馈同步变化。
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
  }, [isMock, selectedDate, todayStr]);

  const groupedRows = useMemo<FriedGroup[]>(() => { // 缓存 groupedRows 这份派生结果，避免每次渲染都重复执行相同计算。
    const grouped = new Map<string, Map<string, FriedStock[]>>(); // 声明 grouped 变量，保存后续逻辑反复要使用的中间结果。
    fried.forEach((stock) => {
      const sector = sectorOf(stock); // 声明 sector 变量，保存后续逻辑反复要使用的中间结果。
      const family = familyBySector(sector); // 声明 family 变量，保存后续逻辑反复要使用的中间结果。
      if (!grouped.has(family)) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
        grouped.set(family, new Map<string, FriedStock[]>());
      }
      const sectorMap = grouped.get(family)!; // 声明 sector Map 变量，保存后续逻辑反复要使用的中间结果。
      if (!sectorMap.has(sector)) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
        sectorMap.set(sector, []);
      }
      sectorMap.get(sector)!.push(stock);
    });

    const familyRank = new Map(FAMILY_ORDER.map((name, index) => [name, index])); // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
    const result: FriedGroup[] = []; // 声明 result: Fried Group[] 变量，保存后续逻辑反复要使用的中间结果。

    [...grouped.entries()]
      .sort((a, b) => (familyRank.get(a[0]) ?? 99) - (familyRank.get(b[0]) ?? 99)) // 按当前比较规则重新排序列表，控制界面最终的展示顺序。
      .forEach(([family, sectorMap]) => {
        [...sectorMap.entries()]
          .sort((a, b) => { // 按当前比较规则重新排序列表，控制界面最终的展示顺序。
            if (a[1].length !== b[1].length) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
              return b[1].length - a[1].length; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
            }
            const aTop = Math.max(...a[1].map((item) => item.maxLimitPct || 0)); // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
            const bTop = Math.max(...b[1].map((item) => item.maxLimitPct || 0)); // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
            return bTop - aTop; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
          })
          .forEach(([sector, items]) => {
            result.push({
              family,
              sector,
              items: [...items].sort((a, b) => { // 按当前比较规则重新排序列表，控制界面最终的展示顺序。
                if (b.maxLimitPct !== a.maxLimitPct) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
                  return b.maxLimitPct - a.maxLimitPct; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
                }
                if (b.openCount !== a.openCount) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
                  return b.openCount - a.openCount; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
                }
                return b.limitPct - a.limitPct; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
              }),
            });
          });
      });

    return result; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }, [fried]);

  return (
    <div className="h-full overflow-y-auto custom-scrollbar p-4">
      <div className="overflow-x-auto bg-gray-800/50 rounded-lg border border-gray-700">
        <table className="min-w-[980px] w-full text-sm text-left text-gray-400">
          <thead className="text-xs text-gray-300 uppercase bg-gray-700/50">
            <tr>
              <th className="px-4 py-3 min-w-[170px]">代码/名称</th>
              <th className="px-4 py-3 text-right min-w-[90px]">现价</th>
              <th className="px-4 py-3 text-right min-w-[90px]">涨跌幅</th>
              <th className="px-4 py-3 text-right min-w-[110px]">最高涨幅</th>
              <th className="px-4 py-3 text-center min-w-[100px]">首次炸板</th>
              <th className="px-4 py-3 min-w-[180px]">所属板块</th>
            </tr>
          </thead>
          <tbody>
            {loading && (
              <tr>
                <td colSpan={6} className="px-4 py-6 text-center text-gray-500">加载中...</td>
              </tr>
            )}

            {!loading && groupedRows.length === 0 && (
              <tr>
                <td colSpan={6} className="px-4 py-6 text-center text-gray-500">暂无炸板数据</td>
              </tr>
            )}

            {!loading && groupedRows.map((group) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
              <React.Fragment key={`${group.family}-${group.sector}`}>
                <tr className="bg-[#1f2937]/85 border-t border-b border-[#334155]">
                  <td colSpan={6} className="px-4 py-2 text-[12px] font-semibold text-slate-200">
                    {group.family} / {group.sector}
                    <span className="ml-2 text-[11px] text-slate-400">
                      {group.items.length} 只
                    </span>
                  </td>
                </tr>
                {group.items.map((stock) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                  <tr key={`${group.sector}-${stock.code}`} className="border-b border-gray-700 hover:bg-gray-700/30">
                    <td className="px-4 py-3 font-medium text-white">
                      <div>{stock.name}</div>
                      <div className="text-xs text-gray-500">{stock.code}</div>
                    </td>
                    <td className="px-4 py-3 text-right text-gray-300">{stock.price}</td>
                    <td className={`px-4 py-3 text-right ${stock.limitPct >= 0 ? 'text-red-500' : 'text-green-500'}`}>
                      {stock.limitPct > 0 ? '+' : ''}{stock.limitPct.toFixed(2)}%
                    </td>
                    <td className="px-4 py-3 text-right text-red-400">
                      {stock.maxLimitPct > 0 ? '+' : ''}{stock.maxLimitPct.toFixed(2)}%
                    </td>
                    <td className="px-4 py-3 text-center text-gray-300">
                      {stock.breakTime || stock.firstTime || '--'}
                    </td>
                    <td className="px-4 py-3 text-gray-300">
                      {group.sector}
                    </td>
                  </tr>
                ))}
              </React.Fragment>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default FriedTable;
