/*
 * 文件说明：个股详情弹窗组件。
 * 作用：服务于涨停复盘模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React, { useEffect, useMemo, useRef, useState } from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。
import { useNavigate } from 'react-router-dom'; // 引入路由能力，处理跳转、参数和页面定位。
import type { Stock } from '../../types/stock'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { Icons } from '../common/Icons'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { formatMoney } from '../../utils/format'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import StockDiagnosisCard from './StockDiagnosis'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import StockThemeAnalysisCard from './StockThemeAnalysis'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { classifyLimitType } from '../../utils/limitType'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { useTimeMachine } from '../../context/TimeMachineContext'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { formatLocalDate } from '../../utils/date'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。
import { buildStockChartUrl } from '../../services/chartService'; // 引入当前文件依赖的模块或对象，供后续组件逻辑使用。

interface StockDetailModalProps {
  stock: Stock | null;
  onClose: () => void;
  resolvedDate?: string;
}

interface InsightProfile {
  title: string;
  value: string;
  note: string;
  icon: React.ComponentType<{ size?: number; className?: string }>;
  iconClassName: string;
  cardClassName: string;
}

interface ObservationItem {
  title: string;
  text: string;
  className: string;
}

interface MobileSectionToggleProps {
  open: boolean;
  title: string;
  subtitle: string;
  badge?: string;
  icon: React.ComponentType<{ size?: number; className?: string }>;
  onClick: () => void;
}

interface DesktopNavItem {
  key: string;
  label: string;
}

const surfaceClassName =
  'rounded-[24px] border border-[#dbc8ad] bg-[#fbf6ed] shadow-[0_16px_40px_rgba(56,35,20,0.08)]';

const defaultMobileSections = {
  charts: false,
  analysis: false,
  context: true,
};

const desktopNavItems: DesktopNavItem[] = [
  { key: 'market', label: '盘口画像' },
  { key: 'charts', label: '行情图表' },
  { key: 'theme', label: '题材归因' },
  { key: 'diagnosis', label: 'AI诊断' },
  { key: 'context', label: '辅助视图' },
];

function MobileSectionToggle(props: MobileSectionToggleProps) { // 定义 MobileSectionToggle 函数，把当前这段处理逻辑封装成可复用入口。
  const Icon = props.icon; // 声明 Icon 变量，保存后续逻辑反复要使用的中间结果。

  return (
    <button
      type="button"
      onClick={props.onClick}
      className="flex w-full items-start justify-between rounded-[20px] border border-[#dbc8ad] bg-[#fbf6ed] px-4 py-3 text-left shadow-[0_10px_24px_rgba(56,35,20,0.06)] lg:hidden"
    >
      <div className="flex min-w-0 items-center gap-3">
        <span className="inline-flex rounded-full bg-[#f6ead5] p-2 text-[#8f3013]">
          <Icon size={16} />
        </span>
        <div className="min-w-0">
          <div className="text-[11px] font-medium tracking-[0.18em] text-[#a38363]">
            {props.title}
          </div>
          <div className="mt-1 text-sm font-semibold text-[#2f2318]">
            {props.subtitle}
          </div>
        </div>
      </div>
      <div className="ml-3 flex items-center gap-2">
        {props.badge ? (
          <span className="rounded-full bg-[#f6ead5] px-3 py-1 text-[11px] text-[#7a5838]">
            {props.badge}
          </span>
        ) : null}
        <span className="rounded-full border border-[#d9c7ac] bg-[#fffaf2] p-2 text-[#7a5838]">
          <Icons.ChevronDown
            size={14}
            className={`transition-transform ${props.open ? 'rotate-180' : ''}`}
          />
        </span>
      </div>
    </button>
  );
}

function buildBoardLabel(board: number): string { // 定义 buildBoardLabel 函数，把当前这段处理逻辑封装成可复用入口。
  return board <= 1 ? '\u9996\u677f' : `${board}\u8fde\u677f`; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function parseTimeToSeconds(time: string): number | null { // 定义 parseTimeToSeconds 函数，把当前这段处理逻辑封装成可复用入口。
  const parts = time.split(':').map((item) => Number(item)); // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
  if (parts.length < 2 || parts.some((item) => Number.isNaN(item))) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return null; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }

  const [hours, minutes, seconds = 0] = parts; // 声明 [hours, minutes, seconds 变量，保存后续逻辑反复要使用的中间结果。
  return hours * 3600 + minutes * 60 + seconds; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function normalizeAnalysisText(value: string): string { // 定义 normalizeAnalysisText 函数，把当前这段处理逻辑封装成可复用入口。
  return value.replace(/\r\n/g, '\n').replace(/[ \t]+\n/g, '\n').trim(); // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function normalizeStockCode(value: string): string { // 定义 normalizeStockCode 函数，把当前这段处理逻辑封装成可复用入口。
  const digits = value.replace(/\D/g, ''); // 声明 digits 变量，保存后续逻辑反复要使用的中间结果。
  return digits.length >= 6 ? digits.slice(-6) : digits; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function getSessionRatio(time: string): number { // 定义 getSessionRatio 函数，把当前这段处理逻辑封装成可复用入口。
  const seconds = parseTimeToSeconds(time); // 声明 seconds 变量，保存后续逻辑反复要使用的中间结果。
  if (seconds == null) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return 0.1; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }

  const start = 9 * 3600 + 25 * 60; // 声明 start 变量，保存后续逻辑反复要使用的中间结果。
  const end = 15 * 3600; // 声明 end 变量，保存后续逻辑反复要使用的中间结果。
  const ratio = (seconds - start) / (end - start); // 声明 ratio 变量，保存后续逻辑反复要使用的中间结果。
  return Math.min(0.94, Math.max(0.06, ratio)); // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function getSealDurationLabel(stock: Stock): string { // 定义 getSealDurationLabel 函数，把当前这段处理逻辑封装成可复用入口。
  const first = parseTimeToSeconds(stock.firstTime); // 声明 first 变量，保存后续逻辑反复要使用的中间结果。
  const final = parseTimeToSeconds(stock.sealTime); // 声明 final 变量，保存后续逻辑反复要使用的中间结果。
  if (first == null || final == null) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return '\u65f6\u95f4\u6570\u636e\u4e0d\u5b8c\u6574'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }

  const duration = Math.max(0, Math.round((final - first) / 60)); // 声明 duration 变量，保存后续逻辑反复要使用的中间结果。
  if (stock.openCount === 0 && duration === 0) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return '\u7ade\u4ef7\u76f4\u63a5\u5c01\u677f'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  if (duration <= 5) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return '\u5feb\u901f\u5b8c\u6210\u5c01\u677f'; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  if (duration <= 30) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return `${duration} \u5206\u949f\u5185\u5b8c\u6210\u5c01\u677f`; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }
  return `${duration} \u5206\u949f\u540e\u5b8c\u6210\u56de\u5c01`; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
}

function getSealProfile(stock: Stock): InsightProfile { // 定义 getSealProfile 函数，把当前这段处理逻辑封装成可复用入口。
  if (stock.sealMoney >= 300000000 && stock.openCount === 0) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      title: '\u5c01\u677f\u5f3a\u5ea6',
      value: '\u5f3a\u4e00\u81f4\u5c01\u677f',
      note: '\u5c01\u5355\u539a\u5ea6\u5145\u8db3\uff0c\u5168\u5929\u57fa\u672c\u65e0\u5206\u6b67\u3002',
      icon: Icons.Award,
      iconClassName: 'bg-[#8f3013]/12 text-[#8f3013]',
      cardClassName: 'border-[#efb18f] bg-[#fff1e6]',
    };
  }

  if (stock.sealMoney >= 120000000) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      title: '\u5c01\u677f\u5f3a\u5ea6',
      value: '\u627f\u63a5\u5145\u8db3',
      note: '\u76d8\u4e2d\u6709\u8d44\u91d1\u53cd\u590d\u7ef4\u62a4\uff0c\u5c01\u5355\u8d28\u91cf\u4e2d\u4e0a\u3002',
      icon: Icons.Award,
      iconClassName: 'bg-[#b45309]/12 text-[#b45309]',
      cardClassName: 'border-[#f2cb87] bg-[#fff7df]',
    };
  }

  return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    title: '\u5c01\u677f\u5f3a\u5ea6',
    value: '\u504f\u60c5\u7eea\u9a71\u52a8',
    note: '\u5c01\u5355\u989d\u4e00\u822c\uff0c\u6b21\u65e5\u66f4\u8981\u770b\u7ade\u4ef7\u548c\u627f\u63a5\u3002',
    icon: Icons.Award,
    iconClassName: 'bg-[#6b5a46]/12 text-[#6b5a46]',
    cardClassName: 'border-[#d9ccb7] bg-[#f7f2ea]',
  };
}

function getTurnoverProfile(stock: Stock): InsightProfile { // 定义 getTurnoverProfile 函数，把当前这段处理逻辑封装成可复用入口。
  if (stock.turnover >= 28) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      title: '\u7b79\u7801\u753b\u50cf',
      value: '\u9ad8\u6362\u624b\u63a5\u529b',
      note: '\u535a\u5f08\u5145\u5206\uff0c\u6b21\u65e5\u9700\u89c2\u5bdf\u5151\u73b0\u538b\u529b\u3002',
      icon: Icons.Activity,
      iconClassName: 'bg-[#9a3412]/12 text-[#9a3412]',
      cardClassName: 'border-[#efb18f] bg-[#fff1e6]',
    };
  }

  if (stock.turnover >= 10) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      title: '\u7b79\u7801\u753b\u50cf',
      value: '\u6362\u624b\u5145\u5206',
      note: '\u7b79\u7801\u5b8c\u6210\u4ea4\u6362\uff0c\u540e\u7eed\u66f4\u770b\u664b\u7ea7\u6548\u7387\u3002',
      icon: Icons.Activity,
      iconClassName: 'bg-[#b45309]/12 text-[#b45309]',
      cardClassName: 'border-[#f2cb87] bg-[#fff7df]',
    };
  }

  return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    title: '\u7b79\u7801\u753b\u50cf',
    value: '\u7f29\u91cf\u9501\u7b79',
    note: '\u7b79\u7801\u76f8\u5bf9\u96c6\u4e2d\uff0c\u5f3a\u5ea6\u66f4\u770b\u80fd\u5426\u7ee7\u7eed\u8d85\u9884\u671f\u3002',
    icon: Icons.Activity,
    iconClassName: 'bg-[#28546f]/12 text-[#28546f]',
    cardClassName: 'border-[#b9d7df] bg-[#eff9fb]',
  };
}

function getCapProfile(stock: Stock): InsightProfile { // 定义 getCapProfile 函数，把当前这段处理逻辑封装成可复用入口。
  if (stock.floatVal <= 5000000000) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      title: '\u5e02\u503c\u5c42\u7ea7',
      value: '\u5c0f\u76d8\u9ad8\u5f39\u6027',
      note: '\u8d44\u91d1\u66f4\u5bb9\u6613\u505a\u51fa\u8fde\u7eed\u52a0\u901f\uff0c\u4f46\u6ce2\u52a8\u66f4\u5927\u3002',
      icon: Icons.Briefcase,
      iconClassName: 'bg-[#1d4ed8]/12 text-[#1d4ed8]',
      cardClassName: 'border-[#bcd4ff] bg-[#eef4ff]',
    };
  }

  if (stock.floatVal <= 20000000000) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      title: '\u5e02\u503c\u5c42\u7ea7',
      value: '\u4e2d\u76d8\u535a\u5f08',
      note: '\u65e2\u770b\u9898\u6750\u70ed\u5ea6\uff0c\u4e5f\u8981\u770b\u589e\u91cf\u8d44\u91d1\u662f\u5426\u627f\u63a5\u3002',
      icon: Icons.Briefcase,
      iconClassName: 'bg-[#0f766e]/12 text-[#0f766e]',
      cardClassName: 'border-[#b6e1db] bg-[#eefaf7]',
    };
  }

  return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    title: '\u5e02\u503c\u5c42\u7ea7',
    value: '\u5927\u5e02\u503c\u62b1\u56e2',
    note: '\u66f4\u504f\u8d8b\u52bf\u8d44\u91d1\u98ce\u683c\uff0c\u6301\u7eed\u6027\u4f9d\u8d56\u677f\u5757\u5171\u632f\u3002',
    icon: Icons.Briefcase,
    iconClassName: 'bg-[#6b5a46]/12 text-[#6b5a46]',
    cardClassName: 'border-[#d9ccb7] bg-[#f7f2ea]',
  };
}

function getRhythmProfile(stock: Stock): InsightProfile { // 定义 getRhythmProfile 函数，把当前这段处理逻辑封装成可复用入口。
  const firstSeconds = parseTimeToSeconds(stock.firstTime); // 声明 first Seconds 变量，保存后续逻辑反复要使用的中间结果。
  const sealSeconds = parseTimeToSeconds(stock.sealTime); // 声明 seal Seconds 变量，保存后续逻辑反复要使用的中间结果。
  const earlySeal = firstSeconds != null && firstSeconds <= 9 * 3600 + 35 * 60; // 声明 early Seal 变量，保存后续逻辑反复要使用的中间结果。
  const lateSeal = sealSeconds != null && sealSeconds >= 14 * 3600; // 声明 late Seal 变量，保存后续逻辑反复要使用的中间结果。

  if (stock.openCount === 0 && earlySeal) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      title: '\u5c01\u677f\u8282\u594f',
      value: '\u7ade\u4ef7\u5b9a\u65b9\u5411',
      note: '\u5f00\u76d8\u5c31\u7ed9\u51fa\u5f3a\u9884\u671f\uff0c\u76d8\u4e2d\u51e0\u4e4e\u65e0\u5206\u6b67\u673a\u4f1a\u3002',
      icon: Icons.Clock,
      iconClassName: 'bg-[#8f3013]/12 text-[#8f3013]',
      cardClassName: 'border-[#efb18f] bg-[#fff1e6]',
    };
  }

  if (stock.openCount >= 3 || lateSeal) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
      title: '\u5c01\u677f\u8282\u594f',
      value: '\u5206\u6b67\u540e\u56de\u5c01',
      note: '\u76d8\u4e2d\u7ecf\u5386\u5145\u5206\u535a\u5f08\uff0c\u5c3e\u6bb5\u4e00\u81f4\u6027\u91cd\u65b0\u4fee\u590d\u3002',
      icon: Icons.History,
      iconClassName: 'bg-[#7c2d12]/12 text-[#7c2d12]',
      cardClassName: 'border-[#efb18f] bg-[#fff1e6]',
    };
  }

  return { // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    title: '\u5c01\u677f\u8282\u594f',
    value: '\u65e9\u76d8\u62a2\u677f',
    note: '\u60c5\u7eea\u91ca\u653e\u8f83\u5feb\uff0c\u677f\u4e0a\u8d44\u91d1\u627f\u63a5\u6548\u7387\u8f83\u9ad8\u3002',
    icon: Icons.Clock,
    iconClassName: 'bg-[#28546f]/12 text-[#28546f]',
    cardClassName: 'border-[#b9d7df] bg-[#eff9fb]',
  };
}

function getObservationItems(stock: Stock): ObservationItem[] { // 定义 getObservationItems 函数，把当前这段处理逻辑封装成可复用入口。
  const boardLabel = buildBoardLabel(stock.board); // 声明 board Label 变量，保存后续逻辑反复要使用的中间结果。
  const heightText =
    stock.board >= 4
      ? `${boardLabel}\u5df2\u5904\u60c5\u7eea\u9ad8\u4f4d\uff0c\u660e\u65e5\u5148\u770b\u9ad8\u4f4d\u627f\u63a5\u662f\u5426\u7eed\u5f3a\u3002`
      : stock.board >= 2
        ? `${boardLabel}\u5904\u4e8e\u664b\u7ea7\u9636\u6bb5\uff0c\u6838\u5fc3\u662f\u7ade\u4ef7\u5f3a\u5ea6\u548c\u677f\u5757\u8ddf\u968f\u3002`
        : '\u9996\u677f\u66f4\u8981\u770b\u677f\u5757\u6269\u6563\u548c\u65e9\u76d8\u662f\u5426\u6709\u8fde\u7eed\u8d44\u91d1\u8ddf\u8fdb\u3002';

  const rhythmText =
    stock.openCount === 0
      ? '\u5168\u5929\u672a\u5f00\u677f\uff0c\u9700\u9632\u7f29\u91cf\u4e00\u81f4\u540e\u7684\u6ea2\u4ef7\u900f\u652f\u3002'
      : stock.openCount >= 3
        ? `\u76d8\u4e2d ${stock.openCount} \u6b21\u5f00\u677f\uff0c\u8bf4\u660e\u5206\u6b67\u5145\u5206\uff0c\u6b21\u65e5\u66f4\u770b\u5f31\u8f6c\u5f3a\u3002`
        : '\u6709\u8fc7\u56de\u5c01\u8fc7\u7a0b\uff0c\u7ade\u4ef7\u662f\u5426\u80fd\u5ef6\u7eed\u4e3b\u52a8\u6027\u5f88\u5173\u952e\u3002';

  const moneyText =
    stock.turnover >= 20
      ? '\u6362\u624b\u8f83\u9ad8\uff0c\u8d44\u91d1\u8f6e\u52a8\u5145\u5206\uff0c\u8981\u9632\u6b62\u65e9\u76d8\u5151\u73b0\u538b\u529b\u3002'
      : stock.sealMoney >= 200000000
        ? '\u5c01\u5355\u8f83\u539a\uff0c\u53ef\u4ee5\u91cd\u70b9\u89c2\u5bdf\u662f\u5426\u80fd\u7ee7\u7eed\u4fdd\u6301\u5f3a\u4e00\u81f4\u3002'
        : '\u5c01\u5355\u989d\u4e00\u822c\uff0c\u5982\u679c\u660e\u65e5\u7ade\u4ef7\u4e0d\u5f3a\uff0c\u8bf4\u660e\u589e\u91cf\u627f\u63a5\u4ecd\u6709\u7f3a\u53e3\u3002';

  return [ // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    {
      title: '\u9ad8\u5ea6\u89c2\u5bdf',
      text: heightText,
      className: 'border-[#ecd1bd] bg-[#fff6ec]',
    },
    {
      title: '\u627f\u63a5\u89c2\u5bdf',
      text: rhythmText,
      className: 'border-[#d9d8b9] bg-[#faf9ea]',
    },
    {
      title: '\u8d44\u91d1\u89c2\u5bdf',
      text: moneyText,
      className: 'border-[#cfe0df] bg-[#f1f8f8]',
    },
  ];
}

const timelineMarks = [
  { label: '09:25', time: '09:25:00' },
  { label: '10:30', time: '10:30:00' },
  { label: '13:00', time: '13:00:00' },
  { label: '14:30', time: '14:30:00' },
  { label: '15:00', time: '15:00:00' },
];

const StockDetailModal: React.FC<StockDetailModalProps> = ({
  stock,
  onClose,
  resolvedDate,
}) => {
  const navigate = useNavigate(); // 声明 navigate 变量，保存后续逻辑反复要使用的中间结果。
  const { selectedDate, todayStr } = useTimeMachine(); // 声明 { selected Date, today Str } 变量，保存后续逻辑反复要使用的中间结果。
  const [minChartFailed, setMinChartFailed] = useState(false); // 声明 minChartFailed 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [dailyChartFailed, setDailyChartFailed] = useState(false); // 声明 dailyChartFailed 状态，用来驱动当前组件对应的界面数据和交互结果。
  const [isDesktop, setIsDesktop] = useState( // 声明 isDesktop 状态，用来驱动当前组件对应的界面数据和交互结果。
    () => typeof window === 'undefined' || window.innerWidth >= 1024,
  );
  const [mobileSections, setMobileSections] = useState(defaultMobileSections); // 声明 mobileSections 状态，用来驱动当前组件对应的界面数据和交互结果。
  const stockCode = stock?.code || ''; // 声明 stock Code 变量，保存后续逻辑反复要使用的中间结果。
  const marketSectionRef = useRef<HTMLDivElement | null>(null); // 保存 marketSectionRef 引用，让组件在多次渲染之间复用同一份可变对象。
  const chartsSectionRef = useRef<HTMLDivElement | null>(null); // 保存 chartsSectionRef 引用，让组件在多次渲染之间复用同一份可变对象。
  const themeSectionRef = useRef<HTMLDivElement | null>(null); // 保存 themeSectionRef 引用，让组件在多次渲染之间复用同一份可变对象。
  const diagnosisSectionRef = useRef<HTMLDivElement | null>(null); // 保存 diagnosisSectionRef 引用，让组件在多次渲染之间复用同一份可变对象。
  const contextSectionRef = useRef<HTMLDivElement | null>(null); // 保存 contextSectionRef 引用，让组件在多次渲染之间复用同一份可变对象。
  const chartDate =
    resolvedDate || (selectedDate === 'today' ? todayStr || formatLocalDate() : selectedDate);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    setMinChartFailed(false); // 更新 Min Chart Failed 对应的组件状态，驱动界面内容或交互反馈同步变化。
    setDailyChartFailed(false); // 更新 Daily Chart Failed 对应的组件状态，驱动界面内容或交互反馈同步变化。
  }, [stockCode, chartDate]);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    setMobileSections(defaultMobileSections); // 更新 Mobile Sections 对应的组件状态，驱动界面内容或交互反馈同步变化。
  }, [stockCode, chartDate]);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    const updateViewport = () => { // 定义 updateViewport 这段可复用处理逻辑，集中处理当前组件的业务行为。
      setIsDesktop(window.innerWidth >= 1024); // 更新 Is Desktop 对应的组件状态，驱动界面内容或交互反馈同步变化。
    };

    updateViewport();
    window.addEventListener('resize', updateViewport); // 绑定浏览器事件监听，让组件可以响应外部交互或环境变化。
    return () => {
      window.removeEventListener('resize', updateViewport); // 移除前面绑定的浏览器事件监听，避免组件卸载后残留副作用。
    };
  }, []);

  useEffect(() => { // 声明副作用逻辑，在依赖变化时拉取数据、绑定事件或同步外部状态。
    if (!stock) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return undefined; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }

    const originalOverflow = document.body.style.overflow; // 声明 original Overflow 变量，保存后续逻辑反复要使用的中间结果。
    document.body.style.overflow = 'hidden';
    const handleKeyDown = (event: KeyboardEvent) => { // 定义 handleKeyDown 这段可复用处理逻辑，集中处理当前组件的业务行为。
      if (event.key === 'Escape') { // 判断当前条件是否成立，再决定是否进入后续处理分支。
        onClose();
      }
    };

    window.addEventListener('keydown', handleKeyDown); // 绑定浏览器事件监听，让组件可以响应外部交互或环境变化。
    return () => {
      document.body.style.overflow = originalOverflow;
      window.removeEventListener('keydown', handleKeyDown); // 移除前面绑定的浏览器事件监听，避免组件卸载后残留副作用。
    };
  }, [stock, onClose]);

  const minChartUrl = useMemo( // 缓存 minChartUrl 这份派生结果，避免每次渲染都重复执行相同计算。
    () => (stockCode ? buildStockChartUrl(stockCode, chartDate, 'min') : ''),
    [stockCode, chartDate],
  );
  const dailyChartUrl = useMemo( // 缓存 dailyChartUrl 这份派生结果，避免每次渲染都重复执行相同计算。
    () => (stockCode ? buildStockChartUrl(stockCode, chartDate, 'daily') : ''),
    [stockCode, chartDate],
  );
  const chartFallback = `https://placehold.co/1200x720/efe3cf/8b6b4d?text=${encodeURIComponent(
    `${chartDate} \u6682\u65e0\u56fe\u50cf\u5feb\u7167`,
  )}`;

  if (!stock) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
    return null; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
  }

  const limitType = classifyLimitType(stock); // 声明 limit Type 变量，保存后续逻辑反复要使用的中间结果。
  const boardLabel = buildBoardLabel(stock.board); // 声明 board Label 变量，保存后续逻辑反复要使用的中间结果。
  const sealProfile = getSealProfile(stock); // 声明 seal Profile 变量，保存后续逻辑反复要使用的中间结果。
  const turnoverProfile = getTurnoverProfile(stock); // 声明 turnover Profile 变量，保存后续逻辑反复要使用的中间结果。
  const capProfile = getCapProfile(stock); // 声明 cap Profile 变量，保存后续逻辑反复要使用的中间结果。
  const rhythmProfile = getRhythmProfile(stock); // 声明 rhythm Profile 变量，保存后续逻辑反复要使用的中间结果。
  const profileCards = [sealProfile, turnoverProfile, capProfile, rhythmProfile]; // 声明 profile Cards 变量，保存后续逻辑反复要使用的中间结果。
  const observationItems = getObservationItems(stock); // 声明 observation Items 变量，保存后续逻辑反复要使用的中间结果。
  const firstSealRatio = getSessionRatio(stock.firstTime); // 声明 first Seal Ratio 变量，保存后续逻辑反复要使用的中间结果。
  const finalSealRatio = getSessionRatio(stock.sealTime); // 声明 final Seal Ratio 变量，保存后续逻辑反复要使用的中间结果。
  const sealDurationLabel = getSealDurationLabel(stock); // 声明 seal Duration Label 变量，保存后续逻辑反复要使用的中间结果。
  const summaryLine = `${boardLabel} / ${sealProfile.value} / ${turnoverProfile.value} / ${capProfile.value}`; // 声明 summary Line 变量，保存后续逻辑反复要使用的中间结果。
  const reasonText = stock.reason?.trim() || '\u6682\u65e0\u6da8\u505c\u903b\u8f91\u8bf4\u660e'; // 声明 reason Text 变量，保存后续逻辑反复要使用的中间结果。
  const analysisHeadline = reasonText; // 声明 analysis Headline 变量，保存后续逻辑反复要使用的中间结果。
  const analysisContent = reasonText; // 声明 analysis Content 变量，保存后续逻辑反复要使用的中间结果。
  const normalizedAnalysisHeadline = analysisHeadline.replace(/\s+/g, ' ').trim(); // 声明 normalized Analysis Headline 变量，保存后续逻辑反复要使用的中间结果。
  const displayAnalysisContent = normalizeAnalysisText(analysisContent); // 声明 display Analysis Content 变量，保存后续逻辑反复要使用的中间结果。
  const normalizedAnalysisContent = displayAnalysisContent.replace(/\s+/g, ' ').trim(); // 声明 normalized Analysis Content 变量，保存后续逻辑反复要使用的中间结果。
  const showAnalysisHeadline =
    Boolean(normalizedAnalysisHeadline) &&
    normalizedAnalysisHeadline !== normalizedAnalysisContent;
  const analysisSourceLabel = '\u6253\u677f\u5ba2\u4e2a\u80a1\u89e3\u6790'; // 声明 analysis Source Label 变量，保存后续逻辑反复要使用的中间结果。
  const dabankeSourceUrl = `https://dabanke.com/gupiao-${normalizeStockCode(stock.code)}.html`; // 声明 dabanke Source Url 变量，保存后续逻辑反复要使用的中间结果。
  const conceptPreview = stock.concepts.slice(0, 6); // 声明 concept Preview 变量，保存后续逻辑反复要使用的中间结果。
  const heroMetrics = [
    {
      label: '\u6700\u65b0\u4ef7',
      value: stock.price,
      note: `+${stock.limitPct.toFixed(2)}%`,
      valueClassName: 'font-mono text-[26px] text-[#b42318] sm:text-[34px]',
      noteClassName: 'text-[#b42318]',
    },
    {
      label: '\u8fde\u677f\u4f4d\u9636',
      value: boardLabel,
      note: limitType.label,
      valueClassName: 'text-[22px] text-[#2f2318] sm:text-[28px]',
      noteClassName: 'text-[#7a5838]',
    },
    {
      label: '\u6362\u624b\u7387',
      value: `${stock.turnover.toFixed(2)}%`,
      note: turnoverProfile.value,
      valueClassName: 'font-mono text-[22px] text-[#0f766e] sm:text-[28px]',
      noteClassName: 'text-[#0f766e]',
    },
    {
      label: '\u5c01\u677f\u989d',
      value: formatMoney(stock.sealMoney),
      note: stock.openCount === 0 ? '\u5168\u5929\u672a\u5f00\u677f' : `${stock.openCount} \u6b21\u5f00\u677f`,
      valueClassName: 'font-mono text-[22px] text-[#8f3013] sm:text-[28px]',
      noteClassName: 'text-[#8f3013]',
    },
  ];
  const detailMetrics = [
    { label: '\u6210\u4ea4\u989d', value: formatMoney(stock.amount), note: '\u5168\u5929\u6210\u4ea4' },
    { label: '\u6d41\u901a\u5e02\u503c', value: formatMoney(stock.floatVal), note: capProfile.value },
    { label: '\u603b\u5e02\u503c', value: formatMoney(stock.totalVal), note: '\u4f53\u91cf\u53c2\u8003' },
    { label: '\u9996\u5c01\u65f6\u95f4', value: stock.firstTime, note: sealDurationLabel },
    { label: '\u6700\u7ec8\u5c01\u677f', value: stock.sealTime, note: rhythmProfile.value },
    {
      label: '\u70b8\u677f\u6b21\u6570',
      value: String(stock.openCount),
      note: stock.openCount === 0 ? '\u7a33\u5b9a\u4e00\u81f4' : '\u6709\u5206\u6b67\u56de\u5c01',
    },
  ];
  const handleOpenDragonBoard = () => { // 定义 handleOpenDragonBoard 这段可复用处理逻辑，集中处理当前组件的业务行为。
    onClose();
    navigate(`/dragon?code=${stock.code}`);
  };
  const toggleMobileSection = (key: keyof typeof defaultMobileSections) => { // 定义 toggleMobileSection 这段可复用处理逻辑，集中处理当前组件的业务行为。
    if (isDesktop) { // 判断当前条件是否成立，再决定是否进入后续处理分支。
      return; // 在当前条件下提前结束这段逻辑，避免继续执行后续流程。
    }
    setMobileSections((current) => ({ // 更新 Mobile Sections 对应的组件状态，驱动界面内容或交互反馈同步变化。
      ...current,
      [key]: !current[key],
    }));
  };
  const showChartsSection = isDesktop || mobileSections.charts; // 声明 show Charts Section 变量，保存后续逻辑反复要使用的中间结果。
  const showAnalysisSection = isDesktop || mobileSections.analysis; // 声明 show Analysis Section 变量，保存后续逻辑反复要使用的中间结果。
  const showContextSection = isDesktop || mobileSections.context; // 声明 show Context Section 变量，保存后续逻辑反复要使用的中间结果。
  const sectionRefs: Record<string, React.RefObject<HTMLDivElement | null>> = {
    market: marketSectionRef,
    charts: chartsSectionRef,
    theme: themeSectionRef,
    diagnosis: diagnosisSectionRef,
    context: contextSectionRef,
  };
  const handleJumpToSection = (key: string) => { // 定义 handleJumpToSection 这段可复用处理逻辑，集中处理当前组件的业务行为。
    sectionRefs[key]?.current?.scrollIntoView({
      behavior: 'smooth',
      block: 'start',
    });
  };

  return (
    <div
      className="fixed inset-0 z-50 bg-[#120d08]/64 px-3 py-3 backdrop-blur-md sm:px-5 sm:py-5"
      onClick={onClose}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label={`${stock.name} \u4e2a\u80a1\u8be6\u60c5`}
        className="mx-auto flex h-full max-h-[94vh] w-full max-w-[1520px] flex-col overflow-hidden rounded-[30px] border border-[#d6c3a7] bg-[#f3e7d2] shadow-[0_40px_140px_rgba(0,0,0,0.35)] animate-fade-in-up"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="min-h-0 flex-1 overflow-y-auto bg-[linear-gradient(180deg,#f8efe1_0%,#f2e6d4_34%,#f2e6d4_100%)]">
          <div className="border-b border-[#ddceb9] bg-[linear-gradient(180deg,#fffdf8_0%,#f7ecdc_100%)] px-4 py-4 sm:px-6">
            <div className="flex items-start justify-between gap-4">
              <div className="min-w-0 flex-1 space-y-4">
                <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_minmax(420px,0.95fr)]">
                  <div className="order-2 rounded-[24px] border border-[#e0d1bb] bg-[#fffaf2] px-4 py-4 sm:px-5 sm:py-5 xl:order-1">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2 text-[11px] font-medium text-[#8d7458]">
                        <span className="rounded-full border border-[#ead9bf] bg-[#f7ecda] px-3 py-1 tracking-[0.16em]">
                          {'\u6da8\u505c\u4f5c\u6218\u5361'}
                        </span>
                        <span className="rounded-full border border-[#ead9bf] bg-[#f7ecda] px-3 py-1">
                          {`\u590d\u76d8\u65e5\u671f ${chartDate}`}
                        </span>
                        <span className="rounded-full border border-[#ead9bf] bg-[#fff3e8] px-3 py-1 text-[#a94f24]">
                          {limitType.label}
                        </span>
                      </div>

                      <div className="mt-4 flex flex-wrap items-center gap-3">
                        <h2 className="text-[30px] font-semibold tracking-[0.04em] text-[#2f2318] sm:text-[38px]">
                          {stock.name}
                        </h2>
                        <span className="rounded-full border border-[#d9c7ac] bg-[#f8efdf] px-3 py-1 font-mono text-[13px] text-[#7a5838]">
                          {stock.code}
                        </span>
                      </div>

                      <div className="mt-4 flex flex-wrap gap-2">
                        {conceptPreview.map((concept) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                          <span
                            key={concept}
                            className="rounded-full border border-[#ead9bf] bg-[#f8efdf] px-3 py-1 text-[11px] text-[#6a523d]"
                          >
                            {concept}
                          </span>
                        ))}
                        {stock.concepts.length > conceptPreview.length && (
                          <span className="rounded-full border border-[#ead9bf] bg-[#f8efdf] px-3 py-1 text-[11px] text-[#6a523d]">
                            {`+${stock.concepts.length - conceptPreview.length} \u4e2a\u6982\u5ff5`}
                          </span>
                        )}
                      </div>

                      <div className="mt-5 rounded-[22px] border border-[#ead9bf] bg-[#f8efdf] px-4 py-4">
                        <div className="text-[11px] font-medium tracking-[0.18em] text-[#a38363]">
                          {'\u4ea4\u6613\u6846\u67b6'}
                        </div>
                        <div className="mt-2 text-[18px] font-semibold leading-snug text-[#2f2318] sm:text-[22px]">
                          {summaryLine}
                        </div>
                        <div className="mt-3 flex flex-wrap items-center gap-2 text-[12px] text-[#6d5844]">
                          <span className="rounded-full border border-[#dfcaa9] bg-[#fff7ea] px-3 py-1 font-medium text-[#8f3013]">
                            {stock.boardHint || boardLabel}
                          </span>
                          <span>{`\u9996\u5c01 ${stock.firstTime}`}</span>
                          <span>{`\u5c01\u677f ${stock.sealTime}`}</span>
                          <span>{`\u70b8\u677f ${stock.openCount} \u6b21`}</span>
                        </div>
                      </div>
                    </div>
                  </div>

                  <div className="order-1 rounded-[24px] border border-[#d7b88f] bg-[linear-gradient(180deg,#fff4e6_0%,#f8ecdc_100%)] px-4 py-4 shadow-[0_18px_40px_rgba(143,48,19,0.08)] sm:px-5 sm:py-5 xl:order-2">
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="rounded-full border border-[#e5c59c] bg-[#fff8ee] px-3 py-1 text-[11px] font-semibold text-[#8f3013]">
                            {analysisSourceLabel}
                          </span>
                          {stock.boardHint ? (
                            <span className="rounded-full border border-[#e0cfb8] bg-[#fffdf8] px-3 py-1 text-[11px] text-[#7a5838]">
                              {stock.boardHint}
                            </span>
                          ) : null}
                        </div>
                        <div className="mt-3 text-[11px] font-medium tracking-[0.18em] text-[#a38363]">
                          {'\u4e2a\u80a1\u89e3\u6790'}
                        </div>
                      </div>
                      {dabankeSourceUrl ? (
                        <a
                          href={dabankeSourceUrl}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 rounded-full border border-[#d9c7ac] bg-[#fffaf2] px-3 py-1 text-[11px] font-medium text-[#7a5838] transition-colors hover:border-[#8e2a1b] hover:text-[#8e2a1b]"
                        >
                          {'\u539f\u6587'}
                          <Icons.ArrowUpRight size={12} />
                        </a>
                      ) : null}
                    </div>

                    {showAnalysisHeadline ? (
                      <div className="mt-4 text-[20px] font-semibold leading-snug text-[#2f2318] sm:text-[24px]">
                        {analysisHeadline}
                      </div>
                    ) : null}

                    <div
                      className={`min-w-0 rounded-[20px] border border-[#ead9bf] bg-[#fffaf2] px-4 py-4 ${
                        showAnalysisHeadline ? 'mt-4' : 'mt-0'
                      }`}
                    >
                      <div className="min-w-0 whitespace-pre-wrap break-words text-[13px] leading-6 text-[#4d3a2a] [overflow-wrap:anywhere] sm:text-[14px] sm:leading-7">
                        {displayAnalysisContent}
                      </div>
                    </div>

                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3 xl:grid-cols-3 2xl:grid-cols-6">
                  {detailMetrics.map((metric) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                    <div key={metric.label} className="rounded-[20px] border border-[#e0d1bb] bg-[#fffaf2] px-4 py-3">
                      <div className="text-[11px] text-[#8d7458]">{metric.label}</div>
                      <div className="mt-2 text-[20px] font-semibold leading-none text-[#2f2318] sm:text-[24px]">
                        {metric.value}
                      </div>
                      <div className="mt-2 text-[12px] text-[#6d5844]">{metric.note}</div>
                    </div>
                  ))}
                </div>

                <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
                  {heroMetrics.map((metric) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                    <div
                      key={metric.label}
                      className="rounded-[22px] border border-[#e0d1bb] bg-[#fffaf2] px-4 py-4"
                    >
                      <div className="text-[11px] text-[#8d7458]">{metric.label}</div>
                      <div className={`mt-2 leading-none ${metric.valueClassName}`}>{metric.value}</div>
                      <div className={`mt-2 text-[12px] ${metric.noteClassName}`}>{metric.note}</div>
                    </div>
                  ))}
                </div>

                <div className="hidden items-center gap-2 rounded-[18px] border border-[#e0d1bb] bg-[#fffaf2] px-4 py-3 lg:flex">
                  <span className="text-[11px] font-medium tracking-[0.18em] text-[#a38363]">
                    快速跳转
                  </span>
                  <div className="flex flex-wrap gap-2">
                    {desktopNavItems.map((item) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                      <button
                        key={item.key}
                        type="button"
                        onClick={() => handleJumpToSection(item.key)}
                        className="rounded-full border border-[#d9c7ac] bg-[#f8efdf] px-3 py-1 text-[11px] text-[#7a5838] transition-colors hover:border-[#8e2a1b] hover:text-[#8e2a1b]"
                      >
                        {item.label}
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              <button
                onClick={onClose}
                className="rounded-full border border-[#d9c7ac] bg-[#fffaf2] p-2.5 text-[#7a5838] transition-colors hover:bg-[#f6ead5] hover:text-[#2f2318]"
                aria-label={'\u5173\u95ed\u5f39\u7a97'}
              >
                <Icons.X size={18} />
              </button>
            </div>
          </div>

          <div className="p-4 sm:p-5">
            <div className="space-y-4">
              <div ref={marketSectionRef} className="grid gap-4 xl:grid-cols-2">
                <div className={`${surfaceClassName} p-4`}>
                  <div className="flex items-center gap-2">
                    <span className="inline-flex rounded-full bg-[#f6ead5] p-2 text-[#8f3013]">
                      <Icons.Zap size={16} />
                    </span>
                    <div>
                      <div className="text-[11px] font-medium tracking-[0.18em] text-[#a38363]">
                        {'\u76d8\u53e3\u753b\u50cf'}
                      </div>
                      <div className="mt-1 text-sm font-semibold text-[#2f2318]">
                        {'\u4ea4\u6613\u7ed3\u6784\u62c6\u89e3'}
                      </div>
                    </div>
                  </div>

                  <div className="mt-4 grid gap-3 sm:grid-cols-2">
                    {profileCards.map((item) => { // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                      const Icon = item.icon; // 声明 Icon 变量，保存后续逻辑反复要使用的中间结果。
                      return (
                        <div
                          key={item.title}
                          className={`rounded-[20px] border px-4 py-4 ${item.cardClassName}`}
                        >
                          <div className="flex items-start gap-3">
                            <span className={`rounded-2xl p-2 ${item.iconClassName}`}>
                              <Icon size={16} />
                            </span>
                            <div className="min-w-0">
                              <div className="text-[11px] text-[#8d7458]">{item.title}</div>
                              <div className="mt-1 text-base font-semibold text-[#2f2318]">
                                {item.value}
                              </div>
                              <div className="mt-2 text-[12px] leading-5 text-[#5b4736]">
                                {item.note}
                              </div>
                            </div>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>

                <div className={`${surfaceClassName} p-4`}>
                  <div className="flex items-center gap-2">
                    <span className="inline-flex rounded-full bg-[#f6ead5] p-2 text-[#8f3013]">
                      <Icons.Sparkles size={16} />
                    </span>
                    <div>
                      <div className="text-[11px] font-medium tracking-[0.18em] text-[#a38363]">
                        {'\u660e\u65e5\u89c2\u5bdf'}
                      </div>
                      <div className="mt-1 text-sm font-semibold text-[#2f2318]">
                        {'\u590d\u76d8\u540e\u7684\u5173\u952e\u68c0\u67e5\u70b9'}
                      </div>
                    </div>
                  </div>

                  <div className="mt-4 grid gap-3 sm:grid-cols-2">
                    {observationItems.map((item) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                      <div
                        key={item.title}
                        className={`rounded-[18px] border px-4 py-3 ${item.className}`}
                      >
                        <div className="text-[11px] font-medium text-[#8d7458]">{item.title}</div>
                        <div className="mt-1 text-[13px] leading-6 text-[#4d3a2a]">{item.text}</div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_420px]">
                <div className="space-y-4">
                  <div ref={chartsSectionRef} />
                  <MobileSectionToggle
                    open={mobileSections.charts}
                    title={'\u884c\u60c5\u56fe\u8868'}
                    subtitle={'\u5206\u65f6\u3001\u65e5\u7ebf\u4e0e\u56de\u5c01\u8282\u594f'}
                    badge={chartDate}
                    icon={Icons.BarChart3}
                    onClick={() => toggleMobileSection('charts')}
                  />
                  {showChartsSection ? (
                    <div className="grid gap-4 2xl:grid-cols-2">
                      <div className={`${surfaceClassName} overflow-hidden`}>
                        <div className="flex items-start justify-between gap-3 border-b border-[#ead9bf] px-4 py-4">
                          <div>
                            <div className="text-[11px] font-medium tracking-[0.18em] text-[#a38363]">
                              {'\u5206\u65f6\u8d70\u52bf'}
                            </div>
                            <div className="mt-1 text-sm font-semibold text-[#2f2318]">
                              {'\u76d8\u4e2d\u8282\u594f\u4e0e\u56de\u5c01\u8d28\u91cf'}
                            </div>
                          </div>
                          <span className="rounded-full bg-[#f6ead5] px-3 py-1 text-[11px] text-[#7a5838]">
                            {chartDate}
                          </span>
                        </div>
                        <div className="bg-[radial-gradient(circle_at_top,rgba(255,255,255,0.72),transparent_48%),#f8efdf] p-3">
                          <img
                            src={minChartFailed ? chartFallback : minChartUrl}
                            className="h-[260px] w-full rounded-[18px] object-contain sm:h-[390px]"
                            alt={`${stock.name} \u5206\u65f6\u56fe`}
                            referrerPolicy="no-referrer"
                            onError={(event) => {
                              const target = event.target as HTMLImageElement; // 声明 target 变量，保存后续逻辑反复要使用的中间结果。
                              target.onerror = null;
                              setMinChartFailed(true); // 更新 Min Chart Failed 对应的组件状态，驱动界面内容或交互反馈同步变化。
                              target.src = chartFallback;
                            }}
                          />
                        </div>
                      </div>

                      <div className={`${surfaceClassName} overflow-hidden`}>
                        <div className="flex items-start justify-between gap-3 border-b border-[#ead9bf] px-4 py-4">
                          <div>
                            <div className="text-[11px] font-medium tracking-[0.18em] text-[#a38363]">
                              {'\u65e5\u7ebf\u7ed3\u6784'}
                            </div>
                            <div className="mt-1 text-sm font-semibold text-[#2f2318]">
                              {'\u8d8b\u52bf\u3001\u5747\u7ebf\u4e0e\u91cf\u80fd\u4f4d\u7f6e'}
                            </div>
                          </div>
                          <span className="rounded-full bg-[#f6ead5] px-3 py-1 text-[11px] text-[#7a5838]">
                            {chartDate}
                          </span>
                        </div>
                        <div className="bg-[radial-gradient(circle_at_top,rgba(255,255,255,0.72),transparent_48%),#f8efdf] p-3">
                          <img
                            src={dailyChartFailed ? chartFallback : dailyChartUrl}
                            className="h-[260px] w-full rounded-[18px] object-contain sm:h-[390px]"
                            alt={`${stock.name} \u65e5\u7ebf\u56fe`}
                            referrerPolicy="no-referrer"
                            onError={(event) => {
                              const target = event.target as HTMLImageElement; // 声明 target 变量，保存后续逻辑反复要使用的中间结果。
                              target.onerror = null;
                              setDailyChartFailed(true); // 更新 Daily Chart Failed 对应的组件状态，驱动界面内容或交互反馈同步变化。
                              target.src = chartFallback;
                            }}
                          />
                        </div>
                      </div>
                    </div>
                  ) : null}

                  <MobileSectionToggle
                    open={mobileSections.analysis}
                    title={'\u7cfb\u7edf\u5206\u6790'}
                    subtitle={'\u9898\u6750\u5f52\u56e0\u4e0e AI \u8bca\u65ad'}
                    icon={Icons.Layers}
                    onClick={() => toggleMobileSection('analysis')}
                  />
                  {showAnalysisSection ? (
                    <div className="space-y-4">
                      <div ref={themeSectionRef}>
                        <StockThemeAnalysisCard stock={stock} date={chartDate} />
                      </div>
                      <div ref={diagnosisSectionRef}>
                        <StockDiagnosisCard stock={stock} date={chartDate} />
                      </div>
                    </div>
                  ) : null}
                </div>

                <div
                  ref={contextSectionRef}
                  className="grid gap-4 md:grid-cols-2 xl:sticky xl:top-4 xl:self-start"
                >
                  <MobileSectionToggle
                    open={mobileSections.context}
                    title={'\u8f85\u52a9\u89c6\u56fe'}
                    subtitle={'\u6982\u5ff5\u3001\u65f6\u95f4\u8f74\u4e0e\u5e2d\u4f4d\u89c2\u5bdf'}
                    icon={Icons.Clock}
                    onClick={() => toggleMobileSection('context')}
                  />
                  {showContextSection ? (
                    <>
                      <div className={`${surfaceClassName} p-4 md:col-span-2`}>
                        <div className="flex items-center justify-between gap-3">
                          <div>
                            <div className="text-[11px] font-medium tracking-[0.18em] text-[#a38363]">
                              {'\u6838\u5fc3\u6982\u5ff5'}
                            </div>
                            <div className="mt-1 text-sm font-semibold text-[#2f2318]">
                              {`\u5171 ${stock.concepts.length} \u4e2a\u5173\u8054\u6807\u7b7e`}
                            </div>
                          </div>
                          <span className="rounded-full bg-[#f6ead5] px-3 py-1 text-[11px] text-[#7a5838]">
                            {limitType.label}
                          </span>
                        </div>

                        <div className="mt-4 flex flex-wrap gap-2">
                          {stock.concepts.map((concept) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                            <span
                              key={concept}
                              className="rounded-full border border-[#ead9bf] bg-[#f8efdf] px-3 py-1 text-[11px] text-[#6a523d]"
                            >
                              {concept}
                            </span>
                          ))}
                        </div>
                      </div>

                      <div className={`${surfaceClassName} p-4 md:col-span-2`}>
                        <div className="flex items-center justify-between gap-3">
                          <div>
                            <div className="text-[11px] font-medium tracking-[0.18em] text-[#a38363]">
                              {'\u5c01\u677f\u65f6\u95f4\u8f74'}
                            </div>
                            <div className="mt-1 text-sm font-semibold text-[#2f2318]">
                              {sealDurationLabel}
                            </div>
                          </div>
                          <span className="rounded-full bg-[#f6ead5] px-3 py-1 text-[11px] text-[#7a5838]">
                            {`\u9996\u5c01 ${stock.firstTime} / \u5c01\u677f ${stock.sealTime}`}
                          </span>
                        </div>

                        <div className="mt-4 rounded-[20px] border border-[#ead9bf] bg-[#fffaf2] px-4 py-4 sm:mt-5 sm:px-4 sm:py-5">
                          <div className="relative h-8">
                            <div className="absolute left-0 right-0 top-4 h-1 rounded-full bg-[#ead8bd]" />
                            {timelineMarks.map((item) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                              <div
                                key={item.label}
                                className="absolute top-[9px] h-3 w-px bg-[#cfb896]"
                                style={{ left: `${(getSessionRatio(item.time) * 100).toFixed(1)}%` }}
                              />
                            ))}
                            <div
                              className="absolute top-4 h-1 rounded-full bg-[linear-gradient(90deg,#d9a36e_0%,#8f3013_100%)]"
                              style={{
                                left: `${(firstSealRatio * 100).toFixed(1)}%`,
                                width: `${Math.max(0, finalSealRatio - firstSealRatio) * 100}%`,
                                transform: 'translateY(-50%)',
                              }}
                            />
                            <div
                              className="absolute top-4 h-4 w-4 -translate-y-1/2 rounded-full border-[3px] border-[#fffaf2] bg-[#b45309] shadow-[0_0_0_3px_rgba(180,83,9,0.18)]"
                              style={{ left: `calc(${(firstSealRatio * 100).toFixed(1)}% - 8px)` }}
                            />
                            <div
                              className="absolute top-4 h-5 w-5 -translate-y-1/2 rounded-full border-[3px] border-[#fffaf2] bg-[#8f3013] shadow-[0_0_0_4px_rgba(143,48,19,0.18)]"
                              style={{ left: `calc(${(finalSealRatio * 100).toFixed(1)}% - 10px)` }}
                            />
                          </div>

                          <div className="mt-2 flex justify-between text-[10px] text-[#8d7458]">
                            {timelineMarks.map((item) => ( // 遍历当前集合并把原始数据转换成界面或业务需要的新结构。
                              <span key={item.label}>{item.label}</span>
                            ))}
                          </div>

                          <div className="mt-4 grid gap-3 sm:grid-cols-3">
                            <div className="rounded-2xl bg-[#f8efdf] px-4 py-3">
                              <div className="text-[11px] text-[#8d7458]">{'\u9996\u5c01\u65f6\u95f4'}</div>
                              <div className="mt-1 font-mono text-lg font-semibold text-[#2f2318]">
                                {stock.firstTime}
                              </div>
                            </div>
                            <div className="rounded-2xl bg-[#f8efdf] px-4 py-3">
                              <div className="text-[11px] text-[#8d7458]">{'\u70b8\u677f\u6b21\u6570'}</div>
                              <div className="mt-1 font-mono text-lg font-semibold text-[#2f2318]">
                                {stock.openCount}
                              </div>
                            </div>
                            <div className="rounded-2xl bg-[#f8efdf] px-4 py-3">
                              <div className="text-[11px] text-[#8d7458]">{'\u6700\u7ec8\u5c01\u677f'}</div>
                              <div className="mt-1 font-mono text-lg font-semibold text-[#2f2318]">
                                {stock.sealTime}
                              </div>
                            </div>
                          </div>
                        </div>
                      </div>

                      <button
                        onClick={handleOpenDragonBoard}
                        className="group flex w-full items-center justify-between rounded-[24px] border border-[#d9c7ac] bg-[linear-gradient(135deg,#fff5e8_0%,#f6ead8_100%)] px-5 py-4 text-left shadow-[0_16px_40px_rgba(56,35,20,0.08)] transition-transform transition-shadow hover:-translate-y-0.5 hover:shadow-[0_20px_44px_rgba(56,35,20,0.14)] md:col-span-2"
                      >
                        <div>
                          <div className="text-[11px] font-medium tracking-[0.18em] text-[#a38363]">
                            {'\u5e2d\u4f4d\u89c2\u5bdf'}
                          </div>
                          <div className="mt-1 text-base font-semibold text-[#2f2318]">
                            {'\u67e5\u770b\u9f99\u864e\u699c\u8d44\u91d1\u7ed3\u6784'}
                          </div>
                          <div className="mt-2 text-[13px] text-[#5b4736]">
                            {'\u8fde\u63a5\u8fd9\u53ea\u80a1\u7684\u4e0a\u699c\u5e2d\u4f4d\u3001\u539f\u56e0\u548c\u5386\u53f2\u8868\u73b0\u3002'}
                          </div>
                        </div>
                        <span className="rounded-full bg-[#8f3013] p-3 text-white transition-transform group-hover:translate-x-0.5">
                          <Icons.ArrowUpRight size={18} />
                        </span>
                      </button>
                    </>
                  ) : null}
                </div>
            </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default StockDetailModal;
