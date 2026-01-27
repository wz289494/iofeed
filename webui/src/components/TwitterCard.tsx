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
      const date = new Date(dateStr);
      return date.toLocaleDateString('zh-CN', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      });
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
