// Renders one public page to HTML at build time. See scripts/prerender.mjs.
import { createSSRApp } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'
import { renderToString } from 'vue/server-renderer'
import App from './App.vue'
import { routes } from './router/routes'

export { PAGES, SITE } from './lib/pageMeta'

export async function render(path) {
  const router = createRouter({ history: createMemoryHistory(), routes })
  await router.push(path)
  const app = createSSRApp(App).use(router)
  return renderToString(app)
}
