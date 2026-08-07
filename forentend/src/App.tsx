import React, { useState, useCallback, useEffect } from 'react';
import './App.css';
import { Movie } from './types';
import { fetchMovies, fetchRecommendations, getPosterUrl } from './api';

const PAGE_SIZE = 12;

// ---- 文本清洗（兜底，后端已处理；若缓存旧数据仍显示则前端兜底）----
function stripCsvQuotes(s: string | null): string | null {
  if (!s) return null;
  let s2 = s.trim();
  if (s2.length >= 2 && s2[0] === '"' && s2[s2.length - 1] === '"') {
    s2 = s2.slice(1, -1).trim();
  }
  return s2;
}
function cleanCriticReview(summary: string | null): string | null {
  let s = stripCsvQuotes(summary);
  if (!s) return null;
  // 去掉 summary 开头固定话术 "Reviewers say '片名' is ..."
  const m = s.match(/^\s*Reviewers\s+say\s+['"](.*?)['"]\s+is\s+/i);
  if (m) {
    s = s.slice(m[0].length);
    if (s && s[0] === s[0].toLowerCase()) {
      s = s[0].toUpperCase() + s.slice(1);
    }
  }
  return s.trim();
}
// 简介展示优先级：
// 1) description（电影剧情简介，所有电影都有）
// 2) 若剧情简介缺失，再回退到 summary（影评汇总，部分电影才有）
function getDisplayPlot(m: Movie): string | null {
  return stripCsvQuotes(m.description) || cleanCriticReview(m.summary);
}
// 影评聚合展示：只有清洗后 summary 存在时才返回
function getDisplayReview(m: Movie): string | null {
  return cleanCriticReview(m.summary);
}

function App() {
  const [movies, setMovies] = useState<Movie[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(1);
  const [searchQuery, setSearchQuery] = useState('');
  const [isSearchMode, setIsSearchMode] = useState(false);
  const [selectedMovie, setSelectedMovie] = useState<Movie | null>(null);

  // 加载电影列表（分页模式）
  const loadMovies = useCallback(async (p: number) => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchMovies(p, PAGE_SIZE);
      setMovies(data || []);
    } catch (e) {
      setError(e instanceof Error ? e.message : '加载失败');
    } finally {
      setLoading(false);
    }
  }, []);

  // 搜索推荐
  const handleSearch = useCallback(async () => {
    const q = searchQuery.trim();
    if (!q) return;
    setLoading(true);
    setError(null);
    setIsSearchMode(true);
    try {
      const data = await fetchRecommendations(q, 12);
      setMovies(data || []);
    } catch (e) {
      setError(e instanceof Error ? e.message : '搜索失败');
    } finally {
      setLoading(false);
    }
  }, [searchQuery]);

  // 回到列表模式
  const backToList = useCallback(() => {
    setIsSearchMode(false);
    setSearchQuery('');
    setPage(1);
    loadMovies(1);
  }, [loadMovies]);

  // 翻页
  const goPrevPage = () => {
    if (page <= 1) return;
    const newPage = page - 1;
    setPage(newPage);
    loadMovies(newPage);
  };
  const goNextPage = () => {
    const newPage = page + 1;
    setPage(newPage);
    loadMovies(newPage);
  };

  // 键盘回车搜索
  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') handleSearch();
  };

  // 首次加载
  useEffect(() => {
    loadMovies(1);
  }, [loadMovies]);

  return (
    <div className="app">
      {/* ===== Header ===== */}
      <header className="header">
        <div className="header-inner">
          <h1 className="logo" onClick={backToList}>
            Movie Recommend
          </h1>
          <div className="search-bar">
            <input
              type="text"
              className="search-input"
              placeholder="输入关键词搜索电影，如：科幻、动作、爱情…"
              value={searchQuery}
              onChange={e => setSearchQuery(e.target.value)}
              onKeyDown={handleKeyDown}
            />
            <button className="search-btn" onClick={handleSearch} disabled={loading}>
              搜索
            </button>
            {isSearchMode && (
              <button className="back-btn" onClick={backToList}>
                返回列表
              </button>
            )}
          </div>
        </div>
      </header>

      {/* ===== Content ===== */}
      <main className="content">
        {error && <div className="error-msg">{error}</div>}

        {loading && (
          <div className="loading">
            <div className="spinner" />
            <span>加载中…</span>
          </div>
        )}

        {!loading && !error && movies.length === 0 && (
          <div className="empty">暂无电影数据</div>
        )}

        {!loading && !error && movies.length > 0 && (
          <>
            <div className="movie-grid">
              {movies.map(movie => (
                <MovieCard
                  key={movie.id}
                  movie={movie}
                  onClick={() => setSelectedMovie(movie)}
                />
              ))}
            </div>

            {/* 分页（仅在列表模式显示） */}
            {!isSearchMode && (
              <div className="pagination">
                <button
                  className="page-btn"
                  onClick={goPrevPage}
                  disabled={page <= 1 || loading}
                >
                  上一页
                </button>
                <span className="page-info">第 {page} 页</span>
                <button
                  className="page-btn"
                  onClick={goNextPage}
                  disabled={movies.length < PAGE_SIZE || loading}
                >
                  下一页
                </button>
              </div>
            )}
          </>
        )}
      </main>

      {/* ===== Movie Detail Modal ===== */}
      {selectedMovie && (
        <MovieDetail movie={selectedMovie} onClose={() => setSelectedMovie(null)} />
      )}
    </div>
  );
}

// ===== Movie Card =====
function MovieCard({ movie, onClick }: { movie: Movie; onClick: () => void }) {
  const posterUrl = getPosterUrl(movie.img_path);

  return (
    <div className="movie-card" onClick={onClick}>
      <div className="poster-wrap">
        {posterUrl ? (
          <img
            src={posterUrl}
            alt={movie.title}
            className="poster"
            loading="lazy"
            onError={(e) => {
              (e.target as HTMLImageElement).style.display = 'none';
              const sib = (e.target as HTMLImageElement).nextElementSibling;
              if (sib) sib.classList.add('show');
            }}
          />
        ) : null}
        <div className="poster-placeholder">无海报</div>
      </div>
      <div className="card-body">
        <h3 className="card-title">{movie.title}</h3>
        <p className="card-director">{movie.director}</p>
        <div className="card-tags">
          {(movie.tags || []).slice(0, 3).map(tag => (
            <span key={tag.id} className="tag">{tag.name}</span>
          ))}
          {(movie.tags || []).length > 3 && (
            <span className="tag tag-more">+{movie.tags!.length - 3}</span>
          )}
        </div>
      </div>
    </div>
  );
}

// ===== Movie Detail Modal =====
function MovieDetail({ movie, onClose }: { movie: Movie; onClose: () => void }) {
  const posterUrl = getPosterUrl(movie.img_path);

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={e => e.stopPropagation()}>
        <button className="modal-close" onClick={onClose}>×</button>
        <div className="modal-content">
          <div className="modal-poster">
            {posterUrl ? (
              <img
                src={posterUrl}
                alt={movie.title}
                onError={(e) => {
                  (e.target as HTMLImageElement).style.display = 'none';
                  const sib = (e.target as HTMLImageElement).nextElementSibling;
                  if (sib) sib.classList.add('show');
                }}
              />
            ) : null}
            <div className="poster-placeholder large">无海报</div>
          </div>
          <div className="modal-info">
            <h2>{movie.title}</h2>
            <div className="info-row">
              <span className="info-label">导演</span>
              <span>{movie.director}</span>
            </div>
            <div className="info-row">
              <span className="info-label">主演</span>
              <span>{movie.actor}</span>
            </div>
            <div className="info-row">
              <span className="info-label">标签</span>
              <div className="tag-list">
                {(movie.tags || []).map(tag => (
                  <span key={tag.id} className="tag">{tag.name}</span>
                ))}
              </div>
            </div>
            {(() => {
              const plot = getDisplayPlot(movie);
              const review = getDisplayReview(movie);
              // 剧情 + 影评分两块独立显示，剧情优先、影评有则展示
              const blocks: { label: string; text: string }[] = [];
              if (plot) blocks.push({ label: '剧情', text: plot });
              // 剧情里已经兜底展示过 summary 时，影评块就不要再重复（判断 review !== plot）
              if (review && review !== plot) blocks.push({ label: '影评', text: review });
              return blocks.map(b => (
                <div key={b.label} className="info-row desc-row">
                  <span className="info-label">{b.label}</span>
                  <div className="desc-text">{b.text}</div>
                </div>
              ));
            })()}
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
