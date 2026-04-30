/*
 * 文件说明：React 前端启动入口。
 * 作用：将 App 挂载到 DOM 根节点，并加载全局样式与路由上下文。
 */

import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import './index.css';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
