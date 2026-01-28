/**
 * 常量定义
 */

// Twitter分类顺序和颜色
export const TWITTER_CATEGORIES = [
  '模型更新',
  '应用产品',
  '技术报告',
  '资本市场',
  '前沿观点',
  '趣味分享'
] as const;

export const TWITTER_CATEGORY_COLORS: Record<string, string> = {
  '模型更新': 'bg-blue-100 text-blue-800 border-blue-200',
  '应用产品': 'bg-green-100 text-green-800 border-green-200',
  '技术报告': 'bg-purple-100 text-purple-800 border-purple-200',
  '资本市场': 'bg-yellow-100 text-yellow-800 border-yellow-200',
  '前沿观点': 'bg-pink-100 text-pink-800 border-pink-200',
  '趣味分享': 'bg-orange-100 text-orange-800 border-orange-200',
};

// arXiv分类映射（从后端category到前端显示分类）
export const ARXIV_CATEGORY_MAP: Record<string, string> = {
  'cs.SE': '垂直领域实践',
  'cs.DC': '基础架构与预训练',
  'cs.LG': '能力增强工程',
  'cs.DB': '垂直领域实践',
  'cs.CL': '能力增强工程',
  'cs.PL': '垂直领域实践',
  'cs.AI': '能力增强工程',
  'cs.MA': '能力增强工程',
  'cs.IR': '能力增强工程',
  'cs.OS': '基础架构与预训练',
  'cs.CV': '能力增强工程',
  'cs.HC': '垂直领域实践',
  'cs.CY': '垂直领域实践',
  'cs.CR': '伦理偏见与安全审核',
};

// arXiv分类顺序和颜色
export const ARXIV_CATEGORIES = [
  '基础架构与预训练',
  '推理加速与压缩',
  '模型对齐与微调',
  '能力增强工程',
  '基于LLM的框架及应用',
  '垂直领域实践',
  '评测基准与数据集',
  '伦理偏见与安全审核',
] as const;

export const ARXIV_CATEGORY_COLORS: Record<string, string> = {
  '基础架构与预训练': 'bg-indigo-100 text-indigo-800 border-indigo-200',
  '推理加速与压缩': 'bg-cyan-100 text-cyan-800 border-cyan-200',
  '模型对齐与微调': 'bg-teal-100 text-teal-800 border-teal-200',
  '能力增强工程': 'bg-emerald-100 text-emerald-800 border-emerald-200',
  '基于LLM的框架及应用': 'bg-lime-100 text-lime-800 border-lime-200',
  '垂直领域实践': 'bg-amber-100 text-amber-800 border-amber-200',
  '评测基准与数据集': 'bg-violet-100 text-violet-800 border-violet-200',
  '伦理偏见与安全审核': 'bg-rose-100 text-rose-800 border-rose-200',
};

/**
 * 将arXiv的category映射到显示分类
 * 支持两种格式：
 * 1. 原始格式（如cs.AI）-> 映射到中文分类名
 * 2. 中文分类名（如"基础架构与预训练"）-> 直接使用
 * 如果category为null或不在映射表中，返回null（不显示标签）
 */
export function mapArxivCategory(category: string | null): string | null {
  if (!category) return null;
  
  // 如果已经是中文分类名（在ARXIV_CATEGORIES中），直接返回
  if (ARXIV_CATEGORIES.includes(category as any)) {
    return category;
  }
  
  // 否则尝试从映射表转换（cs.AI -> 中文分类名）
  return ARXIV_CATEGORY_MAP[category] || null;
}
