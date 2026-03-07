from django.db import models
from sklearn.metrics.pairwise import cosine_similarity
from movie.models import Movie, UserRating
import numpy as np
import os
import pickle
from typing import List, Dict, Any, TYPE_CHECKING, Sequence

# 类型检查时导入
if TYPE_CHECKING:
    from movie.models import Movie

class MovieRecommender:
    _instance = None
    
    # 缓存文件路径
    CACHE_DIR = 'movie_recommendation_system/cache'
    EMBEDDING_CACHE_FILE = os.path.join(CACHE_DIR, 'embeddings.pkl')
    TAG_MATRIX_CACHE_FILE = os.path.join(CACHE_DIR, 'tag_matrix.pkl')
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(MovieRecommender, cls).__new__(cls)
            # 初始化所有必要的属性
            cls._instance.movies = []
            cls._instance.movie_ids = []
            cls._instance.movie_titles = []
            cls._instance.model = None
            cls._instance.use_embedding = False
            cls._instance.content_matrix = None
            cls._instance.tag_list = []
            cls._instance.tag_matrix = None
            # 初始化代码
            cls._instance._initialize()
        return cls._instance
    
    def _initialize(self):
        # 确保缓存目录存在
        if not os.path.exists(self.CACHE_DIR):
            os.makedirs(self.CACHE_DIR)
        
        # 加载电影数据
        self.movies = Movie.objects.all()
        self.movie_ids = [movie.id for movie in self.movies]
        self.movie_titles = [movie.title for movie in self.movies]
        
        # 尝试加载缓存的嵌入向量
        if self._load_cache():
            print("成功加载缓存的嵌入向量")
        else:
            # 尝试加载MiniLM模型，如果失败则使用简单的基于标签的推荐
            try:
                from sentence_transformers import SentenceTransformer
                # 尝试使用本地模型路径
                path = os.path.join(os.path.dirname(__file__))
                local_model_path = os.path.join(path, '..', '..', 'all-MiniLM-L6-v2')
                if os.path.exists(local_model_path):
                    print(f"使用本地模型: {local_model_path}")
                    self.model = SentenceTransformer(local_model_path)
                else:
                    # 如果本地模型不存在，尝试从Hugging Face下载
                    print("尝试从Hugging Face下载模型...")
                    self.model = SentenceTransformer('all-MiniLM-L6-v2')
                self.use_embedding = True
                self._build_content_matrix()
                self._save_cache()
            except Exception as e:
                print(f"无法加载MiniLM模型: {e}")
                self.use_embedding = False
                self._build_tag_matrix()
                self._save_cache()
        
        # 确保所有必要的属性都被初始化
        if not hasattr(self, 'use_embedding'):
            self.use_embedding = False
        
        if self.use_embedding and not hasattr(self, 'content_matrix'):
            # 重新构建内容矩阵
            try:
                from sentence_transformers import SentenceTransformer
                # 尝试使用本地模型路径（绝对路径）
                local_model_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'all-MiniLM-L6-v2')
                if os.path.exists(local_model_path):
                    print(f"使用本地模型: {local_model_path}")
                    self.model = SentenceTransformer(local_model_path)
                else:
                    # 如果本地模型不存在，尝试从Hugging Face下载
                    print("尝试从Hugging Face下载模型...")
                    self.model = SentenceTransformer('all-MiniLM-L6-v2')
                self.use_embedding = True
                self._build_content_matrix()
                self._save_cache()
            except Exception as e:
                print(f"无法加载MiniLM模型: {e}")
                self.use_embedding = False
                self._build_tag_matrix()
                self._save_cache()
        
        if not self.use_embedding:
            if not hasattr(self, 'tag_list') or not hasattr(self, 'tag_matrix'):
                # 重新构建标签矩阵
                self._build_tag_matrix()
                self._save_cache()
    
    def _build_content_matrix(self):
        # 提取电影的特征文本
        feature_texts = []
        for movie in self.movies:
            # 获取电影的所有标签
            movie_tags = ' '.join([tag.name for tag in movie.tags.all()])
            # 组合特征文本
            feature_text = f"{movie.title} {movie_tags} {movie.director} {movie.stars} {movie.description}"
            feature_texts.append(feature_text)
        
        # 使用MiniLM模型生成嵌入向量
        print("正在生成嵌入向量...")
        self.content_matrix = self.model.encode(feature_texts, batch_size=32, show_progress_bar=True)
        print("嵌入向量生成完成")
    
    def _build_tag_matrix(self):
        # 构建基于标签的矩阵
        # 获取所有唯一标签
        all_tags = set()
        for movie in self.movies:
            for tag in movie.tags.all():
                all_tags.add(tag.name)
        
        self.tag_list = list(all_tags)
        self.tag_matrix = np.zeros((len(self.movies), len(self.tag_list)))
        
        # 填充标签矩阵
        for i, movie in enumerate(self.movies):
            for tag in movie.tags.all():
                if tag.name in self.tag_list:
                    j = self.tag_list.index(tag.name)
                    self.tag_matrix[i, j] = 1
    
    def _save_cache(self):
        """保存嵌入向量到缓存文件"""
        try:
            cache_data = {
                'movie_ids': self.movie_ids,
                'movie_titles': self.movie_titles,
                'use_embedding': self.use_embedding
            }
            
            if self.use_embedding:
                cache_data['content_matrix'] = self.content_matrix
            else:
                cache_data['tag_list'] = self.tag_list
                cache_data['tag_matrix'] = self.tag_matrix
            
            with open(self.EMBEDDING_CACHE_FILE, 'wb') as f:
                pickle.dump(cache_data, f)
            print("缓存保存成功")
        except Exception as e:
            print(f"保存缓存失败: {e}")
    
    def _load_cache(self):
        """从缓存文件加载嵌入向量"""
        try:
            if os.path.exists(self.EMBEDDING_CACHE_FILE):
                with open(self.EMBEDDING_CACHE_FILE, 'rb') as f:
                    cache_data = pickle.load(f)
                
                # 检查缓存数据是否与当前电影数据匹配
                current_movie_ids = [movie.id for movie in self.movies]
                if cache_data['movie_ids'] == current_movie_ids:
                    # 加载缓存数据
                    self.movie_ids = cache_data['movie_ids']
                    self.movie_titles = cache_data['movie_titles']
                    
                    # 确保 use_embedding 属性存在
                    if 'use_embedding' in cache_data:
                        self.use_embedding = cache_data['use_embedding']
                    else:
                        self.use_embedding = False
                    
                    if self.use_embedding and 'content_matrix' in cache_data:
                        self.content_matrix = cache_data['content_matrix']
                    elif not self.use_embedding and 'tag_list' in cache_data and 'tag_matrix' in cache_data:
                        self.tag_list = cache_data['tag_list']
                        self.tag_matrix = cache_data['tag_matrix']
                    else:
                        # 缓存数据不完整，返回 False 重新构建
                        return False
                    return True
        except Exception as e:
            print(f"加载缓存失败: {e}")
        return False
    
    def get_content_based_recommendations(self, movie_title, top_n=10):
        # 找到电影的索引
        try:
            movie_index = self.movie_titles.index(movie_title)
        except ValueError:
            return []
        
        # 根据使用的模型计算相似度
        if self.use_embedding:
            # 使用MiniLM模型生成的嵌入向量
            movie_embedding = self.content_matrix[movie_index].reshape(1, -1)
            similarities = cosine_similarity(movie_embedding, self.content_matrix)[0]
        else:
            # 使用基于标签的矩阵
            movie_tags = self.tag_matrix[movie_index].reshape(1, -1)
            similarities = cosine_similarity(movie_tags, self.tag_matrix)[0]
        
        # 获取相似度最高的电影
        similar_indices = similarities.argsort()[-top_n-1:-1][::-1]
        
        # 返回推荐的电影
        recommendations = []
        for idx in similar_indices:
            movie_id = self.movie_ids[idx]
            movie = Movie.objects.get(id=movie_id)
            recommendations.append({
                'id': movie_id,
                'title': self.movie_titles[idx],
                'similarity': float(similarities[idx]),  # 转换为普通 float 类型
                'poster_url': movie.poster_url
            })
        return recommendations
    
    def get_collaborative_filtering_recommendations(self, user_id, top_n=10):
        # 获取用户已评分的电影
        user_ratings = UserRating.objects.filter(user_id=user_id)
        if not user_ratings:
            return []
        
        # 获取所有用户和电影
        all_users = set()
        all_movies = set()
        for rating in UserRating.objects.all():
            all_users.add(rating.user_id)
            all_movies.add(rating.movie_id)
        
        # 创建用户-电影矩阵
        user_ids = list(all_users)
        movie_ids = list(all_movies)
        user_movie_matrix = np.zeros((len(user_ids), len(movie_ids)))
        
        # 填充矩阵
        for rating in UserRating.objects.all():
            user_idx = user_ids.index(rating.user_id)
            movie_idx = movie_ids.index(rating.movie_id)
            user_movie_matrix[user_idx, movie_idx] = rating.rating
        
        # 计算用户相似度
        user_idx = user_ids.index(user_id)
        user_vector = np.array([user_movie_matrix[user_idx]])
        user_similarities = cosine_similarity(user_vector, user_movie_matrix)[0]
        
        # 找到最相似的用户
        similar_user_indices = user_similarities.argsort()[-5:-1][::-1]  # 取前4个最相似的用户
        
        # 基于相似用户的评分推荐电影
        movie_scores = {}
        for sim_user_idx in similar_user_indices:
            for movie_idx, rating in enumerate(user_movie_matrix[sim_user_idx]):
                if rating > 0 and movie_ids[movie_idx] not in [r.movie_id for r in user_ratings]:
                    if movie_ids[movie_idx] not in movie_scores:
                        movie_scores[movie_ids[movie_idx]] = 0
                    movie_scores[movie_ids[movie_idx]] += rating * user_similarities[sim_user_idx]
        
        # 排序并返回推荐
        sorted_movies = sorted(movie_scores.items(), key=lambda x: x[1], reverse=True)[:top_n]
        recommendations = []
        for movie_id, score in sorted_movies:
            movie = Movie.objects.get(id=movie_id)
            recommendations.append({
                'id': movie.id,
                'title': movie.title,
                'score': float(score),  # 转换为普通 float 类型
                'poster_url': movie.poster_url
            })
        return recommendations
    
    def get_hybrid_recommendations(self, user_id, movie_title=None, top_n=10):
        # 结合内容推荐和协同过滤推荐
        content_recommendations = []
        if movie_title:
            content_recommendations = self.get_content_based_recommendations(movie_title, top_n)
        
        collaborative_recommendations = []
        if user_id:
            collaborative_recommendations = self.get_collaborative_filtering_recommendations(user_id, top_n)
        
        # 合并推荐结果
        hybrid_scores = {}
        
        # 内容推荐权重
        for rec in content_recommendations:
            hybrid_scores[rec['id']] = hybrid_scores.get(rec['id'], 0) + rec['similarity'] * 0.5
        
        # 协同过滤推荐权重
        for rec in collaborative_recommendations:
            hybrid_scores[rec['id']] = hybrid_scores.get(rec['id'], 0) + rec['score'] * 0.5
        
        # 如果没有推荐结果，返回内容推荐
        if not hybrid_scores and content_recommendations:
            return content_recommendations[:top_n]
        
        # 排序并返回
        sorted_movies = sorted(hybrid_scores.items(), key=lambda x: x[1], reverse=True)[:top_n]
        recommendations = []
        for movie_id, score in sorted_movies:
            movie = Movie.objects.get(id=movie_id)
            recommendations.append({
                'id': movie.id,
                'title': movie.title,
                'score': float(score),  # 转换为普通 float 类型
                'poster_url': movie.poster_url
            })
        return recommendations