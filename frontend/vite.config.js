import { defineConfig } from 'vite';

export default defineConfig({
  server: {
    proxy: {
      "/api": "http://localhost:8000",
      "/uploads": "http://localhost:8000",
    },
  },
  build: {
    rollupOptions: {
      input: {
        index: import.meta.dirname + '/index.html',
        account: import.meta.dirname + '/account.html',
        login: import.meta.dirname + '/login.html',
        register: import.meta.dirname + '/register.html',
        'admin-login': import.meta.dirname + '/admin-login.html',
        admin: import.meta.dirname + '/admin.html',
      },
    },
  },
});