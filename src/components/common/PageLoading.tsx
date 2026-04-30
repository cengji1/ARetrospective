/*
 * 文件说明：页面加载态组件。
 * 作用：服务于通用界面模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import { Icons } from './Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

/** 路由级 Loading 骨架屏 */
const PageLoading: React.FC = () => (
  <div className="w-full h-screen bg-[#efe3cf] flex flex-col items-center justify-center gap-4">
    <div className="flex items-center gap-3">
      <div className="w-8 h-8 bg-red-600 rounded flex items-center justify-center">
        <Icons.TrendingUp size={20} className="text-white" />
      </div>
      <h1 className="font-bold text-gray-100 tracking-tight text-xl">短线社</h1>
    </div>
    <Icons.Loader2 size={28} className="animate-spin text-blue-500" />
    <span className="text-xs text-gray-500 animate-pulse">加载中...</span>
  </div>
);

export default PageLoading;

