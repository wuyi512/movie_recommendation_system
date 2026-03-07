<template>
  <div class="movies">
    <h2 class="mb-4">电影列表</h2>
    
    <div class="row" v-if="movies.length > 0">
      <div class="col-md-4" v-for="movie in movies" :key="movie.id">
        <div class="card mb-4 shadow-sm">
          <img :src="movie.poster_url" class="card-img-top" :alt="movie.title" style="height: 300px; object-fit: cover;">
          <div class="card-body">
            <h5 class="card-title">{{ movie.title }}</h5>
            <p class="card-text">导演: {{ movie.director }}</p>
            <p class="card-text">评分: {{ movie.imdb_rating }}</p>
            <div class="d-flex justify-content-between align-items-center">
              <button class="btn btn-sm btn-outline-primary" @click="viewMovie(movie)">查看详情</button>
              <button class="btn btn-sm btn-outline-secondary" v-if="isLoggedIn" @click="rateMovie(movie)">评分</button>
            </div>
          </div>
        </div>
      </div>
    </div>
    
    <div v-else class="alert alert-info" role="alert">
      加载中...
    </div>
    
    <!-- 分页控件 -->
    <div v-if="pagination" class="mt-4">
      <nav aria-label="Page navigation">
        <ul class="pagination justify-content-center">
          <li class="page-item" :class="{ disabled: pagination.current_page === 1 }">
            <button class="page-link" @click="changePage(1)">首页</button>
          </li>
          <li class="page-item" :class="{ disabled: pagination.current_page === 1 }">
            <button class="page-link" @click="changePage(pagination.current_page - 1)">上一页</button>
          </li>
          
          <!-- 页码 -->
          <li 
            v-for="page in pageNumbers" 
            :key="page"
            class="page-item"
            :class="{ active: page === pagination.current_page }"
          >
            <button class="page-link" @click="changePage(page)">{{ page }}</button>
          </li>
          
          <li class="page-item" :class="{ disabled: pagination.current_page === pagination.total_pages }">
            <button class="page-link" @click="changePage(pagination.current_page + 1)">下一页</button>
          </li>
          <li class="page-item" :class="{ disabled: pagination.current_page === pagination.total_pages }">
            <button class="page-link" @click="changePage(pagination.total_pages)">末页</button>
          </li>
        </ul>
      </nav>
      <div class="text-center mt-2">
        <p class="text-muted">
          第 {{ pagination.current_page }} 页，共 {{ pagination.total_pages }} 页，
          总计 {{ pagination.total_movies }} 部电影
        </p>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted } from 'vue'
import { api } from '../services/api'

export default {
  name: 'Movies',
  setup() {
    const movies = ref([])
    const isLoggedIn = ref(false)
    const pagination = ref(null)
    const currentPage = ref(1)
    
    const fetchMovies = async (page = 1) => {
      try {
        const response = await api.get(`/movies/?page=${page}&page_size=12`)
        movies.value = response.data.movies
        pagination.value = response.data.pagination
        currentPage.value = page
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
    
    const viewMovie = (movie) => {
      // 查看电影详情
      console.log('查看电影:', movie.title)
    }
    
    const rateMovie = (movie) => {
      // 评分电影
      console.log('评分电影:', movie.title)
    }
    
    const changePage = (page) => {
      if (page >= 1 && page <= (pagination.value?.total_pages || 1)) {
        fetchMovies(page)
      }
    }
    
    const pageNumbers = computed(() => {
      if (!pagination.value) return []
      
      const totalPages = pagination.value.total_pages
      const currentPage = pagination.value.current_page
      const pageCount = 5 // 显示的页码数量
      
      let startPage = Math.max(1, currentPage - Math.floor(pageCount / 2))
      let endPage = Math.min(totalPages, startPage + pageCount - 1)
      
      // 调整起始页码，确保显示足够的页码
      if (endPage - startPage + 1 < pageCount) {
        startPage = Math.max(1, endPage - pageCount + 1)
      }
      
      const pages = []
      for (let i = startPage; i <= endPage; i++) {
        pages.push(i)
      }
      
      return pages
    })
    
    onMounted(() => {
      fetchMovies()
      checkAuth()
    })
    
    return {
      movies,
      isLoggedIn,
      pagination,
      pageNumbers,
      changePage,
      viewMovie,
      rateMovie
    }
  }
}
</script>

<style scoped>
.movies {
  padding: 20px 0;
}

.pagination {
  margin-top: 20px;
}

.page-link {
  cursor: pointer;
}
</style>
