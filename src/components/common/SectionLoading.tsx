/*
 * 文件说明：局部加载态组件。
 * 作用：服务于通用界面模块，封装该区域的展示结构、交互状态和数据呈现逻辑。
 */

import React from 'react'; // 引入 React 核心能力，供组件声明状态、副作用和渲染逻辑使用。

interface SectionLoadingProps {
  label?: string;
  className?: string;
}

const SectionLoading: React.FC<SectionLoadingProps> = ({
  label = '加载中...',
  className = '',
}) => {
  return (
    <div
      className={`flex min-h-[120px] h-full w-full items-center justify-center text-xs text-gray-500 ${className}`}
    >
      {label}
    </div>
  );
};

export default SectionLoading;
