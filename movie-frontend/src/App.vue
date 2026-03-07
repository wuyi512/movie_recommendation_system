<template>
  <div class="container">
    <header class="py-4">
      <h1 class="text-center">电影推荐系统</h1>
      <nav class="navbar navbar-expand-lg navbar-light bg-light">
        <div class="container-fluid">
          <div class="collapse navbar-collapse" id="navbarNav">
            <ul class="navbar-nav">
              <li class="nav-item">
                <router-link to="/" class="nav-link">首页</router-link>
              </li>
              <li class="nav-item">
                <router-link to="/movies" class="nav-link">电影列表</router-link>
              </li>
              <li class="nav-item">
                <router-link to="/recommendations" class="nav-link">推荐电影</router-link>
              </li>
              <li class="nav-item" v-if="!isLoggedIn">
                <router-link to="/login" class="nav-link">登录</router-link>
              </li>
              <li class="nav-item" v-if="!isLoggedIn">
                <router-link to="/register" class="nav-link">注册</router-link>
              </li>
              <li class="nav-item" v-if="isLoggedIn">
                <a class="nav-link" @click="logout">登出</a>
              </li>
              <li class="nav-item" v-if="isAdmin">
                <router-link to="/admin" class="nav-link">管理员</router-link>
              </li>
            </ul>
          </div>
        </div>
      </nav>
    </header>
    
    <main class="py-4">
      <router-view></router-view>
    </main>
    
    <footer class="py-4 text-center">
      <p>© 2026 电影推荐系统</p>
    </footer>
  </div>
</template>

<script>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from './services/api'

export default {
  name: 'App',
  setup() {
    const router = useRouter()
    const isLoggedIn = ref(false)
    const isAdmin = ref(false)
    
    const checkAuth = async () => {
      try {
        const response = await api.get('/current-user/')
        if (response.status === 200) {
          isLoggedIn.value = true
          isAdmin.value = response.data.is_admin
        }
      } catch (error) {
        isLoggedIn.value = false
        isAdmin.value = false
      }
    }
    
    const logout = async () => {
      try {
        await api.post('/logout/')
        isLoggedIn.value = false
        isAdmin.value = false
        router.push('/')
      } catch (error) {
        console.error('登出失败:', error)
      }
    }
    
    onMounted(() => {
      checkAuth()
    })
    
    return {
      isLoggedIn,
      isAdmin,
      logout
    }
  }
}
</script>

<style>
.container {
  max-width: 1200px;
}
</style>
