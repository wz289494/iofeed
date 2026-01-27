// 类型定义已迁移到 services/api.ts，这里保留兼容性导出
export type { TwitterItem, YouTubeItem, ArxivItem, NewsData } from '@/services/api';

export type SourceType = 'all' | 'twitter' | 'youtube' | 'arxiv';
