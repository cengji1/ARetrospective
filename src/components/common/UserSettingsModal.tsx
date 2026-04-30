/*
 * 文件说明：用户设置弹窗组件。
 * 作用：服务于通用界面模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useEffect, useRef, useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import { useNavigate } from 'react-router-dom'; // 引入路由能力，处理跳转、参数和页面定位。
import { Icons } from './Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import {
  clearAdminToken,
  getAdminToken,
  hasAdminToken,
  isAuthError,
  setAdminToken,
  setUseMock,
  shouldUseMock,
} from '../../services/apiClient';
import {
  fetchNewsNowSettings,
  fetchSystemStatus,
  type SystemStatus,
} from '../../services/systemService';

interface UserSettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
}

const LOCAL_USER_KEYS = [
  'trades_v1',
  'diary_v1',
  'watchplan_v1',
  'checklist_v1',
  'watchlist_v1',
];

const UserSettingsModal: React.FC<UserSettingsModalProps> = ({ isOpen, onClose }) => {
  const navigate = useNavigate(); // 声明 navigate 变量，保存后续逻辑反复要使用的中间结果。
  const dialogRef = useRef<HTMLDivElement | null>(null); // 保存 dialogRef 引用，让组件在多次渲染之间复用同一份可变对象。
  const closeButtonRef = useRef<HTMLButtonElement | null>(null); // 保存 closeButtonRef 引用，让组件在多次渲染之间复用同一份可变对象。
  const [isMock, setIsMock] = useState(shouldUseMock()); // 声明 isMock 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [status, setStatus] = useState<SystemStatus | null>(null); // 声明 status 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [loadingStatus, setLoadingStatus] = useState(false); // 声明 loadingStatus 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [savingAdminToken, setSavingAdminToken] = useState(false); // 声明 savingAdminToken 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [switching, setSwitching] = useState(false); // 声明 switching 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [adminTokenInput, setAdminTokenInput] = useState(getAdminToken()); // 声明 adminTokenInput 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [adminTokenPresent, setAdminTokenPresent] = useState(hasAdminToken()); // 声明 adminTokenPresent 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [error, setError] = useState(''); // 声明 error 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [message, setMessage] = useState(''); // 声明 message 状态，用来驱动当前组件对应的界面数据和交互结果。

  const loadSystemStatus = async () => { // 定义异步函数 loadSystemStatus，负责请求数据或执行当前交互对应的业务流程。
    setLoadingStatus(true); // 更新 Loading Status 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setError(''); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
    try {
      const data = await fetchSystemStatus(); // 等待这一步异步处理完成后，再继续执行后续逻辑。
      setStatus(data); // 更新 Status 对应的组件状态，驱动界面内容或交互反馈同步变化。
    } catch { // 捕获上方异步请求或业务处理过程中抛出的异常。
      setStatus(null); // 更新 Status 对应的组件状态，驱动界面内容或交互反馈同步变化。
      setError('后端状态不可用，请确认后端服务已经启动。'); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
    } finally { // 无论前面的成功或失败结果如何，都在这里收尾清理状态。
      setLoadingStatus(false); // 更新 Loading Status 对应的组件状态，驱动界面内容或交互反馈同步变化。
    }
  };

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (!isOpen) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    setIsMock(shouldUseMock()); // 更新 Is Mock 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setAdminTokenInput(getAdminToken()); // 更新 Admin Token Input 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setAdminTokenPresent(hasAdminToken()); // 更新 Admin Token Present 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setError(''); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setMessage(''); // 更新 Message 对应的组件状态，驱动界面内容或交互反馈同步变化。
    void loadSystemStatus();
  }, [isOpen]);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (!isOpen) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    const timer = window.setTimeout(() => { // 更新 Timeout 对应的组件状态，驱动界面内容或交互反馈同步变化。
      closeButtonRef.current?.focus();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [isOpen]);

  const handleDialogKeyDown = (event: React.KeyboardEvent<HTMLDivElement>) => { // 定义 handleDialogKeyDown 这段可复用处理逻辑，集中处理当前组件的业务行为。
    if (event.key === 'Escape') { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      event.preventDefault();
      onClose();
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    if (event.key !== 'Tab') { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    const dialog = dialogRef.current; // 声明 dialog 变量，保存后续逻辑反复要使用的中间结果。
    if (!dialog) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    const focusable = Array.from(
      dialog.querySelectorAll<HTMLElement>(
        'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])',
      ),
    ).filter((element) => !element.hasAttribute('disabled') && element.tabIndex !== -1); // 按当前条件过滤列表，只保留后续界面需要展示的那部分数据。

    if (focusable.length === 0) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      event.preventDefault();
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    const first = focusable[0]; // 声明 first 变量，保存后续逻辑反复要使用的中间结果。
    const last = focusable[focusable.length - 1]; // 声明 last 变量，保存后续逻辑反复要使用的中间结果。
    const active = document.activeElement as HTMLElement | null; // 声明 active 变量，保存后续逻辑反复要使用的中间结果。

    if (event.shiftKey) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      if (!active || active === first || !dialog.contains(active)) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
        event.preventDefault();
        last.focus();
      }
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    if (!active || active === last || !dialog.contains(active)) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      event.preventDefault();
      first.focus();
    }
  };

  const switchToRealData = async () => { // 定义异步函数 switchToRealData，负责请求数据或执行当前交互对应的业务流程。
    setSwitching(true); // 更新 Switching 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setMessage('正在检查后端可用性...'); // 更新 Message 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setError(''); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
    try {
      await fetchSystemStatus(); // 等待这一步异步处理完成后，再继续执行后续逻辑。
      setUseMock(false); // 更新 Use Mock 对应的组件状态，驱动界面内容或交互反馈同步变化。
      setMessage('已切换为真实数据，页面即将刷新。'); // 更新 Message 对应的组件状态，驱动界面内容或交互反馈同步变化。
      window.setTimeout(() => window.location.reload(), 300); // 更新 Timeout 对应的组件状态，驱动界面内容或交互反馈同步变化。
    } catch { // 捕获上方异步请求或业务处理过程中抛出的异常。
      setMessage(''); // 更新 Message 对应的组件状态，驱动界面内容或交互反馈同步变化。
      setError('切换失败：后端不可用，请先启动后端服务。'); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
    } finally { // 无论前面的成功或失败结果如何，都在这里收尾清理状态。
      setSwitching(false); // 更新 Switching 对应的组件状态，驱动界面内容或交互反馈同步变化。
    }
  };

  const switchToMockData = () => { // 定义 switchToMockData 这段可复用处理逻辑，集中处理当前组件的业务行为。
    setSwitching(true); // 更新 Switching 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setUseMock(true); // 更新 Use Mock 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setMessage('已切换为模拟数据，页面即将刷新。'); // 更新 Message 对应的组件状态，驱动界面内容或交互反馈同步变化。
    window.setTimeout(() => window.location.reload(), 250); // 更新 Timeout 对应的组件状态，驱动界面内容或交互反馈同步变化。
  };

  const clearLocalData = () => { // 定义 clearLocalData 这段可复用处理逻辑，集中处理当前组件的业务行为。
    const confirmed = window.confirm('确认清理本地“我的复盘”数据吗？此操作不可恢复。'); // 声明 confirmed 变量，保存后续逻辑反复要使用的中间结果。
    if (!confirmed) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }
    LOCAL_USER_KEYS.forEach((key) => localStorage.removeItem(key));
    setMessage('本地数据已清理。'); // 更新 Message 对应的组件状态，驱动界面内容或交互反馈同步变化。
  };

  const saveAccessToken = async () => { // 定义异步函数 saveAccessToken，负责请求数据或执行当前交互对应的业务流程。
    const normalizedToken = adminTokenInput.trim(); // 声明 normalized Token 变量，保存后续逻辑反复要使用的中间结果。
    if (!normalizedToken) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      setError('访问令牌不能为空。'); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    const previousToken = getAdminToken(); // 声明 previous Token 变量，保存后续逻辑反复要使用的中间结果。
    setSavingAdminToken(true); // 更新 Saving Admin Token 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setError(''); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setMessage(''); // 更新 Message 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setAdminToken(normalizedToken); // 更新 Admin Token 对应的组件状态，驱动界面内容或交互反馈同步变化。

    try {
      await fetchNewsNowSettings(); // 等待这一步异步处理完成后，再继续执行后续逻辑。
      setAdminTokenPresent(true); // 更新 Admin Token Present 对应的组件状态，驱动界面内容或交互反馈同步变化。
      setMessage('访问令牌验证通过，页面即将刷新。'); // 更新 Message 对应的组件状态，驱动界面内容或交互反馈同步变化。
      window.setTimeout(() => window.location.reload(), 250); // 更新 Timeout 对应的组件状态，驱动界面内容或交互反馈同步变化。
    } catch (saveError) { // 捕获上方异步请求或业务处理过程中抛出的异常。
      if (previousToken) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
        setAdminToken(previousToken); // 更新 Admin Token 对应的组件状态，驱动界面内容或交互反馈同步变化。
      } else {
        clearAdminToken();
      }
      setAdminTokenPresent(Boolean(previousToken)); // 更新 Admin Token Present 对应的组件状态，驱动界面内容或交互反馈同步变化。
      setError( // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
        isAuthError(saveError)
          ? '访问令牌无效，请检查后重试。'
          : '访问令牌验证失败，请确认后端服务可用。',
      );
    } finally { // 无论前面的成功或失败结果如何，都在这里收尾清理状态。
      setSavingAdminToken(false); // 更新 Saving Admin Token 对应的组件状态，驱动界面内容或交互反馈同步变化。
    }
  };

  const clearAccessToken = () => { // 定义 clearAccessToken 这段可复用处理逻辑，集中处理当前组件的业务行为。
    clearAdminToken();
    setAdminTokenInput(''); // 更新 Admin Token Input 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setAdminTokenPresent(false); // 更新 Admin Token Present 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setMessage('访问令牌已清除，页面即将刷新。'); // 更新 Message 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setError(''); // 更新 Error 对应的组件状态，驱动界面内容或交互反馈同步变化。
    window.setTimeout(() => window.location.reload(), 200); // 更新 Timeout 对应的组件状态，驱动界面内容或交互反馈同步变化。
  };

  if (!isOpen) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return null; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }

  return (
    <div
      className="fixed inset-0 z-[120] flex items-center justify-center bg-black/65 backdrop-blur-sm p-4"
      onClick={onClose}
    >
      <div
        ref={dialogRef}
        className="w-full max-w-xl rounded-lg border border-[#3b2e21] bg-[#f8f2e4] shadow-2xl"
        role="dialog"
        aria-modal="true"
        aria-labelledby="user-settings-title"
        tabIndex={-1}
        onClick={(event) => event.stopPropagation()}
        onKeyDown={handleDialogKeyDown}
      >
        <div className="flex items-center justify-between px-4 py-3 border-b border-[#3b2e21]">
          <div className="flex items-center gap-2 text-gray-100">
            <Icons.Settings size={16} className="text-blue-400" />
            <h2 id="user-settings-title" className="text-sm font-bold">用户设置</h2>
          </div>
          <button
            ref={closeButtonRef}
            onClick={onClose}
            className="text-gray-500 hover:text-white transition-colors"
            aria-label="关闭设置"
          >
            <Icons.X size={18} />
          </button>
        </div>

        <div className="p-4 space-y-4 text-xs text-gray-300">
          <section className="rounded border border-[#3b2e21] bg-[#f6efdf] p-3 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-gray-100">
                <Icons.Activity size={14} className={isMock ? 'text-yellow-400' : 'text-green-400'} />
                <span className="font-semibold">数据源模式</span>
              </div>
              <span
                className={`px-2 py-0.5 rounded text-[11px] font-bold ${
                  isMock
                    ? 'bg-yellow-900/40 text-yellow-300 border border-yellow-700'
                    : 'bg-green-900/40 text-green-300 border border-green-700'
                }`}
              >
                {isMock ? '模拟数据' : '真实数据'}
              </span>
            </div>

            <div className="flex flex-wrap gap-2">
              {isMock ? (
                <button
                  onClick={() => void switchToRealData()}
                  disabled={switching}
                  className="px-3 py-1.5 rounded bg-green-600 text-white hover:bg-green-500 disabled:opacity-60 transition-colors"
                >
                  一键切换为真实数据
                </button>
              ) : (
                <button
                  onClick={switchToMockData}
                  disabled={switching}
                  className="px-3 py-1.5 rounded bg-yellow-600 text-white hover:bg-yellow-500 disabled:opacity-60 transition-colors"
                >
                  切换为模拟数据
                </button>
              )}
              <button
                onClick={() => void loadSystemStatus()}
                disabled={loadingStatus}
                className="px-3 py-1.5 rounded border border-[#3b2e21] text-gray-300 hover:text-white hover:border-gray-500 disabled:opacity-60 transition-colors"
              >
                刷新后端状态
              </button>
            </div>

            <div className="text-[11px] text-gray-500">
              {loadingStatus
                ? '正在检查后端状态...'
                : status
                  ? `后端在线，最近同步日：${status.lastSyncDate || '--'}，交易日历：${status.tradeCalendarLoaded ? '已加载' : '未加载'}`
                  : '当前无法读取后端状态。'}
            </div>
          </section>

          <section className="rounded border border-[#3b2e21] bg-[#f6efdf] p-3 space-y-2">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-gray-100">
                <Icons.Settings size={14} className="text-blue-400" />
                <span className="font-semibold">访问令牌</span>
              </div>
              <span
                className={`px-2 py-0.5 rounded text-[11px] font-bold ${
                  adminTokenPresent
                    ? 'bg-green-900/40 text-green-300 border border-green-700'
                    : 'bg-yellow-900/40 text-yellow-300 border border-yellow-700'
                }`}
              >
                {adminTokenPresent ? '已保存' : '未保存'}
              </span>
            </div>
            <p className="text-[11px] text-gray-500 leading-6">
              管理后台和受保护接口依赖后端 `ADMIN_TOKEN`。保存成功后，导航栏右上角会出现后台入口。
            </p>
            <input
              type="password"
              value={adminTokenInput}
              onChange={(event) => setAdminTokenInput(event.target.value)} // 更新 Admin Token Input 对应的组件状态，驱动界面内容或交互反馈同步变化。
              placeholder="输入后端 ADMIN_TOKEN"
              className="w-full bg-[#f4ebda] border border-[#3b2e21] rounded px-2 py-1.5 text-xs text-gray-200 focus:outline-none focus:border-blue-500"
            />
            <div className="flex flex-wrap gap-2">
              <button
                onClick={() => void saveAccessToken()}
                disabled={savingAdminToken}
                className="px-3 py-1.5 rounded bg-blue-600 text-white hover:bg-blue-500 disabled:opacity-60 transition-colors"
              >
                {savingAdminToken ? '验证中...' : '验证并保存访问令牌'}
              </button>
              <button
                onClick={clearAccessToken}
                disabled={savingAdminToken || !adminTokenPresent}
                className="px-3 py-1.5 rounded border border-[#3b2e21] text-gray-300 hover:text-white hover:border-gray-500 disabled:opacity-60 transition-colors"
              >
                清除访问令牌
              </button>
            </div>
          </section>

          <section className="rounded border border-[#3b2e21] bg-[#f6efdf] p-3 space-y-3">
            <div className="flex items-center gap-2 text-gray-100">
              <Icons.Briefcase size={14} className="text-blue-400" />
              <span className="font-semibold">后台入口</span>
            </div>
            <p className="text-[11px] text-gray-500 leading-6">
              NewsNow 设置、同步控制、缓存健康和系统概览已经迁移到独立的 `/admin`
              管理控制台。这里保留轻量入口和浏览器侧设置。
            </p>
            <div className="flex flex-wrap gap-2 items-center">
              <button
                onClick={() => {
                  onClose();
                  navigate('/admin');
                }}
                disabled={!adminTokenPresent}
                className="px-3 py-1.5 rounded bg-blue-600 text-white hover:bg-blue-500 disabled:opacity-60 transition-colors"
              >
                打开后台控制台
              </button>
              {!adminTokenPresent && (
                <div className="text-[11px] text-gray-500">
                  先保存访问令牌，后台入口才会可用。
                </div>
              )}
            </div>
          </section>

          <section className="rounded border border-[#3b2e21] bg-[#f6efdf] p-3 space-y-2">
            <div className="flex items-center gap-2 text-gray-100">
              <Icons.RotateCcw size={14} className="text-blue-400" />
              <span className="font-semibold">本地数据管理</span>
            </div>
            <p className="text-[11px] text-gray-500">
              仅清理当前浏览器中的“我的复盘”本地缓存，不影响后端数据库，也不影响后台控制台状态。
            </p>
            <button
              onClick={clearLocalData}
              className="px-3 py-1.5 rounded border border-red-800 text-red-300 hover:text-white hover:bg-red-900/40 transition-colors"
            >
              清理本地数据
            </button>
          </section>

          <section className="rounded border border-[#3b2e21] bg-[#f6efdf] p-3 space-y-1 text-[11px] text-gray-500">
            <div className="flex items-center gap-2 text-gray-100 mb-1">
              <Icons.Search size={14} className="text-blue-400" />
              <span className="font-semibold">快捷操作</span>
            </div>
            <div>1. 全局搜索：`Ctrl/Cmd + K`</div>
            <div>2. 历史回放：顶部日期选择器</div>
            <div>3. 管理后台：保存令牌后使用导航栏“后台”入口</div>
          </section>

          {message && (
            <div className="rounded border border-green-800 bg-green-900/20 px-3 py-2 text-[11px] text-green-300">
              {message}
            </div>
          )}
          {error && (
            <div className="rounded border border-red-800 bg-red-900/20 px-3 py-2 text-[11px] text-red-300 flex items-center gap-1.5">
              <Icons.AlertTriangle size={12} />
              {error}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default UserSettingsModal;
