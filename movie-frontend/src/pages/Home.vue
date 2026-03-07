<template>
  <div class="home">
    <div class="jumbotron bg-light py-5 rounded-lg shadow-sm">
      <h2 class="display-4">欢迎使用电影推荐系统</h2>
      <p class="lead">基于内容和协同过滤的智能电影推荐</p>
      <hr class="my-4">
      <p>发现您喜欢的电影，获取个性化推荐</p>
      <router-link to="/movies" class="btn btn-primary btn-lg">浏览电影</router-link>
      <router-link to="/recommendations" class="btn btn-secondary btn-lg ml-2">查看推荐</router-link>
    </div>
    
    <div class="mt-5">
      <h3>系统功能</h3>
      <div class="row">
        <div class="col-md-4">
          <div class="card mb-4 shadow-sm">
            <div class="card-body">
              <h5 class="card-title">电影浏览</h5>
              <p class="card-text">浏览所有电影，查看详细信息</p>
              <router-link to="/movies" class="btn btn-outline-primary">开始浏览</router-link>
            </div>
          </div>
        </div>
        <div class="col-md-4">
          <div class="card mb-4 shadow-sm">
            <div class="card-body">
              <h5 class="card-title">智能推荐</h5>
              <p class="card-text">基于您的喜好获取个性化推荐</p>
              <router-link to="/recommendations" class="btn btn-outline-primary">查看推荐</router-link>
            </div>
          </div>
        </div>
        <div class="col-md-4">
          <div class="card mb-4 shadow-sm">
            <div class="card-body">
              <h5 class="card-title">用户评分</h5>
              <p class="card-text">登录后为电影评分，改善推荐质量</p>
              <router-link to="/login" class="btn btn-outline-primary">登录/注册</router-link>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'Home'
}
</script>

<style scoped>
.home {
  padding: 20px 0;
}
</style>
