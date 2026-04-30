/*
 * 文件说明：交易记录表单组件。
 * 作用：服务于我的复盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import type { TradeRecord } from '../../types/my'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface TradeRecordFormProps {
  date: string;
  onSubmit: (trade: Omit<TradeRecord, 'id' | 'createdAt'>) => void;
  onClose: () => void;
}

const TradeRecordForm: React.FC<TradeRecordFormProps> = ({ date, onSubmit, onClose }) => {
  const [type, setType] = useState<'buy' | 'sell'>('buy'); // 声明 type 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [code, setCode] = useState(''); // 声明 code 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [name, setName] = useState(''); // 声明 name 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [price, setPrice] = useState(''); // 声明 price 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [quantity, setQuantity] = useState(''); // 声明 quantity 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [reason, setReason] = useState(''); // 声明 reason 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [pnl, setPnl] = useState(''); // 声明 pnl 状态，用来驱动当前组件对应的界面数据和交互结果。

  const handleSubmit = () => { // 定义 handleSubmit 这段可复用处理逻辑，集中处理当前组件的业务行为。
    if (!code || !name || !price || !quantity) return; // 判断当前条件是否成立，再决定是否进入后续处理分支。
    onSubmit({
      date, type, code, name,
      price: parseFloat(price),
      quantity: parseInt(quantity),
      reason,
      pnl: type === 'sell' && pnl ? parseFloat(pnl) : undefined,
    });
    onClose();
  };

  const inputCls = 'w-full bg-[#f6efdf] border border-[#3b2e21] rounded px-2.5 py-1.5 text-xs text-gray-200 focus:outline-none focus:border-blue-500'; // 声明 input Cls 变量，保存后续逻辑反复要使用的中间结果。

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm" onClick={onClose}>
      <div className="bg-[#f8f2e4] border border-[#3b2e21] rounded-lg w-[420px] max-w-[90vw] p-5" onClick={(e) => e.stopPropagation()}>
        <div className="flex justify-between items-center mb-4">
          <span className="text-sm font-bold text-gray-100">新增交易记录</span>
          <button onClick={onClose} className="text-gray-500 hover:text-white"><Icons.X size={16} /></button>
        </div>


        <div className="flex gap-2 mb-3">
          <button onClick={() => setType('buy')} className={`flex-1 py-1.5 text-xs rounded font-bold transition-colors ${type === 'buy' ? 'bg-red-600 text-white' : 'bg-[#eadfcb] text-gray-500'}`}>买入</button>
          <button onClick={() => setType('sell')} className={`flex-1 py-1.5 text-xs rounded font-bold transition-colors ${type === 'sell' ? 'bg-green-600 text-white' : 'bg-[#eadfcb] text-gray-500'}`}>卖出</button>
        </div>

        <div className="space-y-2.5">
          <div className="grid grid-cols-2 gap-2">
            <div><label className="text-[10px] text-gray-500 mb-0.5 block">代码</label><input value={code} onChange={(e) => setCode(e.target.value)} placeholder="600xxx" className={inputCls} /></div>
            <div><label className="text-[10px] text-gray-500 mb-0.5 block">名称</label><input value={name} onChange={(e) => setName(e.target.value)} placeholder="股票名称" className={inputCls} /></div>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div><label className="text-[10px] text-gray-500 mb-0.5 block">价格</label><input type="number" value={price} onChange={(e) => setPrice(e.target.value)} placeholder="0.00" className={inputCls} /></div>
            <div><label className="text-[10px] text-gray-500 mb-0.5 block">数量（股）</label><input type="number" value={quantity} onChange={(e) => setQuantity(e.target.value)} placeholder="100" className={inputCls} /></div>
          </div>
          {type === 'sell' && (
            <div><label className="text-[10px] text-gray-500 mb-0.5 block">盈亏金额（元）</label><input type="number" value={pnl} onChange={(e) => setPnl(e.target.value)} placeholder="+1250 或 -500" className={inputCls} /></div>
          )}
          <div><label className="text-[10px] text-gray-500 mb-0.5 block">{type === 'buy' ? '买入理由' : '卖出理由'}</label><input value={reason} onChange={(e) => setReason(e.target.value)} placeholder="操作逻辑..." className={inputCls} /></div>
        </div>

        <div className="flex gap-2 mt-4">
          <button onClick={handleSubmit} className="flex-1 py-2 text-xs font-bold rounded bg-blue-600 text-white hover:bg-blue-500 transition-colors">提交记录</button>
          <button onClick={onClose} className="px-4 py-2 text-xs rounded border border-[#3b2e21] text-gray-400 hover:text-white transition-colors">取消</button>
        </div>
      </div>
    </div>
  );
};

export default TradeRecordForm;

