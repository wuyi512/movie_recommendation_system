<template>
  <div class="admin">
    <h2 class="mb-4">管理员控制台</h2>
    
    <div class="mb-4">
      <h3>电影管理</h3>
      <button class="btn btn-primary mb-3" @click="showAddMovieForm = true">添加电影</button>
      
      <div class="table-responsive">
        <table class="table table-striped">
          <thead>
            <tr>
              <th>ID</th>
              <th>标题</th>
              <th>评分</th>
              <th>导演</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="movie in movies" :key="movie.id">
              <td>{{ movie.id }}</td>
              <td>{{ movie.title }}</td>
              <td>{{ movie.imdb_rating }}</td>
              <td>{{ movie.director }}</td>
              <td>
                <button class="btn btn-sm btn-outline-primary mr-2">编辑</button>
                <button class="btn btn-sm btn-outline-danger">删除</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
    
    <div class="mt-5">
      <h3>用户管理</h3>
      <div class="table-responsive">
        <table class="table table-striped">
          <thead>
            <tr>
              <th>ID</th>
              <th>用户名</th>
              <th>邮箱</th>
              <th>是否管理员</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="user in users" :key="user.id">
              <td>{{ user.id }}</td>
              <td>{{ user.username }}</td>
              <td>{{ user.email }}</td>
              <td>{{ user.is_admin ? '是' : '否' }}</td>
              <td>
                <button class="btn btn-sm btn-outline-primary mr-2">编辑</button>
                <button class="btn btn-sm btn-outline-danger">删除</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
    
    <!-- 添加电影表单 -->
    <div class="modal" v-if="showAddMovieForm">
      <div class="modal-dialog">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title">添加电影</h5>
            <button type="button" class="close" @click="showAddMovieForm = false">
              <span>&times;</span>
            </button>
          </div>
          <div class="modal-body">
            <form @submit.prevent="addMovie">
              <!-- 电影表单字段 -->
              <div class="mb-3">
                <label for="title" class="form-label">标题</label>
                <input type="text" class="form-control" id="title" v-model="movieForm.title" required>
              </div>
              <div class="mb-3">
                <label for="imdb_rating" class="form-label">评分</label>
                <input type="number" class="form-control" id="imdb_rating" v-model="movieForm.imdb_rating" step="0.1" required>
              </div>
              <div class="mb-3">
                <label for="director" class="form-label">导演</label>
                <input type="text" class="form-control" id="director" v-model="movieForm.director" required>
              </div>
              <button type="submit" class="btn btn-primary">保存</button>
            </form>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted } from 'vue'
import { api } from '../services/api'

export default {
  name: 'Admin',
  setup() {
    const movies = ref([])
    const users = ref([])
    const showAddMovieForm = ref(false)
    const movieForm = ref({
      title: '',
      imdb_rating: '',
      director: ''
    })
    
    const fetchMovies = async () => {
      try {
        const response = await api.get('/admin/movies/')
        movies.value = response.data.movies
      } catch (error) {
        console.error('获取电影列表失败:', error)
      }
    }
    
    const fetchUsers = async () => {
      try {
        const response = await api.get('/admin/users/')
        users.value = response.data.users
      } catch (error) {
        console.error('获取用户列表失败:', error)
      }
    }
    
    const addMovie = async () => {
      try {
        await api.post('/admin/movies/add/', movieForm.value)
        showAddMovieForm.value = false
        // 重置表单
        movieForm.value = {
          title: '',
          imdb_rating: '',
          director: ''
        }
        // 重新获取电影列表
        fetchMovies()
      } catch (error) {
        console.error('添加电影失败:', error)
      }
    }
    
    onMounted(() => {
      fetchMovies()
      fetchUsers()
    })
    
    return {
      movies,
      users,
      showAddMovieForm,
      movieForm,
      addMovie
    }
  }
}
</script>

<style scoped>
.admin {
  padding: 20px 0;
}

.modal {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background-color: rgba(0, 0, 0, 0.5);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
}

.modal-content {
  background-color: white;
  padding: 20px;
  border-radius: 5px;
  width: 90%;
  max-width: 500px;
}
</style>
