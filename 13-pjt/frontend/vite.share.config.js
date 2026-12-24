// 발표용 임시 공개 주소 전용. 빌드한 화면만 보여 주므로 소스 코드는 공개되지 않습니다. (share.py가 사용)
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  build: { outDir: 'node_modules/.share', emptyOutDir: true },
  preview: {
    host: '127.0.0.1',
    port: 4180,
    strictPort: true,
    allowedHosts: ['.trycloudflare.com'],
    proxy: { '/api': { target: 'http://127.0.0.1:8100', changeOrigin: true } },
  },
})
