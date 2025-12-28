import { defineConfig } from 'vite';
import path from 'path';

export default defineConfig({
  root: 'templates',
  base: './',
  build: {
    outDir: '../static/dist',
    assetsDir: 'assets',
    rollupOptions: {
      input: {
        main: path.resolve(__dirname, 'templates/index.html')
      }
    }
  },
  server: {
    port: 3000
  }
});
