import { createRouter, createWebHistory } from 'vue-router'
import { pageMeta } from '../lib/pageMeta'
import { resetScroll, scrollToTarget } from '../lib/smoothScroll'
import { routes } from './routes'

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// Lenis owns the scroll position, so drive it from the navigation guard
// instead of vue-router's native scrollBehavior. Wait a tick so the new
// view is mounted before scrolling to a hash target.
router.afterEach((to) => {
  document.title = pageMeta(to.path).title
  if (to.hash) {
    requestAnimationFrame(() => scrollToTarget(to.hash, { offset: -80 }))
  } else {
    resetScroll()
  }
})

export default router
