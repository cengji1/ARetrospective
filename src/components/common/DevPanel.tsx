/*
 * 文件说明：开发调试面板组件。
 * 作用：服务于通用界面模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

/**
 * 开发者面板 — Mock/API 数据源切换
 * 仅在 import.meta.env.DEV 时渲染（生产构建 tree-shake 掉）
 */
import React, { useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import { shouldUseMock, setUseMock } from '../../services/apiClient'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

const DevPanel: React.FC = () => {
  const [open, setOpen] = useState(false); // 声明 open 状态，用来驱动当前组件对应的界面数据和交互结果。
  const isMock = shouldUseMock(); // 声明 is Mock 变量，保存后续逻辑反复要使用的中间结果。

  const handleToggle = () => { // 定义 handleToggle 这段可复用处理逻辑，集中处理当前组件的业务行为。
    setUseMock(!isMock); // 更新 Use Mock 对应的组件状态，驱动界面内容或交互反馈同步变化。

    window.location.reload();
  };

  if (!open) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return (
      <button
        onClick={() => setOpen(true)} // 更新 Open 对应的组件状态，驱动界面内容或交互反馈同步变化。
        className="fixed bottom-4 right-4 z-[9999] w-8 h-8 rounded-full bg-[#eadfcb] border border-[#3b2e21] flex items-center justify-center text-gray-500 hover:text-white hover:border-blue-500 transition-colors shadow-lg"
        title="开发者面板"
      >
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <path d="M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z" />
          <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1Z" />
        </svg>
      </button>
    );
  }

  return (
    <div className="fixed bottom-4 right-4 z-[9999] w-64 bg-[#f8f2e4] border border-[#3b2e21] rounded-lg shadow-2xl text-xs text-gray-300">

      <div className="flex items-center justify-between px-3 py-2 border-b border-[#eadfcb]">
        <span className="font-bold text-gray-200">🛠 开发者面板</span>
        <button
          onClick={() => setOpen(false)} // 更新 Open 对应的组件状态，驱动界面内容或交互反馈同步变化。
          className="text-gray-500 hover:text-white"
        >
          ✕
        </button>
      </div>


      <div className="p-3 space-y-3">
        <div className="flex items-center justify-between">
          <span className="text-gray-400">数据源</span>
          <button
            onClick={handleToggle}
            className={`px-3 py-1 rounded text-[11px] font-bold transition-colors ${
              isMock
                ? 'bg-yellow-900/50 text-yellow-400 border border-yellow-700'
                : 'bg-green-900/50 text-green-400 border border-green-700'
            }`}
          >
            {isMock ? 'Mock 数据' : 'API 实时'}
          </button>
        </div>


        <div className="text-[10px] text-gray-500 space-y-1">
          <div className="flex items-center gap-1.5">
            <div className={`w-1.5 h-1.5 rounded-full ${isMock ? 'bg-yellow-500' : 'bg-green-500'}`} />
            {isMock ? '使用前端 Mock 数据（不需要后端）' : '连接后端 API（需要 uvicorn 运行）'}
          </div>
          <div className="text-gray-600 mt-1">
            切换后页面会自动刷新
          </div>
        </div>
      </div>
    </div>
  );
};

export default DevPanel;

