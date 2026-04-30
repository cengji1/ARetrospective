/*
 * 文件说明：我的复盘页面容器页面。
 * 作用：负责组装页面级组件、请求数据并承接导航进入后的主要业务视图。
 */

import React, { useState } from 'react'; // 引入页面本地状态能力。
import NavBar from '../components/common/NavBar'; // 顶部导航。
import SubNavBar from '../components/common/SubNavBar'; // 页面内标签切换栏。
import { Icons } from '../components/common/Icons'; // 提示图标。
import TradeJournal from '../components/my/TradeJournal'; // 操作日记子页面。
import TradePlanView from '../components/my/TradePlanView'; // 明日计划子页面。
import ReviewChecklist from '../components/my/ReviewChecklist'; // 复盘清单子页面。
import { hasAdminToken, shouldUseMock } from '../services/apiClient'; // 判断是否具备访问受保护接口的条件。

const TABS = [ // “我的复盘”页的三个一级标签。
  { key: 'journal', label: '操作日记', icon: Icons.FileText },
  { key: 'plan', label: '明日计划', icon: Icons.Sparkles },
  { key: 'checklist', label: '复盘清单', icon: Icons.Activity },
];

const MyPage: React.FC<{ onSearchClick?: () => void }> = ({ onSearchClick }) => {
  const [activeTab, setActiveTab] = useState('journal'); // 当前激活的个人复盘标签。
  const needsAccessToken = !shouldUseMock() && !hasAdminToken(); // 真接口模式下未录入管理令牌时禁止访问。

  return (
    <div className="h-full flex flex-col bg-[#efe3cf] text-[#1f1a15] overflow-hidden">
      <NavBar onSearchClick={onSearchClick} />
      <SubNavBar tabs={TABS} activeTab={activeTab} onTabChange={setActiveTab} />

      <div className="flex-1 min-h-0">
        {needsAccessToken ? (
          <div className="h-full flex items-center justify-center p-6">
            <div className="w-full max-w-lg rounded-lg border border-[#3b2e21] bg-[#f8f2e4] p-5 text-center space-y-3">
              <div className="flex items-center justify-center gap-2 text-gray-100">
                <Icons.AlertTriangle size={16} className="text-yellow-500" />
                <span className="text-sm font-bold">需要访问令牌</span>
              </div>
              <p className="text-xs text-gray-500 leading-6">
                “我的复盘”数据已收口为受保护接口。请先点击右上角“设置”，录入后端 `ADMIN_TOKEN`，再刷新继续使用。
              </p>
            </div>
          </div>
        ) : activeTab === 'journal' ? (
          <TradeJournal />
        ) : activeTab === 'plan' ? (
          <TradePlanView />
        ) : (
          <ReviewChecklist />
        )}
      </div>
    </div>
  );
};

export default MyPage;

