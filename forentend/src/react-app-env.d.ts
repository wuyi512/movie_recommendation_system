/// <reference types="react-scripts" />
// jest-dom v6+ 默认入口类型改用 @jest/expect module augmentation（jest 29+），
// 而 CRA 5 内置的 jest 27/28 仍使用老的 namespace jest 扩展。
// 这里直接显式引入 jest-dom 提供的老版本类型文件，使 toBeInTheDocument 等 matchers 在全局 expect 上可见。
/// <reference path="../node_modules/@testing-library/jest-dom/types/jest.d.ts" />
