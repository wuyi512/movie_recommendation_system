<template>
  <div class="register">
    <div class="row justify-content-center">
      <div class="col-md-6">
        <div class="card shadow-sm">
          <div class="card-body">
            <h2 class="card-title text-center mb-4">注册</h2>
            <form @submit.prevent="register">
              <div class="mb-3">
                <label for="username" class="form-label">用户名</label>
                <input type="text" class="form-control" id="username" v-model="form.username" required>
              </div>
              <div class="mb-3">
                <label for="email" class="form-label">邮箱</label>
                <input type="email" class="form-control" id="email" v-model="form.email" required>
              </div>
              <div class="mb-3">
                <label for="password" class="form-label">密码</label>
                <input type="password" class="form-control" id="password" v-model="form.password" required>
              </div>
              <div class="text-danger" v-if="error">{{ error }}</div>
              <div class="text-success" v-if="success">{{ success }}</div>
              <button type="submit" class="btn btn-primary w-100">注册</button>
            </form>
            <p class="mt-3 text-center">
              已有账号？<router-link to="/login">立即登录</router-link>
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
  name: 'Register',
  setup() {
    const router = useRouter()
    const form = ref({
      username: '',
      email: '',
      password: ''
    })
    const error = ref('')
    const success = ref('')
    
    const register = async () => {
      try {
        const response = await api.post('/register/', form.value)
        if (response.status === 200) {
          success.value = '注册成功，请登录'
          // 3秒后跳转到登录页面
          setTimeout(() => {
            router.push('/login')
          }, 3000)
        }
      } catch (error) {
        if (error.response && error.response.data.error) {
          error.value = error.response.data.error
        } else {
          error.value = '注册失败，请检查网络连接'
        }
      }
    }
    
    return {
      form,
      error,
      success,
      register
    }
  }
}
</script>

<style scoped>
.register {
  padding: 40px 0;
}
</style>
