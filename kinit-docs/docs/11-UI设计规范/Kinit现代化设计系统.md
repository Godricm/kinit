# Kinit 现代化设计系统

## 概述

本文档定义了 Kinit 平台的现代化设计系统，用于统一全平台的视觉风格和交互体验。

---

## 🎨 色彩系统

### 主题渐变色

#### 1. **紫色渐变**（主题色）
```scss
background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
```
**用途**：
- 主要按钮
- 页面图标背景
- 重要提示
- 进度条

#### 2. **粉红渐变**（文档/内容）
```scss
background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
```
**用途**：
- 文档统计
- 内容相关图标
- 创作类功能

#### 3. **蓝色渐变**（数据/分析）
```scss
background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
```
**用途**：
- 数据统计
- 分析功能
- 数字展示

#### 4. **橙色渐变**（警告/提醒）
```scss
background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
```
**用途**：
- 警告提示
- 待处理项
- 重要通知

#### 5. **绿色渐变**（成功/完成）
```scss
background: linear-gradient(135deg, #00f260 0%, #0575e6 100%);
```
**用途**：
- 成功状态
- 完成标识
- 积极反馈

---

### 中性色

```scss
// 文本色
$text-primary: #111827;     // 标题、重要文本
$text-secondary: #6b7280;   // 副标题、说明文字
$text-tertiary: #9ca3af;    // 辅助文字、时间戳
$text-placeholder: #d1d5db; // 占位符、禁用状态

// 背景色
$bg-primary: #ffffff;       // 主背景（卡片、弹窗）
$bg-secondary: #f9fafb;     // 次级背景
$bg-tertiary: #f3f4f6;      // 三级背景（悬停、选中）
$bg-page: #f8f9fb;          // 页面背景

// 边框色
$border-light: #f3f4f6;     // 浅边框
$border-base: #e5e7eb;      // 基础边框
$border-dark: #d1d5db;      // 深边框
```

---

## 📐 布局规范

### 间距系统

```scss
// 基础间距单位：4px
$spacing-xs: 4px;    // 极小间距
$spacing-sm: 8px;    // 小间距
$spacing-md: 12px;   // 中等间距
$spacing-lg: 16px;   // 大间距
$spacing-xl: 20px;   // 超大间距
$spacing-2xl: 24px;  // 2倍超大
$spacing-3xl: 32px;  // 3倍超大
$spacing-4xl: 40px;  // 4倍超大
```

### 圆角

```scss
$radius-sm: 8px;     // 小圆角（按钮、标签）
$radius-md: 10px;    // 中圆角（输入框）
$radius-lg: 12px;    // 大圆角（小卡片）
$radius-xl: 14px;    // 超大圆角（统计卡片）
$radius-2xl: 16px;   // 2倍超大（主卡片）
$radius-3xl: 18px;   // 3倍超大（图标容器）
```

### 阴影

```scss
// 卡片阴影
$shadow-sm: 0 2px 8px rgba(0, 0, 0, 0.05);
$shadow-md: 0 4px 12px rgba(0, 0, 0, 0.08);
$shadow-lg: 0 8px 20px rgba(0, 0, 0, 0.1);
$shadow-xl: 0 12px 24px rgba(0, 0, 0, 0.12);

// 按钮阴影
$shadow-primary: 0 4px 12px rgba(64, 158, 255, 0.25);
$shadow-primary-hover: 0 6px 16px rgba(64, 158, 255, 0.35);

// 渐变阴影
$shadow-gradient-purple: 0 8px 16px rgba(102, 126, 234, 0.25);
$shadow-gradient-pink: 0 8px 16px rgba(240, 147, 251, 0.25);
$shadow-gradient-blue: 0 8px 16px rgba(79, 172, 254, 0.25);
```

---

## ✨ 动画规范

### 缓动函数

```scss
// 标准缓动
$ease-standard: cubic-bezier(0.4, 0, 0.2, 1);

// 减速缓动（元素进入）
$ease-decelerate: cubic-bezier(0, 0, 0.2, 1);

// 加速缓动（元素离开）
$ease-accelerate: cubic-bezier(0.4, 0, 1, 1);

// 弹性缓动
$ease-bounce: cubic-bezier(0.68, -0.55, 0.265, 1.55);
```

### 动画时长

```scss
$duration-fast: 150ms;    // 快速（微交互）
$duration-base: 300ms;    // 标准（大多数动画）
$duration-slow: 500ms;    // 慢速（复杂动画）
$duration-slower: 800ms;  // 超慢（页面过渡）
```

### 常用动画

#### 1. **卡片悬停**
```scss
.card {
  transition: all 300ms cubic-bezier(0.4, 0, 0.2, 1);
  
  &:hover {
    transform: translateY(-4px);
    box-shadow: 0 12px 24px rgba(0, 0, 0, 0.1);
  }
}
```

#### 2. **图标缩放**
```scss
.icon-wrapper {
  transition: transform 300ms cubic-bezier(0.4, 0, 0.2, 1);
  
  &:hover {
    transform: scale(1.05);
  }
}
```

#### 3. **渐变条展开**
```scss
.gradient-bar {
  transform: scaleX(0);
  transform-origin: left;
  transition: transform 300ms ease;
  
  .card:hover & {
    transform: scaleX(1);
  }
}
```

---

## 🎯 组件规范

### 按钮

#### 主要按钮
```vue
<el-button type="primary" size="large" class="primary-btn">
  <el-icon><Plus /></el-icon>
  <span>操作</span>
</el-button>

<style>
.primary-btn {
  height: 44px;
  padding: 0 24px;
  border-radius: 10px;
  font-size: 15px;
  font-weight: 500;
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.25);
  transition: all 0.3s ease;

  &:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 16px rgba(64, 158, 255, 0.35);
  }
}
</style>
```

#### 次要按钮
```vue
<el-button size="large" class="secondary-btn">
  操作
</el-button>

<style>
.secondary-btn {
  height: 44px;
  padding: 0 20px;
  border-radius: 10px;
  border: 1px solid #e5e7eb;
  background: #ffffff;
  
  &:hover {
    border-color: #667eea;
    color: #667eea;
    background: #f9fafb;
  }
}
</style>
```

---

### 卡片

#### 基础卡片
```vue
<div class="modern-card">
  <!-- 顶部渐变条 -->
  <div class="card-gradient-bar"></div>
  
  <!-- 卡片内容 -->
  <div class="card-header">...</div>
  <div class="card-body">...</div>
  <div class="card-footer">...</div>
</div>

<style>
.modern-card {
  background: #ffffff;
  border: 1px solid #e5e7eb;
  border-radius: 16px;
  padding: 24px;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
  overflow: hidden;

  // 顶部渐变条
  &::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 4px;
    background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
    transform: scaleX(0);
    transform-origin: left;
    transition: transform 0.3s ease;
  }

  &:hover {
    transform: translateY(-4px);
    box-shadow: 0 12px 24px rgba(0, 0, 0, 0.1);
    border-color: #d1d5db;

    &::before {
      transform: scaleX(1);
    }
  }
}
</style>
```

#### 统计卡片
```vue
<div class="stat-card">
  <div class="stat-icon-wrapper gradient-purple">
    <el-icon><Icon /></el-icon>
  </div>
  <div class="stat-content">
    <div class="stat-value">123</div>
    <div class="stat-label">标签</div>
  </div>
</div>

<style>
.stat-card {
  background: linear-gradient(135deg, #f6f8fb 0%, #ffffff 100%);
  border: 1px solid #e5e7eb;
  border-radius: 14px;
  padding: 20px 24px;
  display: flex;
  align-items: center;
  gap: 16px;
  transition: all 0.3s ease;

  &:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.08);
  }

  .stat-icon-wrapper {
    width: 48px;
    height: 48px;
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    
    .el-icon {
      font-size: 24px;
      color: #ffffff;
    }

    &.gradient-purple {
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    }
  }

  .stat-value {
    font-size: 28px;
    font-weight: 700;
    color: #111827;
    letter-spacing: -0.5px;
  }

  .stat-label {
    font-size: 14px;
    color: #6b7280;
  }
}
</style>
```

---

### 表单组件

#### 搜索框
```vue
<el-input
  v-model="search"
  size="large"
  placeholder="搜索..."
  class="modern-search"
>
  <template #prefix>
    <el-icon><Search /></el-icon>
  </template>
</el-input>

<style>
.modern-search {
  :deep(.el-input__wrapper) {
    border-radius: 12px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
    border: 1px solid #e5e7eb;
    transition: all 0.3s ease;

    &:hover {
      border-color: #d1d5db;
    }

    &.is-focus {
      border-color: #667eea;
      box-shadow: 0 4px 12px rgba(102, 126, 234, 0.15);
    }
  }
}
</style>
```

#### 下拉选择
```vue
<el-select
  v-model="value"
  size="large"
  class="modern-select"
>
  <el-option label="选项" value="value" />
</el-select>

<style>
.modern-select {
  :deep(.el-input__wrapper) {
    border-radius: 12px;
    border: 1px solid #e5e7eb;
    transition: all 0.3s ease;

    &:hover {
      border-color: #d1d5db;
    }
  }
}
</style>
```

---

## 📱 响应式规范

### 断点

```scss
$breakpoint-sm: 768px;   // 手机
$breakpoint-md: 1024px;  // 平板
$breakpoint-lg: 1440px;  // 桌面
$breakpoint-xl: 1920px;  // 大屏
```

### 网格布局

```scss
.grid-layout {
  display: grid;
  gap: 24px;

  // 手机：1列
  @media (max-width: 767px) {
    grid-template-columns: 1fr;
    gap: 16px;
  }

  // 平板：2列
  @media (min-width: 768px) and (max-width: 1023px) {
    grid-template-columns: repeat(2, 1fr);
    gap: 20px;
  }

  // 小屏桌面：3列
  @media (min-width: 1024px) and (max-width: 1439px) {
    grid-template-columns: repeat(3, 1fr);
  }

  // 大屏桌面：4列
  @media (min-width: 1440px) {
    grid-template-columns: repeat(4, 1fr);
  }
}
```

---

## 🎨 图标规范

### 图标容器

```scss
.icon-wrapper {
  width: 56px;
  height: 56px;
  border-radius: 16px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 8px 16px rgba(102, 126, 234, 0.25);
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);

  &:hover {
    transform: scale(1.05);
  }

  .icon {
    font-size: 28px;
    color: #ffffff;
  }
}
```

### 图标尺寸

```scss
$icon-xs: 14px;   // 极小（辅助文字旁）
$icon-sm: 16px;   // 小（按钮、标签）
$icon-md: 18px;   // 中（卡片内）
$icon-lg: 22px;   // 大（卡片头部）
$icon-xl: 24px;   // 超大（统计图标）
$icon-2xl: 28px;  // 2倍超大（页面图标）
$icon-3xl: 36px;  // 3倍超大（创建卡片）
```

---

## 📝 排版规范

### 字体大小

```scss
$font-xs: 12px;   // 时间戳、辅助文字
$font-sm: 14px;   // 正文、说明
$font-md: 15px;   // 按钮文字
$font-lg: 16px;   // 卡片标题
$font-xl: 18px;   // 次级标题
$font-2xl: 24px;  // 页面标题
$font-3xl: 28px;  // 统计数字
$font-4xl: 32px;  // 大标题
```

### 字重

```scss
$font-normal: 400;    // 正文
$font-medium: 500;    // 按钮、标签
$font-semibold: 600;  // 标题
$font-bold: 700;      // 数字、强调
```

### 行高

```scss
$line-height-tight: 1;     // 数字、标题
$line-height-normal: 1.4;  // 短文本
$line-height-relaxed: 1.6; // 段落
$line-height-loose: 1.8;   // 长文本
```

---

## 🚀 使用示例

### 完整页面结构

```vue
<template>
  <div class="modern-page">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-top">
        <div class="header-left">
          <div class="icon-wrapper">
            <el-icon class="page-icon"><Icon /></el-icon>
          </div>
          <div class="title-group">
            <h1 class="page-title">页面标题</h1>
            <p class="page-subtitle">页面描述</p>
          </div>
        </div>
        <div class="header-actions">
          <el-button type="primary" size="large" class="create-btn">
            <el-icon><Plus /></el-icon>
            <span>新建</span>
          </el-button>
        </div>
      </div>

      <!-- 统计卡片 -->
      <div class="stats-overview">
        <div class="stat-card">...</div>
        <div class="stat-card">...</div>
        <div class="stat-card">...</div>
      </div>
    </div>

    <!-- 筛选区域 -->
    <div class="filter-section">
      <div class="search-wrapper">
        <el-input />
      </div>
      <div class="filter-group">
        <el-select />
        <el-select />
      </div>
    </div>

    <!-- 内容区域 -->
    <div class="content-section">
      <div class="grid-layout">
        <!-- 卡片 -->
      </div>
    </div>

    <!-- 分页 -->
    <div class="pagination-wrapper">
      <el-pagination />
    </div>
  </div>
</template>

<style scoped lang="scss">
.modern-page {
  min-height: 100vh;
  background: linear-gradient(180deg, #f8f9fb 0%, #ffffff 100%);
  
  .page-header {
    background: #ffffff;
    border-bottom: 1px solid #e5e7eb;
    padding: 32px 40px;
    margin-bottom: 32px;
  }

  .filter-section {
    display: flex;
    gap: 16px;
    padding: 0 40px;
    margin-bottom: 32px;
  }

  .content-section {
    padding: 0 40px 40px;
  }

  .pagination-wrapper {
    display: flex;
    justify-content: center;
    padding: 32px 40px;
  }
}
</style>
```

---

## 📦 实施步骤

### 1. **创建 SCSS 变量文件**

`src/styles/variables.scss`

### 2. **创建 Mixins**

`src/styles/mixins.scss`

### 3. **逐步迁移页面**

优先级：
1. ✅ 知识库列表（已完成）
2. ⏳ LLM 应用列表
3. ⏳ LLM 提供商管理
4. ⏳ LLM 模型管理
5. ⏳ 其他页面

---

## 🎯 质量标准

### 必须达到的标准

- ✅ 使用统一的色彩系统
- ✅ 遵循间距和圆角规范
- ✅ 所有交互都有动画反馈
- ✅ 完整的响应式适配
- ✅ 一致的阴影和渐变
- ✅ 无障碍性支持

---

## 🔄 维护和更新

### 更新流程

1. **提出设计需求** → 设计评审
2. **更新设计规范** → 团队审核
3. **实施到项目** → 代码审查
4. **文档同步** → 发布通知

### 版本记录

- **v1.0** (2026-01-12) - 初始版本，基于知识库列表重新设计

---

## 📚 参考资源

### 设计灵感
- [Notion](https://notion.so) - 卡片式布局
- [Dify](https://dify.ai) - AI 应用设计
- [Linear](https://linear.app) - 现代化动画
- [Stripe](https://stripe.com) - 渐变色系统

### 技术文档
- [Element Plus](https://element-plus.org)
- [CSS Tricks](https://css-tricks.com)
- [Can I Use](https://caniuse.com)

---

**设计系统是活的文档，会随着项目演进不断更新和完善。** 🎨

