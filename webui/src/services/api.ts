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
}

export interface TwitterItem {
  id: number;
  link: string;
  pubdate: string;
  author: string;
  category: string | null;
  score: number | null;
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
        arxiv: []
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
          arxiv: data.data.arxiv || []
        };
      }
      console.error('API返回错误:', data.msg);
      return {
        twitter: [],
        youtube: [],
        arxiv: []
      };
    } else {
      // 直接返回数据格式（正常情况）
      return {
        twitter: Array.isArray(data.twitter) ? data.twitter : [],
        youtube: Array.isArray(data.youtube) ? data.youtube : [],
        arxiv: Array.isArray(data.arxiv) ? data.arxiv : []
      };
    }
  } catch (error) {
    console.error('获取首页数据失败:', error);
    // 返回空数据而不是抛出错误，避免页面崩溃
    return {
      twitter: [],
      youtube: [],
      arxiv: []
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
      arxiv: []
    };
  }
}
