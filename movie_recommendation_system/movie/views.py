from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
import json
from movie.models import Movie, UserRating, Tag
from django.contrib.auth.models import User
from movie.recommender import MovieRecommender

@csrf_exempt
def register(request):
    if request.method == 'POST':
        try:
            # 尝试从request.body获取数据
            if request.body:
                data = json.loads(request.body)
            else:
                # 从POST表单获取数据
                data = request.POST
            
            username = data.get('username')
            email = data.get('email')
            password = data.get('password')
            
            if not all([username, email, password]):
                return JsonResponse({'error': '缺少必要参数'}, status=400)
            
            # 检查用户名是否已存在
            if User.objects.filter(username=username).exists():
                return JsonResponse({'error': '用户名已存在'}, status=400)
            
            # 检查邮箱是否已存在
            if User.objects.filter(email=email).exists():
                return JsonResponse({'error': '邮箱已存在'}, status=400)
            
            # 创建用户
            user = User.objects.create_user(username=username, email=email, password=password)
            
            return JsonResponse({'success': True, 'message': '注册成功', 'user_id': user.id})
        except json.JSONDecodeError:
            return JsonResponse({'error': 'JSON格式错误'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    return JsonResponse({'error': '只支持POST请求'}, status=405)

@csrf_exempt
def user_login(request):
    if request.method == 'POST':
        try:
            # 尝试从request.body获取数据
            if request.body:
                data = json.loads(request.body)
            else:
                # 从POST表单获取数据
                data = request.POST
            
            username = data.get('username')
            password = data.get('password')
            
            if not all([username, password]):
                return JsonResponse({'error': '缺少必要参数'}, status=400)
            
            # 验证用户
            user = authenticate(username=username, password=password)
            if not user:
                return JsonResponse({'error': '用户名或密码错误'}, status=400)
            
            # 登录用户
            login(request, user)
            
            return JsonResponse({'success': True, 'message': '登录成功', 'user_id': user.id, 'username': user.username})
        except json.JSONDecodeError:
            return JsonResponse({'error': 'JSON格式错误'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    return JsonResponse({'error': '只支持POST请求'}, status=405)

@csrf_exempt
def user_logout(request):
    if request.method == 'POST':
        try:
            logout(request)
            return JsonResponse({'success': True, 'message': '登出成功'})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    return JsonResponse({'error': '只支持POST请求'}, status=405)

def get_current_user(request):
    if request.method == 'GET':
        try:
            if request.user.is_authenticated:
                user = request.user
                return JsonResponse({
                    'user_id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'is_admin': user.is_staff,
                    'is_authenticated': True
                })
            else:
                # 游客模式
                return JsonResponse({
                    'user_id': None,
                    'username': '游客',
                    'email': None,
                    'is_admin': False,
                    'is_authenticated': False
                })
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    return JsonResponse({'error': '只支持GET请求'}, status=405)

@csrf_exempt
def get_recommendations(request):
    try:
        # 从GET请求的查询参数或POST请求的体中获取数据
        if request.method == 'GET':
            data = request.GET
        else:  # POST
            if request.body:
                data = json.loads(request.body)
            else:
                data = request.POST
        
        user_id = data.get('user_id')
        movie_title = data.get('movie_title')
        recommendation_type = data.get('type', 'hybrid')
        top_n = int(data.get('top_n', 10))
        
        print(f"获取推荐请求: user_id={user_id}, movie_title={movie_title}, type={recommendation_type}, top_n={top_n}")
        
        # 在函数内部初始化recommender（首次加载会较慢）
        try:
            recommender = MovieRecommender()
            print("Recommender初始化成功")
        except Exception as e:
            print(f"Recommender初始化失败: {e}")
            return JsonResponse({'error': f'Recommender初始化失败: {str(e)}'}, status=500)
        
        try:
            if recommendation_type == 'content':
                if not movie_title:
                    return JsonResponse({'error': '电影标题是必需的'}, status=400)
                recommendations = recommender.get_content_based_recommendations(movie_title, top_n)
            elif recommendation_type == 'collaborative':
                if not user_id:
                    return JsonResponse({'error': '用户ID是必需的'}, status=400)
                recommendations = recommender.get_collaborative_filtering_recommendations(user_id, top_n)
            else:  # hybrid
                recommendations = recommender.get_hybrid_recommendations(user_id, movie_title, top_n)
            
            print(f"获取推荐成功，返回 {len(recommendations)} 部电影")
            return JsonResponse({'recommendations': recommendations})
        except Exception as e:
            print(f"获取推荐失败: {e}")
            import traceback
            traceback.print_exc()
            return JsonResponse({'error': f'获取推荐失败: {str(e)}'}, status=500)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'JSON格式错误'}, status=400)
    except Exception as e:
        print(f"请求处理失败: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'error': f'请求处理失败: {str(e)}'}, status=500)

def get_movies(request):
    # 获取分页参数
    page = int(request.GET.get('page', 1))
    page_size = int(request.GET.get('page_size', 12))  # 每页12部电影
    
    # 计算偏移量
    offset = (page - 1) * page_size
    
    # 获取总电影数
    total_movies = Movie.objects.count()
    
    # 获取当前页的电影
    movies = Movie.objects.all()[offset:offset+page_size]
    
    movie_list = []
    for movie in movies:
        # 获取电影的所有标签
        movie_tags = [tag.name for tag in movie.tags.all()]
        movie_list.append({
            'id': movie.id,
            'title': movie.title,
            'imdb_rating': movie.imdb_rating,
            'director': movie.director,
            'tags': movie_tags,
            'poster_url': movie.poster_url
        })
    
    # 计算总页数
    total_pages = (total_movies + page_size - 1) // page_size
    
    return JsonResponse({
        'movies': movie_list,
        'pagination': {
            'current_page': page,
            'page_size': page_size,
            'total_pages': total_pages,
            'total_movies': total_movies
        }
    })

@csrf_exempt
def rate_movie(request):
    if request.method == 'POST':
        try:
            # 尝试从request.body获取数据
            if request.body:
                data = json.loads(request.body)
            else:
                # 从POST表单获取数据
                data = request.POST
            
            movie_id = data.get('movie_id')
            rating = data.get('rating')
            
            if not all([movie_id, rating]):
                return JsonResponse({'error': '缺少必要参数'}, status=400)
            
            # 检查用户是否登录
            if not request.user.is_authenticated:
                return JsonResponse({'error': '请先登录后再评分'}, status=401)
            
            # 使用当前登录用户
            user = request.user
            
            # 创建或更新评分
            rating_obj, created = UserRating.objects.update_or_create(
                user=user,
                movie_id=movie_id,
                defaults={'rating': float(rating)}
            )
            
            return JsonResponse({'success': True, 'message': '评分成功'})
        except json.JSONDecodeError:
            return JsonResponse({'error': 'JSON格式错误'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    return JsonResponse({'error': '只支持POST请求'}, status=405)

# 管理员功能
from django.contrib.auth.decorators import user_passes_test

def is_admin(user):
    return user.is_staff

@user_passes_test(is_admin)
def admin_get_movies(request):
    if request.method == 'GET':
        try:
            movies = Movie.objects.all()
            movie_list = []
            for movie in movies:
                movie_tags = [tag.name for tag in movie.tags.all()]
                movie_list.append({
                    'id': movie.id,
                    'title': movie.title,
                    'imdb_rating': movie.imdb_rating,
                    'director': movie.director,
                    'tags': movie_tags,
                    'poster_url': movie.poster_url
                })
            return JsonResponse({'movies': movie_list})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    return JsonResponse({'error': '只支持GET请求'}, status=405)

@user_passes_test(is_admin)
@csrf_exempt
def admin_add_movie(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            # 验证必要参数
            required_fields = ['rank', 'title', 'imdb_rating', 'votes', 'poster_url', 'video_url', 'director', 'description', 'writers', 'stars', 'summary']
            for field in required_fields:
                if field not in data:
                    return JsonResponse({'error': f'缺少必要参数: {field}'}, status=400)
            
            # 创建电影
            movie = Movie.objects.create(
                rank=data['rank'],
                title=data['title'],
                imdb_rating=data['imdb_rating'],
                votes=data['votes'],
                poster_url=data['poster_url'],
                video_url=data['video_url'],
                meta_score=data.get('meta_score'),
                director=data['director'],
                description=data['description'],
                writers=data['writers'],
                stars=data['stars'],
                summary=data['summary'],
                worldwide_gross=data.get('worldwide_gross')
            )
            
            # 添加标签
            if 'tags' in data:
                for tag_name in data['tags']:
                    tag, created = Tag.objects.get_or_create(name=tag_name)
                    movie.tags.add(tag)
            
            return JsonResponse({'success': True, 'message': '电影添加成功', 'movie_id': movie.id})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    return JsonResponse({'error': '只支持POST请求'}, status=405)

@user_passes_test(is_admin)
@csrf_exempt
def admin_update_movie(request, movie_id):
    if request.method == 'PUT':
        try:
            data = json.loads(request.body)
            movie = Movie.objects.get(id=movie_id)
            
            # 更新电影信息
            update_fields = ['rank', 'title', 'imdb_rating', 'votes', 'poster_url', 'video_url', 'meta_score', 'director', 'description', 'writers', 'stars', 'summary', 'worldwide_gross']
            for field in update_fields:
                if field in data:
                    setattr(movie, field, data[field])
            
            # 更新标签
            if 'tags' in data:
                movie.tags.clear()
                for tag_name in data['tags']:
                    tag, created = Tag.objects.get_or_create(name=tag_name)
                    movie.tags.add(tag)
            
            movie.save()
            return JsonResponse({'success': True, 'message': '电影更新成功'})
        except Movie.DoesNotExist:
            return JsonResponse({'error': '电影不存在'}, status=404)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    return JsonResponse({'error': '只支持PUT请求'}, status=405)

@user_passes_test(is_admin)
@csrf_exempt
def admin_delete_movie(request, movie_id):
    if request.method == 'DELETE':
        try:
            movie = Movie.objects.get(id=movie_id)
            movie.delete()
            return JsonResponse({'success': True, 'message': '电影删除成功'})
        except Movie.DoesNotExist:
            return JsonResponse({'error': '电影不存在'}, status=404)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    return JsonResponse({'error': '只支持DELETE请求'}, status=405)

@user_passes_test(is_admin)
def admin_get_users(request):
    if request.method == 'GET':
        try:
            users = User.objects.all()
            user_list = []
            for user in users:
                user_list.append({
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'is_admin': user.is_staff,
                    'is_active': user.is_active
                })
            return JsonResponse({'users': user_list})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    return JsonResponse({'error': '只支持GET请求'}, status=405)

@user_passes_test(is_admin)
@csrf_exempt
def admin_update_user(request, user_id):
    if request.method == 'PUT':
        try:
            data = json.loads(request.body)
            user = User.objects.get(id=user_id)
            
            # 更新用户信息
            if 'username' in data:
                user.username = data['username']
            if 'email' in data:
                user.email = data['email']
            if 'is_admin' in data:
                user.is_staff = data['is_admin']
            if 'is_active' in data:
                user.is_active = data['is_active']
            if 'password' in data:
                user.set_password(data['password'])
            
            user.save()
            return JsonResponse({'success': True, 'message': '用户更新成功'})
        except User.DoesNotExist:
            return JsonResponse({'error': '用户不存在'}, status=404)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    return JsonResponse({'error': '只支持PUT请求'}, status=405)

@user_passes_test(is_admin)
@csrf_exempt
def admin_delete_user(request, user_id):
    if request.method == 'DELETE':
        try:
            user = User.objects.get(id=user_id)
            user.delete()
            return JsonResponse({'success': True, 'message': '用户删除成功'})
        except User.DoesNotExist:
            return JsonResponse({'error': '用户不存在'}, status=404)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    return JsonResponse({'error': '只支持DELETE请求'}, status=405)