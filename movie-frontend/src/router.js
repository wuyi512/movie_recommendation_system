import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'Home',
    component: () => import('./pages/Home.vue')
  },
  {
    path: '/movies',
    name: 'Movies',
    component: () => import('./pages/Movies.vue')
  },
  {
    path: '/recommendations',
    name: 'Recommendations',
    component: () => import('./pages/Recommendations.vue')
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('./pages/Login.vue')
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('./pages/Register.vue')
  },
  {
    path: '/admin',
    name: 'Admin',
    component: () => import('./pages/Admin.vue')
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router
