// 后端 API 返回的数据类型定义

export interface Tag {
  id: number;
  name: string;
}

export interface Movie {
  id: number;
  title: string;
  director: string;
  actor: string;
  img_path: string | null;
  tags: Tag[] | null;
  description: string | null;
  summary: string | null;
}
