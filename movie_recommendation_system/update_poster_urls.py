import os
import django
from bs4 import BeautifulSoup
import requests

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'movie_recommendation_system.settings')
django.setup()

from movie.models import Movie

def get_image_url_from_imdb_media_viewer(media_viewer_url):
    """从IMDb媒体查看器页面中提取实际的图片URL"""
    try:
        # 检查URL是否已经是图片URL
        if media_viewer_url.endswith(('.jpg', '.jpeg', '.png', '.gif')):
            print(f"URL已经是图片URL: {media_viewer_url}")
            return media_viewer_url
        
        # 发送请求获取页面内容，添加User-Agent
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(media_viewer_url, headers=headers, timeout=10)
        print(f"请求URL: {media_viewer_url}")
        print(f"响应状态码: {response.status_code}")
        response.raise_for_status()
        
        # 检查响应内容是否为HTML
        content_type = response.headers.get('Content-Type', '')
        if 'text/html' not in content_type:
            print(f"响应不是HTML，Content-Type: {content_type}")
            return None
        
        # 解析HTML
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # 打印部分HTML内容用于调试
        print(f"页面标题: {soup.title.string if soup.title else '无标题'}")
        print(f"页面长度: {len(response.content)} 字节")
        
        # 尝试多种方式查找图片元素
        print("\n尝试查找图片元素...")
        
        # 查找所有img标签
        img_elements = soup.find_all('img')
        print(f"找到 {len(img_elements)} 个img标签")
        if img_elements:
            for i, img in enumerate(img_elements[:3]):  # 只打印前3个
                print(f"img {i+1}: {img}")
            img_element = img_elements[1]
            print(f"选择的img元素: {img_element}")
            return img_element.get('src')
        
        return None
    except Exception as e:
        print(f"获取图片URL失败: {e}")
        return None

def update_poster_urls():
    """更新所有电影的海报URL"""
    movies = Movie.objects.all()
    total = movies.count()
    updated = 0
    failed_movies = []
    
    print(f"开始更新 {total} 部电影的海报URL...")
    
    for i, movie in enumerate(movies, 1):
        print(f"处理第 {i}/{total} 部电影: {movie.title}")
        
        # 获取IMDb媒体查看器URL
        media_viewer_url = movie.poster_url
        
        # 从媒体查看器页面提取图片URL
        image_url = get_image_url_from_imdb_media_viewer(media_viewer_url)
        
        if image_url:
            # 更新电影的海报URL
            movie.poster_url = image_url
            movie.save()
            updated += 1
            print(f"  已更新海报URL: {image_url}")
        else:
            print(f"  无法获取海报URL")
            failed_movies.append(movie.title)
    
    print(f"更新完成！共更新了 {updated} 部电影的海报URL")
    
    if failed_movies:
        print(f"\n以下 {len(failed_movies)} 部电影的海报URL更新失败:")
        for movie_title in failed_movies:
            print(f"- {movie_title}")
    else:
        print("\n所有电影的海报URL都更新成功！")

if __name__ == "__main__":
    update_poster_urls()
