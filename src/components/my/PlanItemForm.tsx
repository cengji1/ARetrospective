/*
 * 文件说明：计划项表单组件。
 * 作用：服务于我的复盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import type { WatchPlan } from '../../types/my'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface PlanItemFormProps {
  date: string;
  onSubmit: (plan: Omit<WatchPlan, 'id' | 'createdAt'>) => void;
  onClose: () => void;
}

const PlanItemForm: React.FC<PlanItemFormProps> = ({ date, onSubmit, onClose }) => {
  const [code, setCode] = useState(''); // 声明 code 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [name, setName] = useState(''); // 声明 name 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [board, setBoard] = useState('1'); // 声明 board 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [reason, setReason] = useState(''); // 声明 reason 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [strategy, setStrategy] = useState(''); // 声明 strategy 状态，用来驱动当前组件对应的界面数据和交互结果。

  const handleSubmit = () => { // 定义 handleSubmit 这段可复用处理逻辑，集中处理当前组件的业务行为。
    if (!code || !name) return; // 判断当前条件是否成立，再决定是否进入后续处理分支。
    onSubmit({ code, name, currentBoard: parseInt(board) || 1, reason, strategy, date });
    onClose();
  };

  const inputCls = 'w-full bg-[#f6efdf] border border-[#3b2e21] rounded px-2.5 py-1.5 text-xs text-gray-200 focus:outline-none focus:border-blue-500'; // 声明 input Cls 变量，保存后续逻辑反复要使用的中间结果。

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm" onClick={onClose}>
      <div className="bg-[#f8f2e4] border border-[#3b2e21] rounded-lg w-[420px] max-w-[90vw] p-5" onClick={(e) => e.stopPropagation()}>
        <div className="flex justify-between items-center mb-4">
          <span className="text-sm font-bold text-gray-100">添加明日关注</span>
          <button onClick={onClose} className="text-gray-500 hover:text-white"><Icons.X size={16} /></button>
        </div>

        <div className="space-y-2.5">
          <div className="grid grid-cols-3 gap-2">
            <div><label className="text-[10px] text-gray-500 mb-0.5 block">代码</label><input value={code} onChange={(e) => setCode(e.target.value)} placeholder="600xxx" className={inputCls} /></div>
            <div><label className="text-[10px] text-gray-500 mb-0.5 block">名称</label><input value={name} onChange={(e) => setName(e.target.value)} placeholder="股票名称" className={inputCls} /></div>
            <div><label className="text-[10px] text-gray-500 mb-0.5 block">当前连板</label><input type="number" value={board} onChange={(e) => setBoard(e.target.value)} min="0" className={inputCls} /></div>
          </div>
          <div><label className="text-[10px] text-gray-500 mb-0.5 block">关注理由</label><input value={reason} onChange={(e) => setReason(e.target.value)} placeholder="为什么关注这只..." className={inputCls} /></div>
          <div><label className="text-[10px] text-gray-500 mb-0.5 block">预期策略</label><input value={strategy} onChange={(e) => setStrategy(e.target.value)} placeholder="怎么操作..." className={inputCls} /></div>
        </div>

        <div className="flex gap-2 mt-4">
          <button onClick={handleSubmit} className="flex-1 py-2 text-xs font-bold rounded bg-blue-600 text-white hover:bg-blue-500 transition-colors">添加关注</button>
          <button onClick={onClose} className="px-4 py-2 text-xs rounded border border-[#3b2e21] text-gray-400 hover:text-white transition-colors">取消</button>
        </div>
      </div>
    </div>
  );
};

export default PlanItemForm;

