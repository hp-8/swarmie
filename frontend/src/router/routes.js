// Swarmie: fast founder-validation flow
// Home is eager so the landing page loads instantly.
// All other views are lazy-loaded to keep the initial bundle small.
import Home from '../views/Home.vue'

export const routes = [
  // --- Swarmie primary flow ---
  { path: '/', name: 'Home', component: Home },
  { path: '/new', name: 'PitchInput', component: () => import('../views/swarm/PitchInput.vue') },
  { path: '/run/:jobId', name: 'Watching', component: () => import('../views/swarm/Watching.vue'), props: true },
  { path: '/result/:jobId', name: 'Result', component: () => import('../views/swarm/Result.vue'), props: true },

  // --- Marketing ---
  { path: '/roasts', name: 'Roasts', component: () => import('../views/Roasts.vue') },
  { path: '/mcp', name: 'Mcp', component: () => import('../views/Mcp.vue') },
  { path: '/signin', name: 'SignIn', component: () => import('../views/SignIn.vue') },
  { path: '/oauth/consent', name: 'OAuthConsent', component: () => import('../views/OAuthConsent.vue') },
  { path: '/account', name: 'Account', component: () => import('../views/Account.vue') },

  // --- Legal ---
  { path: '/terms', name: 'Terms', component: () => import('../views/legal/Terms.vue') },
  { path: '/privacy', name: 'Privacy', component: () => import('../views/legal/Privacy.vue') },
]
