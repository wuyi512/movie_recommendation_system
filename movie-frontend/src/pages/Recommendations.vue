<template>
  <div class="recommendations">
    <h2 class="mb-4">推荐电影</h2>
    
    <div class="mb-4">
      <h3>基于内容的推荐</h3>
      <div class="mb-3">
        <label for="movieTitle" class="form-label">选择电影:</label>
        <select v-model="selectedMovie" class="form-control" id="movieTitle">
          <option value="">请选择一部电影</option>
          <option v-for="movie in movies" :key="movie.id" :value="movie.title">{{ movie.title }}</option>
        </select>
      </div>
      <button class="btn btn-primary" @click="getContentRecommendations" :disabled="!selectedMovie">获取推荐</button>
    </div>
    
    <div class="alert alert-info" v-if="loading">
      加载中...
    </div>
    
    <div class="row" v-if="contentRecommendations.length > 0">
      <div class="col-md-4" v-for="movie in contentRecommendations" :key="movie.id">
        <div class="card mb-4 shadow-sm">
          <img :src="movie.poster_url" class="card-img-top" :alt="movie.title" style="height: 200px; object-fit: cover;">
          <div class="card-body">
            <h5 class="card-title">{{ movie.title }}</h5>
            <p class="card-text">推荐分数: {{ movie.score.toFixed(2) }}</p>
          </div>
        </div>
      </div>
    </div>
    
    <div class="alert alert-info" v-else-if="!loading && contentRecommendations.length === 0">
      没有推荐电影，请选择一部电影并点击获取推荐
    </div>
    
    <div class="mt-5" v-if="isLoggedIn">
      <h3>混合推荐</h3>
      <button class="btn btn-primary" @click="getHybridRecommendations">获取个性化推荐</button>
      
      <div class="row" v-if="hybridRecommendations.length > 0">
        <div class="col-md-4" v-for="movie in hybridRecommendations" :key="movie.id">
          <div class="card mb-4 shadow-sm">
            <img :src="movie.poster_url" class="card-img-top" :alt="movie.title" style="height: 200px; object-fit: cover;">
            <div class="card-body">
              <h5 class="card-title">{{ movie.title }}</h5>
              <p class="card-text">推荐分数: {{ movie.score.toFixed(2) }}</p>
            </div>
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
  name: 'Recommendations',
  setup() {
    const movies = ref([])
    const selectedMovie = ref('')
    const contentRecommendations = ref([])
    const hybridRecommendations = ref([])
    const isLoggedIn = ref(false)
    const loading = ref(false)
    
    const fetchMovies = async () => {
      try {
        const response = await api.get('/movies/')
        movies.value = response.data.movies
      } catch (error) {
        console.error('获取电影列表失败:', error)
      }
    }
    
    const checkAuth = async () => {
      try {
        const response = await api.get('/current-user/')
        if (response.status === 200) {
          isLoggedIn.value = true
        }
      } catch (error) {
        isLoggedIn.value = false
      }
    }
    
    const getContentRecommendations = async () => {
      if (!selectedMovie.value) return
      
      try {
        loading.value = true
        console.log('开始获取推荐，电影标题:', selectedMovie.value)
        const response = await api.get('/recommendations/', {
          params: { movie_title: selectedMovie.value }
        })
        console.log('获取推荐成功，响应:', response.data)
        contentRecommendations.value = response.data.recommendations
        console.log('推荐电影数量:', contentRecommendations.value.length)
      } catch (error) {
        console.error('获取推荐失败:', error)
      } finally {
        loading.value = false
      }
    }
    
    const getHybridRecommendations = async () => {
      try {
        loading.value = true
        const response = await api.get('/recommendations/')
        hybridRecommendations.value = response.data.recommendations
      } catch (error) {
        console.error('获取混合推荐失败:', error)
      } finally {
        loading.value = false
      }
    }
    
    onMounted(() => {
      fetchMovies()
      checkAuth()
    })
    
    return {
      movies,
      selectedMovie,
      contentRecommendations,
      hybridRecommendations,
      isLoggedIn,
      loading,
      getContentRecommendations,
      getHybridRecommendations
    }
  }
}
</script>

<style scoped>
.recommendations {
  padding: 20px 0;
}
</style>
