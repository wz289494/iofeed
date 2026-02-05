import { ExternalLink, Calendar, User, Tag, Star } from 'lucide-react';
import type { TwitterItem } from '@/services/api';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader } from '@/components/ui/card';
import { TWITTER_CATEGORY_COLORS } from '@/utils/constants';
import { cn } from '@/lib/utils';

interface TwitterCardProps {
  item: TwitterItem;
  onClick?: () => void;
}

export function TwitterCard({ item, onClick }: TwitterCardProps) {
  const formatDate = (dateStr: string) => {
    try {
      // 只显示日期，不显示时间
      // 格式：Tue, 18 Nov 2025 22:29:42 GMT -> 18 Nov 2025
      if (dateStr.includes('GMT')) {
        // 提取日期部分，去掉星期和时间
        const match = dateStr.match(/(\d{1,2})\s+(\w+)\s+(\d{4})/);
        if (match) {
          const [, day, month, year] = match;
          return `${day} ${month} ${year}`;
        }
      }
      // 如果格式不匹配，尝试解析并格式化
      const date = new Date(dateStr);
      if (!isNaN(date.getTime())) {
        // 使用UTC时间，只显示日期
        const year = date.getUTCFullYear();
        const month = date.toLocaleString('en-US', { month: 'short', timeZone: 'UTC' });
        const day = date.getUTCDate();
        return `${day} ${month} ${year}`;
      }
      return dateStr;
    } catch {
      return dateStr;
    }
  };

  const categoryColor = item.category 
    ? TWITTER_CATEGORY_COLORS[item.category] || ''
    : '';

  // 判断分数是否为7或8分（金黄色标识）
  const isHighScore = (score: number | null) => {
    return score !== null && (score === 7 || score === 8);
  };

  // 渲染评分项
  const renderScoreItem = (label: string, score: number | null) => {
    if (score === null) return null;
    const isHigh = isHighScore(score);
    return (
      <div className="flex items-center gap-1">
        <span className="text-xs text-muted-foreground">{label}:</span>
        <span className={cn(
          "text-xs font-semibold",
          isHigh ? "text-yellow-600 dark:text-yellow-500" : "text-muted-foreground"
        )}>
          {score}
        </span>
        {isHigh && <Star className="w-3 h-3 text-yellow-600 dark:text-yellow-500 fill-current" />}
      </div>
    );
  };

  // 检查是否有任何评分数据
  const hasScores = item.source_reliability !== null || 
                    item.information_completeness !== null || 
                    item.information_quality !== null;

  return (
    <Card 
      className="h-full hover:shadow-lg transition-shadow duration-200 cursor-pointer"
      onClick={onClick}
    >
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between gap-3">
          <div className="flex-1">
            <h3 className="font-semibold text-base leading-tight line-clamp-2">
              {item.title_cn || '无标题'}
            </h3>
          </div>
          <a 
            href={item.link} 
            target="_blank" 
            rel="noopener noreferrer"
            className="shrink-0 p-2 hover:bg-primary/10 rounded-full transition-colors"
            onClick={(e) => e.stopPropagation()}
          >
            <ExternalLink className="w-4 h-4 text-muted-foreground" />
          </a>
        </div>
      </CardHeader>
      <CardContent className="pt-0">
        <p className="text-sm text-muted-foreground line-clamp-3 mb-4">
          {item.summary_cn || '暂无摘要'}
        </p>
        
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground mb-3">
          <div className="flex items-center gap-1">
            <User className="w-3 h-3" />
            <span>{item.author}</span>
          </div>
          <div className="flex items-center gap-1">
            <Calendar className="w-3 h-3" />
            <span>{formatDate(item.pubdate)}</span>
          </div>
          {item.category && (
            <Badge className={cn("text-xs border", categoryColor)}>
              <Tag className="w-3 h-3 mr-1" />
              {item.category}
            </Badge>
          )}
        </div>
        
        {/* 评分详情 */}
        {hasScores && (
          <div className="pt-3 border-t border-border/50">
            <div className="flex flex-wrap items-center gap-3 text-xs">
              {renderScoreItem('来源可靠性', item.source_reliability)}
              {renderScoreItem('信息完整度', item.information_completeness)}
              {renderScoreItem('信息质量', item.information_quality)}
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
