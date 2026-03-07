<template>
  <div class="login">
    <div class="row justify-content-center">
      <div class="col-md-6">
        <div class="card shadow-sm">
          <div class="card-body">
            <h2 class="card-title text-center mb-4">登录</h2>
            <form @submit.prevent="login">
              <div class="mb-3">
                <label for="username" class="form-label">用户名</label>
                <input type="text" class="form-control" id="username" v-model="form.username" required>
              </div>
              <div class="mb-3">
                <label for="password" class="form-label">密码</label>
                <input type="password" class="form-control" id="password" v-model="form.password" required>
              </div>
              <div class="text-danger" v-if="error">{{ error }}</div>
              <button type="submit" class="btn btn-primary w-100">登录</button>
            </form>
            <p class="mt-3 text-center">
              还没有账号？<router-link to="/register">立即注册</router-link>
            </p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../services/api'

export default {
  name: 'Login',
  setup() {
    const router = useRouter()
    const form = ref({
      username: '',
      password: ''
    })
    const error = ref('')
    
    const login = async () => {
      try {
        const response = await api.post('/login/', form.value)
        if (response.status === 200) {
          // 登录成功，跳转到首页
          router.push('/')
        }
      } catch (error) {
        if (error.response && error.response.data.error) {
          error.value = error.response.data.error
        } else {
          error.value = '登录失败，请检查网络连接'
        }
      }
    }
    
    return {
      form,
      error,
      login
    }
  }
}
</script>

<style scoped>
.login {
  padding: 40px 0;
}
</style>
