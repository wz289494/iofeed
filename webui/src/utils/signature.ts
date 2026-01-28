/**
 * 请求签名工具模块
 * 生成基于时间戳和MD5的请求签名
 * 
 * 注意：需要安装 crypto-js 库
 * npm install crypto-js @types/crypto-js
 */

import CryptoJS from 'crypto-js';

// 签名密钥（与后端保持一致）
const SIGNATURE_SECRET = 'IOFeed';

/**
 * 生成请求签名
 * @param secretKey 签名密钥，默认使用 SIGNATURE_SECRET
 * @returns 包含时间戳和签名的对象
 */
export function generateSignature(secretKey: string = SIGNATURE_SECRET): { timestamp: number; signature: string } {
  // 获取当前时间戳（秒）
  const timestamp = Math.floor(Date.now() / 1000);
  
  // 拼接时间戳和密钥
  const signString = `${timestamp}${secretKey}`;
  
  // 计算MD5
  const signature = CryptoJS.MD5(signString).toString();
  
  return {
    timestamp,
    signature
  };
}

/**
 * 生成请求头（包含签名信息）
 * @param secretKey 签名密钥
 * @returns 包含签名头的对象
 */
export function generateSignatureHeaders(secretKey: string = SIGNATURE_SECRET): Record<string, string> {
  const { timestamp, signature } = generateSignature(secretKey);
  
  return {
    'X-Timestamp': timestamp.toString(),
    'X-Signature': signature
  };
}
