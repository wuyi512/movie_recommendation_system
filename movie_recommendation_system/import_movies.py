import csv
import os
import django

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'movie_recommendation_system.settings')
django.setup()

from movie.models import Movie, Tag

def import_movies_from_csv(csv_file):
    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # 处理meta_score和worldwide_gross的空值
            meta_score = row['Meta Score'] if row['Meta Score'] != '-' else None
            worldwide_gross = row['Worldwide Gross'] if row['Worldwide Gross'] != '-' else None
            
            # 创建电影对象
            movie = Movie(
                rank=int(row['Rank']),
                title=row['Title'],
                imdb_rating=float(row['IMDb Rating']),
                votes=row['Votes'],
                poster_url=row['Poster URL'],
                video_url=row['Video URL'],
                meta_score=float(meta_score) if meta_score else None,
                director=row['Director'],
                description=row['Description'],
                writers=row['Writers'],
                stars=row['Stars'],
                summary=row['Summary'],
                worldwide_gross=worldwide_gross
            )
            movie.save()
            
            # 处理标签
            tag_string = row['Tags'].strip('"')
            tag_list = [tag.strip() for tag in tag_string.split(',')]
            for tag_name in tag_list:
                if tag_name:
                    tag, created = Tag.objects.get_or_create(name=tag_name)
                    movie.tags.add(tag)
            
            print(f"导入电影: {row['Title']}")

if __name__ == "__main__":
    path = os.path.dirname(os.path.abspath(__file__))
    csv_file = os.path.join(path, "../imdb-top-rated-movies-user-rated.csv")
    import_movies_from_csv(csv_file)
    print("电影数据导入完成！")