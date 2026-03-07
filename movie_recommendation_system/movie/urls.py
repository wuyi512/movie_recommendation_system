from django.urls import path
from movie import views

urlpatterns = [
    # 用户认证
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='user_login'),
    path('logout/', views.user_logout, name='user_logout'),
    path('current-user/', views.get_current_user, name='get_current_user'),
    
    # 推荐系统
    path('recommendations/', views.get_recommendations, name='get_recommendations'),
    path('movies/', views.get_movies, name='get_movies'),
    path('rate/', views.rate_movie, name='rate_movie'),
    
    # 管理员功能
    path('admin/movies/', views.admin_get_movies, name='admin_get_movies'),
    path('admin/movies/add/', views.admin_add_movie, name='admin_add_movie'),
    path('admin/movies/<int:movie_id>/update/', views.admin_update_movie, name='admin_update_movie'),
    path('admin/movies/<int:movie_id>/delete/', views.admin_delete_movie, name='admin_delete_movie'),
    path('admin/users/', views.admin_get_users, name='admin_get_users'),
    path('admin/users/<int:user_id>/update/', views.admin_update_user, name='admin_update_user'),
    path('admin/users/<int:user_id>/delete/', views.admin_delete_user, name='admin_delete_user'),
]