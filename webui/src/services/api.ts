/**
 * API服务模块
 * 提供与后端API的交互功能
 * 始终使用「当前页面所在 host + 8002」作为后端地址，与前端同源规避跨域：
 * - 访问 http://localhost:5173 时请求 http://localhost:8002
 * - 访问生产环境时自动使用对应的生产环境后端地址
 */
import { generateSignatureHeaders } from '../utils/signature';

const API_BASE_URL =
  typeof window !== 'undefined'
    ? `${window.location.protocol}//${window.location.hostname}:8002`
    : 'http://localhost:8002';

export interface ApiResponse<T> {
  code: number;
  msg: string;
  data: T;
}

export interface NewsData {
  twitter: TwitterItem[];
  youtube: YouTubeItem[];
  arxiv: ArxivItem[];
  reddit: RedditItem[];
}

export interface RedditItem {
  id: number;
  link: string;
  pubdate: string;
  author: string;
  title: string | null;
  title_cn: string | null;
  description: string | null;
  summary_cn: string | null;
}

export interface TwitterItem {
  id: number;
  link: string;
  pubdate: string;
  author: string;
  category: string | null;
  score: number | null;
  source_reliability: number | null;
  information_completeness: number | null;
  information_quality: number | null;
  concern: string | null;
  title_cn: string | null;
  summary_cn: string | null;
}

export interface YouTubeItem {
  id: number;
  link: string;
  pub_date: string;
  author: string;
  title_cn: string | null;
  description_cn: string | null;
  summary: string | null;
}

export interface ArxivItem {
  id: number;
  link: string;
  pubdate: string;
  author: string;
  link_pdf: string;
  category: string | null;
  title_cn: string | null;
  description_cn: string | null;
}

/**
 * 获取首页数据（今日+昨日）
 */
export async function getHomeData(): Promise<NewsData> {
  try {
    // 生成签名头
    const signatureHeaders = generateSignatureHeaders();
    
    const response = await fetch(`${API_BASE_URL}/home`, {
      headers: {
        ...signatureHeaders,
        'Content-Type': 'application/json',
      },
    });
    if (!response.ok) {
      console.error(`HTTP错误: ${response.status} ${response.statusText}`);
      return {
        twitter: [],
        youtube: [],
        arxiv: [],
        reddit: []
      };
    }
    const data = await response.json();
    console.log('API响应数据:', data);
    
    // /home接口可能返回两种格式：
    // 1. 直接数据格式：{ twitter: [], youtube: [], arxiv: [] }（从Redis获取）
    // 2. 包装格式：{ code: 200, msg: "success", data: { twitter: [], youtube: [], arxiv: [] } }（从数据库获取或错误）
    
    if (data.code !== undefined) {
      // 包装格式
      if (data.code === 200 && data.data) {
        return {
          twitter: data.data.twitter || [],
          youtube: data.data.youtube || [],
          arxiv: data.data.arxiv || [],
          reddit: data.data.reddit || []
        };
      }
      console.error('API返回错误:', data.msg);
      return {
        twitter: [],
        youtube: [],
        arxiv: [],
        reddit: []
      };
    } else {
      // 直接返回数据格式（正常情况）
      return {
        twitter: Array.isArray(data.twitter) ? data.twitter : [],
        youtube: Array.isArray(data.youtube) ? data.youtube : [],
        arxiv: Array.isArray(data.arxiv) ? data.arxiv : [],
        reddit: Array.isArray(data.reddit) ? data.reddit : []
      };
    }
  } catch (error) {
    console.error('获取首页数据失败:', error);
    // 返回空数据而不是抛出错误，避免页面崩溃
    return {
      twitter: [],
      youtube: [],
      arxiv: [],
      reddit: []
    };
  }
}

/**
 * 根据日期获取数据
 * @param date 日期字符串，格式为MMDD（如0126）
 */
export async function getDataByDate(date: string): Promise<NewsData> {
  try {
    // 生成签名头
    const signatureHeaders = generateSignatureHeaders();
    
    const response = await fetch(`${API_BASE_URL}/getdata?date=${date}`, {
      headers: {
        ...signatureHeaders,
        'Content-Type': 'application/json',
      },
    });
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    const data: ApiResponse<NewsData> = await response.json();
    console.log('API响应数据:', data);
    
    if (data.code === 200) {
      return data.data;
    }
    throw new Error(data.msg || '获取数据失败');
  } catch (error) {
    console.error('获取日期数据失败:', error);
    // 返回空数据而不是抛出错误
    return {
      twitter: [],
      youtube: [],
      arxiv: [],
      reddit: []
    };
  }
}

export interface SummaryData {
  twitter: string | null;
  youtube: string | null;
  arxiv: string | null;
  reddit: string | null;
}

/**
 * 获取首页总结数据（基于今日+昨日数据，从Redis缓存获取）
 */
export async function getHomeSummaries(): Promise<SummaryData> {
  try {
    // 生成签名头
    const signatureHeaders = generateSignatureHeaders();
    
    const response = await fetch(`${API_BASE_URL}/home/summaries`, {
      headers: {
        ...signatureHeaders,
        'Content-Type': 'application/json',
      },
    });
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    const data: ApiResponse<SummaryData> = await response.json();
    console.log('首页总结 API响应数据:', data);
    
    if (data.code === 200) {
      return data.data;
    }
    throw new Error(data.msg || '获取首页总结失败');
  } catch (error) {
    console.error('获取首页总结数据失败:', error);
    return {
      twitter: null,
      youtube: null,
      arxiv: null,
      reddit: null
    };
  }
}

/**
 * 根据日期获取summary数据
 * @param date 日期字符串，格式为MMDD（如0126）或YYYY-MM-DD（如2026-01-26）
 */
export async function getSummaryByDate(date: string): Promise<SummaryData> {
  try {
    // 生成签名头
    const signatureHeaders = generateSignatureHeaders();
    
    const response = await fetch(`${API_BASE_URL}/summary?date=${date}`, {
      headers: {
        ...signatureHeaders,
        'Content-Type': 'application/json',
      },
    });
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    const data: ApiResponse<SummaryData> = await response.json();
    console.log('Summary API响应数据:', data);
    
    if (data.code === 200) {
      return data.data;
    }
    throw new Error(data.msg || '获取summary失败');
  } catch (error) {
    console.error('获取summary数据失败:', error);
    return {
      twitter: null,
      youtube: null,
      arxiv: null,
      reddit: null
    };
  }
}

/** Discussion 热点分析流式响应阶段 */
export type DiscussionStage = 'collecting' | 'analyzing' | 'result' | 'error';

/**
 * 调用 Discussion 热点分析接口（流式），按阶段回调并返回最终文本
 */
export async function streamDiscussionAnalyze(
  query: string,
  onStage?: (stage: DiscussionStage) => void
): Promise<{ text: string }> {
  const signatureHeaders = generateSignatureHeaders();
  const response = await fetch(`${API_BASE_URL}/discussion/analyze`, {
    method: 'POST',
    headers: {
      ...signatureHeaders,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ query: query.trim() }),
  });
  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error((err as { msg?: string }).msg || `请求失败: ${response.status}`);
  }
  const reader = response.body?.getReader();
  if (!reader) throw new Error('无响应流');
  const decoder = new TextDecoder();
  let buffer = '';
  let resultText = '';
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop() ?? '';
    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed) continue;
      try {
        const data = JSON.parse(trimmed) as { stage: DiscussionStage; text?: string; msg?: string };
        onStage?.(data.stage);
        if (data.stage === 'result' && data.text != null) resultText = data.text;
        if (data.stage === 'error') throw new Error(data.msg || '分析失败');
      } catch (e) {
        if (e instanceof SyntaxError) continue;
        throw e;
      }
    }
  }
  if (!resultText) throw new Error('未返回分析结果');
  return { text: resultText };
}