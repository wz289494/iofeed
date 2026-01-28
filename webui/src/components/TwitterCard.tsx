import { ExternalLink, Calendar, User, Tag } from 'lucide-react';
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
      // 保持GMT时间格式，不转换时区
      // 格式：Tue, 18 Nov 2025 22:29:42 GMT -> 18 Nov 2025 22:29:42 (GMT)
      if (dateStr.includes('GMT')) {
        // 提取日期时间部分，去掉星期
        const match = dateStr.match(/(\d{1,2})\s+(\w+)\s+(\d{4})\s+(\d{2}:\d{2}:\d{2})\s+GMT/);
        if (match) {
          const [, day, month, year, time] = match;
          return `${day} ${month} ${year} ${time} (GMT)`;
        }
      }
      // 如果格式不匹配，尝试解析并格式化
      const date = new Date(dateStr);
      if (!isNaN(date.getTime())) {
        // 使用UTC时间，保持GMT
        const year = date.getUTCFullYear();
        const month = date.toLocaleString('en-US', { month: 'short', timeZone: 'UTC' });
        const day = date.getUTCDate();
        const hours = String(date.getUTCHours()).padStart(2, '0');
        const minutes = String(date.getUTCMinutes()).padStart(2, '0');
        const seconds = String(date.getUTCSeconds()).padStart(2, '0');
        return `${day} ${month} ${year} ${hours}:${minutes}:${seconds} (GMT)`;
      }
      return dateStr;
    } catch {
      return dateStr;
    }
  };

  const categoryColor = item.category 
    ? TWITTER_CATEGORY_COLORS[item.category] || ''
    : '';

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
        
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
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
      </CardContent>
    </Card>
  );
}
