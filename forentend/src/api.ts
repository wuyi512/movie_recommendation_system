import { Movie } from './types';

// 后端 API 基地址
const API_BASE = 'http://localhost:8080';

// 海报图片完整 URL：img_path 形如 "posters/0211_F1 The Movie.jpg"
export function getPosterUrl(imgPath: string | null): string | undefined {
  if (!imgPath) return undefined;
  // img_path 已含 "posters/" 前缀，encodeURI 处理空格和特殊字符
  return `${API_BASE}/${encodeURI(imgPath)}`;
}

// 分页获取电影列表
export async function fetchMovies(page: number, pageSize: number): Promise<Movie[]> {
  const res = await fetch(
    `${API_BASE}/api/movies/list?page=${page}&page_size=${pageSize}`
  );
  if (!res.ok) throw new Error(`获取电影列表失败: ${res.status}`);
  return res.json();
}

// 根据关键词推荐电影
export async function fetchRecommendations(
  query: string,
  nResults: number = 10
): Promise<Movie[]> {
  const res = await fetch(
    `${API_BASE}/api/recommend/keywords?query=${encodeURIComponent(query)}&n_results=${nResults}`
  );
  if (!res.ok) throw new Error(`推荐请求失败: ${res.status}`);
  return res.json();
}
