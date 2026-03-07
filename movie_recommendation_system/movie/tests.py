from django.test import TestCase
from django.urls import reverse
from movie.models import Movie, Tag, UserRating
from django.contrib.auth.models import User
import json

class MovieModelTest(TestCase):
    def test_movie_creation(self):
        # 测试电影创建
        movie = Movie.objects.create(
            rank=1,
            title="测试电影",
            imdb_rating=8.5,
            votes="1000",
            poster_url="http://example.com/poster.jpg",
            video_url="http://example.com/video.mp4",
            director="测试导演",
            description="测试描述",
            writers="测试编剧",
            stars="测试演员",
            summary="测试摘要"
        )
        self.assertEqual(movie.title, "测试电影")
        self.assertEqual(movie.imdb_rating, 8.5)

class AuthTest(TestCase):
    def test_user_registration(self):
        # 测试用户注册API
        response = self.client.post(reverse('register'), {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'testpassword123'
        }, content_type='application/json')
        print(f"注册响应状态码: {response.status_code}")
        print(f"注册响应内容: {response.content}")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data.get('success'))
    
    def test_user_login(self):
        # 先注册用户
        self.client.post(reverse('register'), {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'testpassword123'
        }, content_type='application/json')
        
        # 测试登录
        response = self.client.post(reverse('user_login'), {
            'username': 'testuser',
            'password': 'testpassword123'
        }, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data.get('success'))
    
    def test_user_logout(self):
        # 先注册并登录
        self.client.post(reverse('register'), {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'testpassword123'
        }, content_type='application/json')
        self.client.post(reverse('user_login'), {
            'username': 'testuser',
            'password': 'testpassword123'
        }, content_type='application/json')
        
        # 测试登出
        response = self.client.post(reverse('user_logout'), {}, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data.get('success'))
    
    def test_get_current_user(self):
        # 先注册并登录
        self.client.post(reverse('register'), {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'testpassword123'
        }, content_type='application/json')
        self.client.post(reverse('user_login'), {
            'username': 'testuser',
            'password': 'testpassword123'
        }, content_type='application/json')
        
        # 测试获取当前用户信息
        response = self.client.get(reverse('get_current_user'))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data.get('username'), 'testuser')

class RecommenderTest(TestCase):
    def test_get_movies(self):
        # 测试获取电影列表API
        response = self.client.get(reverse('get_movies'))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('movies', data)
    
    def test_content_based_recommendation(self):
        # 测试基于内容的推荐
        response = self.client.post(reverse('get_recommendations'), {
            "user_id": 1,
            "movie_title": "Once Upon a Time... in Hollywood",
            "type": "content",
            "top_n": 5
        }, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('recommendations', data)
    
    def test_hybrid_recommendation(self):
        # 测试混合推荐
        response = self.client.post(reverse('get_recommendations'), {
            "user_id": 1,
            "movie_title": "Once Upon a Time... in Hollywood",
            "type": "hybrid",
            "top_n": 5
        }, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('recommendations', data)
    
    def test_rate_movie(self):
        # 先创建一个电影
        movie = Movie.objects.create(
            rank=1,
            title="测试电影",
            imdb_rating=8.5,
            votes="1000",
            poster_url="http://example.com/poster.jpg",
            video_url="http://example.com/video.mp4",
            director="测试导演",
            description="测试描述",
            writers="测试编剧",
            stars="测试演员",
            summary="测试摘要"
        )
        
        # 先注册并登录
        self.client.post(reverse('register'), {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'testpassword123'
        }, content_type='application/json')
        self.client.post(reverse('user_login'), {
            'username': 'testuser',
            'password': 'testpassword123'
        }, content_type='application/json')
        
        # 测试评分功能
        response = self.client.post(reverse('rate_movie'), {
            "movie_id": movie.id,
            "rating": 4.5
        }, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data.get('success'))

class AdminTest(TestCase):
    def setUp(self):
        # 创建管理员用户
        self.admin_user = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='admin123'
        )
        
        # 创建测试电影
        self.test_movie = Movie.objects.create(
            rank=1,
            title="测试电影",
            imdb_rating=8.5,
            votes="1000",
            poster_url="http://example.com/poster.jpg",
            video_url="http://example.com/video.mp4",
            director="测试导演",
            description="测试描述",
            writers="测试编剧",
            stars="测试演员",
            summary="测试摘要"
        )
        
        # 创建测试用户
        self.test_user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword123'
        )
    
    def test_admin_get_movies(self):
        # 登录管理员
        self.client.login(username='admin', password='admin123')
        
        # 测试获取所有电影
        response = self.client.get(reverse('admin_get_movies'))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('movies', data)
    
    def test_admin_get_users(self):
        # 登录管理员
        self.client.login(username='admin', password='admin123')
        
        # 测试获取所有用户
        response = self.client.get(reverse('admin_get_users'))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('users', data)
    
    def test_admin_delete_movie(self):
        # 登录管理员
        self.client.login(username='admin', password='admin123')
        
        # 测试删除电影
        response = self.client.delete(reverse('admin_delete_movie', args=[self.test_movie.id]))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data.get('success'))
        
        # 验证电影是否被删除
        with self.assertRaises(Movie.DoesNotExist):
            Movie.objects.get(id=self.test_movie.id)
    
    def test_admin_delete_user(self):
        # 登录管理员
        self.client.login(username='admin', password='admin123')
        
        # 测试删除用户
        response = self.client.delete(reverse('admin_delete_user', args=[self.test_user.id]))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data.get('success'))
        
        # 验证用户是否被删除
        with self.assertRaises(User.DoesNotExist):
            User.objects.get(id=self.test_user.id)
