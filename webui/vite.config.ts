import path from "path"
import react from "@vitejs/plugin-react"
import { defineConfig } from "vite"
import { inspectAttr } from 'kimi-plugin-inspect-react'

// https://vite.dev/config/
export default defineConfig({
  base: './',
  plugins: [inspectAttr(), react()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          // 将 React 相关库单独打包
          'react-vendor': ['react', 'react-dom'],
          // 将 UI 组件库单独打包
          'ui-vendor': [
            '@radix-ui/react-dialog',
            '@radix-ui/react-scroll-area',
            '@radix-ui/react-select',
            '@radix-ui/react-separator',
          ],
          // 将工具库单独打包
          'utils-vendor': ['date-fns', 'react-markdown', 'crypto-js'],
          // 将图标库单独打包
          'icons-vendor': ['lucide-react'],
        },
      },
    },
    // 提高 chunk 大小警告限制到 1000KB
    chunkSizeWarningLimit: 1000,
  },
});
