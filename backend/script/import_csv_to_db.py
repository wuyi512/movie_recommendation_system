# =============================================================================
# 标准库导入
# =============================================================================
import csv
import os
import sqlite3
import time
import re
import sys
from utils import *
from config import logger
from utils import get_project_root

# =============================================================================
# 第三方库导入（可选依赖，缺失时降级处理）
# =============================================================================
# requests: 用于 HTTP 请求下载海报图片
try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

# selenium: 用于模拟浏览器从 IMDb 页面提取海报 URL
try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import TimeoutException, NoSuchElementException
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False

# webdriver-manager: 自动管理 ChromeDriver 版本，无需手动安装
try:
    from webdriver_manager.chrome import ChromeDriverManager
    WDM_AVAILABLE = True
except ImportError:
    WDM_AVAILABLE = False

# =============================================================================
# 路径与常量配置
# =============================================================================
# 项目根目录（通过 utils 模块获取）
PROJECT_ROOT = get_project_root()
# 数据文件目录（存放 CSV 源文件）
DATA_PATH = os.path.join(str(PROJECT_ROOT), 'data')
# 数据库目录（存放 SQLite 数据库和海报图片）
DATABASE_DIR = os.path.join(str(PROJECT_ROOT), 'database')
# 海报图片本地存储目录
POSTERS_DIR = os.path.join(DATABASE_DIR, 'posters')
# SQLite 数据库文件路径
DATABASE_PATH = os.path.join(DATABASE_DIR, 'movie_recommendation.db')
# 默认的 CSV 数据文件名
CSV_FILENAME = "imdb-top-rated-movies-user-rated.csv"

# HTTP 请求头，模拟浏览器访问 IMDb
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept-Language': 'en-US,en;q=0.9',
}


def init_database():
    """初始化数据库，创建表结构"""
    os.makedirs(DATABASE_DIR, exist_ok=True)
    os.makedirs(POSTERS_DIR, exist_ok=True)

    conn = sqlite3.connect(DATABASE_PATH, timeout=30)
    conn.execute("PRAGMA busy_timeout=30000")
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS movies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rank INTEGER UNIQUE NOT NULL,
            title TEXT NOT NULL,
            imdb_rating REAL,
            votes TEXT,
            poster_url TEXT,
            poster_local_path TEXT,
            video_url TEXT,
            meta_score REAL,
            director TEXT,
            description TEXT,
            writers TEXT,
            stars TEXT,
            summary TEXT,
            worldwide_gross TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS movie_tags (
            movie_id INTEGER,
            tag_id INTEGER,
            PRIMARY KEY (movie_id, tag_id),
            FOREIGN KEY (movie_id) REFERENCES movies (id) ON DELETE CASCADE,
            FOREIGN KEY (tag_id) REFERENCES tags (id) ON DELETE CASCADE
        )
    ''')

    # 兼容旧表：若缺少 poster_local_path 列则补上
    cursor.execute("PRAGMA table_info(movies)")
    existing_columns = {row[1] for row in cursor.fetchall()}
    if 'poster_local_path' not in existing_columns:
        cursor.execute("ALTER TABLE movies ADD COLUMN poster_local_path TEXT")

    conn.commit()
    return conn


def create_driver():
    """创建无头Chrome浏览器实例"""
    options = Options()
    # 无头模式：不显示浏览器窗口，后台运行
    options.add_argument('--headless')
    # Linux 服务器环境下需要的安全参数
    options.add_argument('--no-sandbox')
    # 禁用 /dev/shm（共享内存），避免 Docker 等容器环境下内存不足
    options.add_argument('--disable-dev-shm-usage')
    # 禁用 GPU 加速，减少资源消耗
    options.add_argument('--disable-gpu')
    # 设置浏览器窗口大小，影响页面渲染
    options.add_argument('--window-size=1920,1080')
    # 设置浏览器语言为英文
    options.add_argument('--lang=en-US')
    # 自定义 User-Agent
    options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    # 禁用自动化检测标志，避免被网站识别为爬虫
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_experimental_option("excludeSwitches", ["enable-automation"])

    # 如果 webdriver-manager 可用，自动下载匹配的 ChromeDriver
    if WDM_AVAILABLE:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
    else:
        driver = webdriver.Chrome(options=options)

    # 设置页面加载超时时间为 60 秒
    driver.set_page_load_timeout(60)
    return driver


def extract_poster_url_with_selenium(driver, mediaviewer_url, max_retries=2):
    """用Selenium从IMDb mediaviewer页面提取实际的海报图片URL，带重试"""
    for attempt in range(max_retries + 1):
        try:
            driver.get(mediaviewer_url)
            time.sleep(2)

            # 优先从 og:image meta 标签提取
            try:
                og_image = driver.find_element(By.XPATH, '//meta[@property="og:image"]')
                content = og_image.get_attribute('content')
                if content and 'm.media-amazon.com' in content:
                    return content
            except NoSuchElementException:
                pass

            # 从 img 标签提取
            imgs = driver.find_elements(By.TAG_NAME, 'img')
            for img in imgs:
                src = img.get_attribute('src') or ''
                if 'm.media-amazon.com' in src and ('MV5' in src or 'images/M' in src):
                    return src

            return None
        except TimeoutException:
            logger.info(f"  超时 (尝试 {attempt + 1}/{max_retries + 1})")
            if attempt < max_retries:
                # 超时后浏览器可能卡住，尝试加载空白页恢复
                try:
                    driver.get('about:blank')
                    time.sleep(1)
                except:
                    pass
                continue
            return 'TIMEOUT'
        except Exception as e:
            print(f"  Selenium提取失败: {e}")
            if attempt < max_retries:
                time.sleep(2)
                continue
            return None


def download_poster(img_url, save_path):
    """用requests下载海报图片到本地"""
    if not REQUESTS_AVAILABLE or not img_url:
        return False

    try:
        response = requests.get(img_url, headers=HEADERS, timeout=30)
        response.raise_for_status()
        with open(save_path, 'wb') as f:
            f.write(response.content)
        return True
    except Exception as e:
        print(f"  下载海报失败: {e}")
        return False


def get_safe_filename(title, rank):
    """生成安全的文件名"""
    title = re.sub(r'[<>:"/\\|?*]', '', title)
    title = title.strip()[:100]
    return f"{rank:04d}_{title}.jpg"


def import_movies_from_csv(csv_file, download_posters=True, max_posters=None, posters_only=False):
    """从CSV文件导入电影数据到SQLite数据库

    参数:
        csv_file: CSV 文件路径
        download_posters: 是否下载海报图片
        max_posters: 最大海报下载数量限制（None 表示不限制）
        posters_only: 是否只更新海报路径（跳过数据导入，仅更新已有记录的海报）
    """
    # 初始化数据库连接和表结构
    conn = init_database()
    cursor = conn.cursor()

    # 统计计数器
    success_count = 0
    fail_count = 0
    poster_success = 0
    poster_fail = 0
    poster_skipped = 0
    driver_restarts = 0

    # 启动 Selenium 浏览器驱动（用于海报抓取）
    driver = None
    if download_posters and SELENIUM_AVAILABLE:
        print("启动Chrome浏览器（无头模式）...")
        driver = create_driver()
        print("浏览器已启动")
    elif download_posters and not SELENIUM_AVAILABLE:
        print("警告：未安装selenium，海报下载功能不可用")
        print("安装命令：pip install selenium webdriver-manager")
        download_posters = False

    # 使用 utf-8-sig 编码打开 CSV（兼容带 BOM 的 UTF-8 文件）
    with open(csv_file, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)

        # 校验 CSV 文件是否有效
        if not reader.fieldnames:
            print("错误：CSV文件表头为空")
            conn.close()
            if driver:
                driver.quit()
            return

        # 检查必要字段是否齐全
        required_fields = ['Rank', 'Title', 'IMDb Rating']
        missing_fields = [field for field in required_fields if field not in reader.fieldnames]
        if missing_fields:
            logger.error(f"错误：CSV文件缺少必要字段: {missing_fields}")
            conn.close()
            if driver:
                driver.quit()
            return

        # 一次性读取所有行（便于获取总数）
        rows = list(reader)
        total = len(rows)
        logger.info(f"开始导入 {total} 部电影...")

        for idx, row in enumerate(rows, 1):
            try:
                # 获取电影基本信息
                title = row.get('Title', 'Unknown')
                rank = int(row['Rank']) if row.get('Rank') else None

                poster_url = row.get('Poster URL', '')
                poster_local_path = None

                # ---- 海报下载逻辑 ----
                if download_posters and driver and poster_url:
                    # 如果设置了最大海报数量限制，超出则跳过
                    if max_posters and (poster_success + poster_fail) >= max_posters:
                        poster_skipped += 1
                    else:
                        # 生成安全的文件名和本地保存路径
                        filename = get_safe_filename(title, rank)
                        save_path = os.path.join(POSTERS_DIR, filename)

                        # 如果海报已存在且非空，直接复用
                        if os.path.exists(save_path) and os.path.getsize(save_path) > 0:
                            poster_local_path = os.path.join('posters', filename).replace('\\', '/')
                            poster_success += 1
                        else:
                            # 使用 Selenium 从 IMDb 页面提取海报图片 URL
                            logger.info(f"[{idx}/{total}] 提取海报: {title}")
                            img_url = extract_poster_url_with_selenium(driver, poster_url)

                            # 超时后重启浏览器，避免后续请求全部失败
                            if img_url == 'TIMEOUT':
                                logger.info("  浏览器超时，重启中...")
                                try:
                                    driver.quit()
                                except:
                                    pass
                                driver = create_driver()
                                driver_restarts += 1
                                # 重启后重试一次
                                img_url = extract_poster_url_with_selenium(driver, poster_url, max_retries=0)
                                if img_url == 'TIMEOUT':
                                    img_url = None

                            # 下载海报到本地
                            if img_url:
                                if download_poster(img_url, save_path):
                                    poster_local_path = os.path.join('posters', filename).replace('\\', '/')
                                    poster_success += 1
                                    logger.info(f"  已保存: {filename}")
                                else:
                                    poster_fail += 1
                            else:
                                poster_fail += 1
                                logger.error(f"  未找到海报图片URL")

                # posters_only 模式：只更新数据库中已有记录的海报路径，不插入新数据
                if posters_only:
                    if poster_local_path:
                        cursor.execute('UPDATE movies SET poster_local_path=? WHERE rank=?',
                                     (poster_local_path, rank))
                        conn.commit()
                    success_count += 1
                    if idx % 50 == 0:
                        logger.info(f"进度: {idx}/{total}")
                    continue

                # ---- 数据字段处理 ----
                # Meta Score 字段：'-' 表示无数据，转为 None
                meta_score = row.get('Meta Score', '-')
                meta_score = float(meta_score) if meta_score and meta_score != '-' else None

                # Worldwide Gross 字段：'-' 表示无数据，转为 None
                worldwide_gross = row.get('Worldwide Gross', '-')
                worldwide_gross = worldwide_gross if worldwide_gross and worldwide_gross != '-' else None

                # IMDb 评分
                imdb_rating = float(row['IMDb Rating']) if row.get('IMDb Rating') else None

                # ---- 写入电影数据到数据库 ----
                cursor.execute('''
                    INSERT OR REPLACE INTO movies
                    (rank, title, imdb_rating, votes, poster_url, poster_local_path, video_url, meta_score,
                     director, description, writers, stars, summary, worldwide_gross)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    rank,
                    title,
                    imdb_rating,
                    row.get('Votes', ''),
                    poster_url,
                    poster_local_path,
                    row.get('Video URL', ''),
                    meta_score,
                    row.get('Director', ''),
                    row.get('Description', ''),
                    row.get('Writers', ''),
                    row.get('Stars', ''),
                    row.get('Summary', ''),
                    worldwide_gross
                ))

                # 获取刚插入的电影 ID（INSERT OR REPLACE 时 lastrowid 可能为空）
                movie_id = cursor.lastrowid
                if not movie_id:
                    cursor.execute('SELECT id FROM movies WHERE rank = ?', (rank,))
                    result = cursor.fetchone()
                    movie_id = result[0] if result else None

                # ---- 处理标签（Tags） ----
                if movie_id:
                    # Tags 字段格式：用逗号分隔的标签字符串，首尾可能有引号
                    tag_string = row.get('Tags', '').strip('"')
                    tag_list = [tag.strip() for tag in tag_string.split(',') if tag.strip()]

                    for tag_name in tag_list:
                        # 插入标签（如果不存在）
                        cursor.execute('INSERT OR IGNORE INTO tags (name) VALUES (?)', (tag_name,))
                        # 获取标签 ID
                        cursor.execute('SELECT id FROM tags WHERE name = ?', (tag_name,))
                        tag_result = cursor.fetchone()
                        if tag_result:
                            tag_id = tag_result[0]
                            # 建立电影与标签的关联
                            cursor.execute('INSERT OR IGNORE INTO movie_tags (movie_id, tag_id) VALUES (?, ?)',
                                         (movie_id, tag_id))

                success_count += 1
                conn.commit()
                # 每 50 条输出一次进度
                if idx % 50 == 0:
                    logger.info(f"进度: {idx}/{total}")

            except Exception as e:
                fail_count += 1
                logger.error(f"导入失败 ({row.get('Title', 'Unknown')}): {e}")

    # 最终提交所有未保存的数据
    conn.commit()

    # 关闭浏览器驱动
    if driver:
        driver.quit()

    # ---- 统计并输出最终结果 ----
    cursor.execute('SELECT COUNT(*) FROM movies')
    total_movies = cursor.fetchone()[0]
    cursor.execute('SELECT COUNT(*) FROM tags')
    total_tags = cursor.fetchone()[0]
    cursor.execute('SELECT COUNT(*) FROM movies WHERE poster_local_path IS NOT NULL')
    movies_with_poster = cursor.fetchone()[0]

    conn.close()

    logger.info(f"\n导入完成！")
    logger.info(f"电影数据 - 成功: {success_count} 部, 失败: {fail_count} 部")
    if download_posters:
        logger.info(f"海报下载 - 成功: {poster_success}, 失败: {poster_fail}, 跳过: {poster_skipped}")
        logger.info(f"浏览器重启次数: {driver_restarts}")
    logger.info(f"数据库中总计: {total_movies} 部电影, {total_tags} 个标签, {movies_with_poster} 部有本地海报")
    logger.info(f"数据库位置: {DATABASE_PATH}")
    logger.info(f"海报目录: {POSTERS_DIR}")


def import_movies():
    """主入口函数：解析命令行参数并调用导入逻辑

    支持的命令行参数：
        --no-posters        跳过海报下载
        --posters-only      只更新海报路径，不导入新数据
        --max-posters=N     最多下载 N 张海报
        --force             强制重新导入，即使数据库已有数据
    """
    # 构建 CSV 文件完整路径
    csv_file = os.path.join(DATA_PATH, CSV_FILENAME)

    if not os.path.exists(csv_file):
        logger.error(f"错误：找不到CSV文件: {csv_file}")
        return

    # 检查是否已有数据，避免重复导入
    force = '--force' in sys.argv
    if not force and os.path.exists(DATABASE_PATH):
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM movies")
        existing_count = cursor.fetchone()[0]
        conn.close()
        if existing_count > 0:
            logger.info(f"数据库已有 {existing_count} 部电影数据，跳过导入（使用 --force 强制重新导入）")
            return

    # 解析命令行参数
    download = '--no-posters' not in sys.argv
    posters_only = '--posters-only' in sys.argv
    max_p = None
    for arg in sys.argv:
        if arg.startswith('--max-posters='):
            try:
                max_p = int(arg.split('=')[1])
            except:
                pass

    import_movies_from_csv(csv_file, download_posters=download, max_posters=max_p, posters_only=posters_only)

if __name__ == "__main__":
    import_movies()