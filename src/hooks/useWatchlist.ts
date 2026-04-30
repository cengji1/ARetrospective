/*
 * 文件说明：自选股 Hook。
 * 作用：封装前端可复用状态逻辑，简化组件对用户自选股等数据的访问。
 */

import { useEffect, useState } from 'react'; // 导入 react，让本文件能调用对应的函数、类型或组件。
import { // 开始从 ../services/userService 批量导入成员，下面每一行都是本文件要直接使用的函数、类型或常量。
  addWatchlistCode, // 导入 addWatchlistCode，供当前文件在业务逻辑或界面渲染中直接引用。
  fetchWatchlistCodes, // 导入 fetchWatchlistCodes，供当前文件在业务逻辑或界面渲染中直接引用。
  removeWatchlistCode, // 导入 removeWatchlistCode，供当前文件在业务逻辑或界面渲染中直接引用。
} from '../services/userService'; // 完成从 ../services/userService 的多成员导入。

export const useWatchlist = () => {  // 定义 useWatchlist 函数或组件，封装这部分 UI 或业务处理。
  const [watchlist, setWatchlist] = useState<string[]>([]);  // 渲染 <string> 元素或组件，组成当前页面的一部分界面。
  const [error, setError] = useState(''); // 定义 error 状态，让组件能根据用户操作或接口结果刷新界面。

  useEffect(() => {  // 声明 React 副作用，在组件加载或依赖变化时执行这段逻辑。
    let cancelled = false;  // 定义可变变量 cancelled，后续逻辑会根据情况更新它。
    const load = async () => {  // 定义 load 函数或组件，封装这部分 UI 或业务处理。
      try {  // 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        const codes = await fetchWatchlistCodes();  // 定义 codes，保存当前模块需要的配置、数据或中间结果。
        if (!cancelled) {  // 判断 (!cancelled) ，决定是否进入这个处理分支。
          setWatchlist(codes); // 调用这行代码对应的处理能力，推进当前业务流程。
          setError(''); // 调用这行代码对应的处理能力，推进当前业务流程。
        }
      } catch (loadError) { // 执行当前语句，完成该位置对应的数据处理或流程控制。
        console.error('Failed to load watchlist:', loadError); // 调用这行代码对应的处理能力，推进当前业务流程。
        if (!cancelled) {  // 判断 (!cancelled) ，决定是否进入这个处理分支。
          setWatchlist([]); // 调用这行代码对应的处理能力，推进当前业务流程。
          setError('自选股加载失败'); // 调用这行代码对应的处理能力，推进当前业务流程。
        }
      }
    };
    void load(); // 调用这行代码对应的处理能力，推进当前业务流程。

    return () => {  // 返回当前函数的处理结果或页面要渲染的结构。
      cancelled = true;  // 定义 cancelled，保存当前模块需要的配置、数据或中间结果。
    };
  }, []); // 执行当前语句，完成该位置对应的数据处理或流程控制。

  const toggleWatch = (code: string) => {  // 定义 toggleWatch 函数或组件，封装这部分 UI 或业务处理。
    const prev = watchlist;  // 定义 prev，保存当前模块需要的配置、数据或中间结果。
    const exists = prev.includes(code);  // 定义 exists，保存当前模块需要的配置、数据或中间结果。
    const next = exists ? prev.filter((item) => item !== code) : [...prev, code];  // 定义 next 函数或组件，封装这部分 UI 或业务处理。
    setWatchlist(next); // 调用这行代码对应的处理能力，推进当前业务流程。

    const sync = async () => {  // 定义 sync 函数或组件，封装这部分 UI 或业务处理。
      try {  // 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        if (exists) {  // 判断 (exists) ，决定是否进入这个处理分支。
          await removeWatchlistCode(code); // 等待异步调用完成，再继续处理返回数据。
        } else { // 执行当前语句，完成该位置对应的数据处理或流程控制。
          await addWatchlistCode(code); // 等待异步调用完成，再继续处理返回数据。
        }
        setError(''); // 调用这行代码对应的处理能力，推进当前业务流程。
      } catch (saveError) { // 执行当前语句，完成该位置对应的数据处理或流程控制。
        console.error('Failed to sync watchlist:', saveError); // 调用这行代码对应的处理能力，推进当前业务流程。
        setWatchlist(prev); // 调用这行代码对应的处理能力，推进当前业务流程。
        setError('自选股同步失败'); // 调用这行代码对应的处理能力，推进当前业务流程。
      }
    };
    void sync(); // 调用这行代码对应的处理能力，推进当前业务流程。
  };

  const isWatched = (code: string) => watchlist.includes(code);  // 定义 isWatched 函数或组件，封装这部分 UI 或业务处理。

  return { watchlist, toggleWatch, isWatched, error };  // 返回当前函数的处理结果或页面要渲染的结构。
};
