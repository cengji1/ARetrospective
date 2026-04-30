/*
 * 文件说明：主导航栏组件。
 * 作用：服务于通用界面模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useEffect, useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import { useLocation, useNavigate } from 'react-router-dom'; // 引入路由能力，处理跳转、参数和页面定位。
import { useTimeMachine } from '../../context/TimeMachineContext'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { ADMIN_TOKEN_CHANGED_EVENT, hasAdminToken } from '../../services/apiClient'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { Icons } from './Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import UserSettingsModal from './UserSettingsModal'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

const NAV_ITEMS = [
  { path: '/', label: '态势感知' },
  { path: '/auction', label: '集合竞价' },
  { path: '/newsnow', label: 'NewsNow 快讯' },
  { path: '/external', label: '外围风向' },
  { path: '/review', label: '涨停复盘' },
  { path: '/dragon', label: '龙虎榜' },
  { path: '/analysis', label: '深度分析' },
  { path: '/performance', label: '性能测试' },
  { path: '/my', label: '我的复盘' },
];

interface NavBarProps {
  onSearchClick?: () => void;
}

const NavBar: React.FC<NavBarProps> = ({ onSearchClick }) => {
  const navigate = useNavigate(); // 声明 navigate 变量，保存后续逻辑反复要使用的中间结果。
  const location = useLocation(); // 声明 location 变量，保存后续逻辑反复要使用的中间结果。
  const { selectedDate, setSelectedDate, isHistoryMode, todayStr } = useTimeMachine(); // 声明 { selected Date, set Selected Date, is History Mode, today Str } 变量，保存后续逻辑反复要使用的中间结果。
  const [settingsOpen, setSettingsOpen] = useState(false); // 声明 settingsOpen 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false); // 声明 mobileMenuOpen 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [hasAdminAccess, setHasAdminAccess] = useState(hasAdminToken()); // 声明 hasAdminAccess 状态，用来驱动当前组件对应的界面数据和交互结果。

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    setMobileMenuOpen(false); // 更新 Mobile Menu Open 对应的组件状态，驱动界面内容或交互反馈同步变化。
  }, [location.pathname]);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    const refreshAdminAccess = () => { // 定义 refreshAdminAccess 这段可复用处理逻辑，集中处理当前组件的业务行为。
      setHasAdminAccess(hasAdminToken()); // 更新 Has Admin Access 对应的组件状态，驱动界面内容或交互反馈同步变化。
    };

    refreshAdminAccess();
    window.addEventListener(ADMIN_TOKEN_CHANGED_EVENT, refreshAdminAccess); // 绑定浏览器事件监听，让组件可以响应外部交互或环境变化。
    window.addEventListener('storage', refreshAdminAccess); // 绑定浏览器事件监听，让组件可以响应外部交互或环境变化。
    return () => {
      window.removeEventListener(ADMIN_TOKEN_CHANGED_EVENT, refreshAdminAccess); // 移除前面绑定的浏览器事件监听，避免组件卸载后残留副作用。
      window.removeEventListener('storage', refreshAdminAccess); // 移除前面绑定的浏览器事件监听，避免组件卸载后残留副作用。
    };
  }, []);

  const handleDateChange = (value: string) => { // 定义 handleDateChange 这段可复用处理逻辑，集中处理当前组件的业务行为。
    setSelectedDate(value === todayStr ? 'today' : value); // 更新 Selected Date 对应的组件状态，驱动界面内容或交互反馈同步变化。
  };

  const handleNavigate = (path: string) => { // 定义 handleNavigate 这段可复用处理逻辑，集中处理当前组件的业务行为。
    setMobileMenuOpen(false); // 更新 Mobile Menu Open 对应的组件状态，驱动界面内容或交互反馈同步变化。
    navigate(path);
  };

  return (
    <>
      {isHistoryMode && (
        <div className="h-8 bg-gradient-to-r from-yellow-900/80 to-orange-900/80 border-b border-yellow-700 flex items-center justify-center gap-3 shrink-0 z-50">
          <Icons.Clock size={14} className="text-yellow-400" />
          <span className="text-xs text-yellow-200 font-bold">
            历史回放模式 - {selectedDate}
          </span>
          <button
            onClick={() => setSelectedDate('today')} // 更新 Selected Date 对应的组件状态，驱动界面内容或交互反馈同步变化。
            className="text-[10px] px-2 py-0.5 rounded bg-yellow-700 text-white hover:bg-yellow-600 transition-colors"
          >
            返回今日
          </button>
        </div>
      )}

      <header className="min-h-12 bg-[#f8f2e4]/95 border-b border-[#3b2e21] flex items-center justify-between px-3 md:px-4 py-2 md:py-0 shrink-0 shadow-md z-40 backdrop-blur-sm">
        <div className="flex items-center gap-3 md:gap-6 min-w-0">
          <button
            type="button"
            className="flex items-center gap-2 cursor-pointer"
            onClick={() => handleNavigate('/')}
          >
            <div className="w-6 h-6 bg-[#b72914] rounded flex items-center justify-center border border-[#8e2a1b]">
              <Icons.TrendingUp size={16} className="text-white" />
            </div>
            <h1 className="font-bold text-gray-100 tracking-[0.08em] text-lg">
              短线社
            </h1>
          </button>

          <nav className="hidden md:flex items-center gap-1">
            {NAV_ITEMS.map((item) => { // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
              const isActive = location.pathname === item.path; // 声明 is Active 变量，保存后续逻辑反复要使用的中间结果。
              return (
                <button
                  key={item.path}
                  onClick={() => handleNavigate(item.path)}
                  className={`px-3 py-1.5 text-xs rounded transition-colors ${
                    isActive
                      ? 'bg-[#b72914] text-[#fff4e8] border border-[#8e2a1b] font-bold'
                      : 'text-gray-400 hover:text-[#b72914] hover:bg-[#eadfcb] border border-transparent hover:border-[#b72914]/40'
                  }`}
                >
                  {item.label}
                </button>
              );
            })}
          </nav>
        </div>

        <div className="flex items-center gap-2 md:gap-3">
          <button
            onClick={() => setSettingsOpen(true)} // 更新 Settings Open 对应的组件状态，驱动界面内容或交互反馈同步变化。
            className="flex items-center gap-1.5 px-2.5 py-1 rounded border border-[#3b2e21] text-gray-500 hover:text-white hover:border-blue-500 transition-colors text-xs"
            title="用户设置"
          >
            <Icons.Settings size={12} />
            <span className="hidden sm:inline text-[10px]">设置</span>
          </button>

          {hasAdminAccess && (
            <button
              onClick={() => handleNavigate('/admin')}
              className="flex items-center gap-1.5 px-2.5 py-1 rounded border border-[#3b2e21] text-gray-500 hover:text-white hover:border-blue-500 transition-colors text-xs"
              title="后台控制台"
            >
              <Icons.Briefcase size={12} />
              <span className="hidden sm:inline text-[10px]">后台</span>
            </button>
          )}

          <button
            onClick={() => onSearchClick?.()}
            className="flex items-center gap-1.5 px-2.5 py-1 rounded border border-[#3b2e21] text-gray-500 hover:text-white hover:border-gray-500 transition-colors text-xs"
            title="Ctrl+K 搜索"
          >
            <Icons.Search size={12} />
            <span className="hidden sm:inline text-[10px]">搜索</span>
            <kbd className="hidden md:inline text-[9px] bg-[#eadfcb] px-1 rounded border border-[#3b2e21] ml-1 font-mono">
              Ctrl K
            </kbd>
          </button>

          <input
            type="date"
            value={selectedDate === 'today' ? todayStr : selectedDate}
            max={todayStr}
            onChange={(event) => handleDateChange(event.target.value)}
            className="hidden md:block bg-[#f6efdf] border border-[#3b2e21] rounded px-2 py-1 text-[10px] text-gray-400 focus:outline-none focus:border-blue-500 cursor-pointer w-28"
          />

          <button
            type="button"
            onClick={() => setMobileMenuOpen((prev) => !prev)} // 更新 Mobile Menu Open 对应的组件状态，驱动界面内容或交互反馈同步变化。
            aria-label={mobileMenuOpen ? '关闭导航菜单' : '打开导航菜单'}
            aria-expanded={mobileMenuOpen}
            aria-controls="mobile-primary-nav"
            className="md:hidden flex items-center justify-center w-8 h-8 rounded border border-[#3b2e21] text-gray-500 hover:text-white hover:border-[#b72914] transition-colors"
          >
            {mobileMenuOpen ? <Icons.X size={14} /> : <Icons.Menu size={14} />}
          </button>
        </div>
      </header>

      {mobileMenuOpen && (
        <div
          id="mobile-primary-nav"
          className="md:hidden border-b border-[#3b2e21] bg-[#f6efdf] px-3 py-3 space-y-3 shadow-sm"
        >
          <nav className="grid grid-cols-2 gap-2">
            {NAV_ITEMS.map((item) => { // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
              const isActive = location.pathname === item.path; // 声明 is Active 变量，保存后续逻辑反复要使用的中间结果。
              return (
                <button
                  key={item.path}
                  onClick={() => handleNavigate(item.path)}
                  className={`px-3 py-2 text-xs rounded text-left transition-colors ${
                    isActive
                      ? 'bg-[#b72914] text-[#fff4e8] border border-[#8e2a1b] font-bold'
                      : 'bg-[#f8f2e4] text-gray-500 border border-[#d9cbb2] hover:text-[#b72914] hover:border-[#b72914]/40'
                  }`}
                >
                  {item.label}
                </button>
              );
            })}
          </nav>

          {hasAdminAccess && (
            <button
              onClick={() => handleNavigate('/admin')}
              className="w-full px-3 py-2 text-xs rounded border border-[#b72914]/40 bg-[#f8f2e4] text-gray-500 hover:text-white hover:border-[#b72914] transition-colors"
            >
              进入后台控制台
            </button>
          )}

          <div className="rounded border border-[#d9cbb2] bg-[#f8f2e4] p-3 space-y-2">
            <label htmlFor="mobile-trade-date" className="block text-[11px] text-gray-500">
              历史回放日期
            </label>
            <input
              id="mobile-trade-date"
              type="date"
              value={selectedDate === 'today' ? todayStr : selectedDate}
              max={todayStr}
              onChange={(event) => handleDateChange(event.target.value)}
              className="w-full bg-[#f6efdf] border border-[#3b2e21] rounded px-2 py-1.5 text-[11px] text-gray-400 focus:outline-none focus:border-blue-500 cursor-pointer"
            />
          </div>
        </div>
      )}

      <UserSettingsModal isOpen={settingsOpen} onClose={() => setSettingsOpen(false)} />
    </>
  );
};

export default NavBar;
