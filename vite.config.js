/*
 * 文件说明：Vite 构建配置文件。
 * 作用：配置前端开发服务器、React 插件和生产构建相关选项。
 */

import { defineConfig, loadEnv } from 'vite' // 导入 vite，让本文件能调用对应的函数、类型或组件。
import react from '@vitejs/plugin-react' // 导入 @vitejs/plugin-react，让本文件能调用对应的函数、类型或组件。

export default defineConfig(({ mode }) => { // 调用这行代码对应的处理能力，推进当前业务流程。
  const env = loadEnv(mode, process.cwd(), '')  // 定义 env，保存当前模块需要的配置、数据或中间结果。
  const apiProxyTarget =  // 定义 apiProxyTarget，保存当前模块需要的配置、数据或中间结果。
    env.VITE_API_PROXY_TARGET || // 执行当前语句，完成该位置对应的数据处理或流程控制。
    env.VITE_API_BASE || // 执行当前语句，完成该位置对应的数据处理或流程控制。
    'http://127.0.0.1:8000' // 执行当前语句，完成该位置对应的数据处理或流程控制。

  return {  // 返回当前函数的处理结果或页面要渲染的结构。
    plugins: [react()], // 调用这行代码对应的处理能力，推进当前业务流程。
    server: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
      proxy: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
        '/api': { // 执行当前语句，完成该位置对应的数据处理或流程控制。
          target: apiProxyTarget, // 执行当前语句，完成该位置对应的数据处理或流程控制。
          changeOrigin: true, // 执行当前语句，完成该位置对应的数据处理或流程控制。
        }
      }
    },
    build: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
      chunkSizeWarningLimit: 650, // 执行当前语句，完成该位置对应的数据处理或流程控制。
      rollupOptions: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
        output: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
          manualChunks: { // 执行当前语句，完成该位置对应的数据处理或流程控制。
            'vendor-react': ['react', 'react-dom', 'react-router-dom'], // 执行当前语句，完成该位置对应的数据处理或流程控制。
          },
        },
      },
    },
  }
})
