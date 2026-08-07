import React from 'react';
import { render, screen } from '@testing-library/react';
import type { TestingLibraryMatchers } from '@testing-library/jest-dom/matchers';
import App from './App';

// jest-dom v6 默认只在 @jest/expect module augmentation 中扩展 matchers（jest 29+），
// 而 CRA 5 + @types/jest 27 的全局 expect() 走老的 namespace jest.Matchers 接口。
// 在此测试文件内就地扩展 namespace jest.Matchers，让 toBeInTheDocument 等可见。
declare global {
  namespace jest {
    interface Matchers<R = void, T = {}>
      extends TestingLibraryMatchers<
        ReturnType<typeof expect.stringContaining>,
        R
      > {}
  }
}

test('renders Movie Recommend page header and search box', () => {
  render(<App />);
  // Logo / 标题
  const logo = screen.getByRole('heading', { name: /movie recommend/i, level: 1 });
  expect(logo).toBeInTheDocument();
  // 搜索输入框
  const searchInput = screen.getByPlaceholderText(/输入关键词搜索电影/i);
  expect(searchInput).toBeInTheDocument();
});
