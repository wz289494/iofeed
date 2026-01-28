import { ExternalLink, Calendar, Download, Tag } from 'lucide-react';
import type { ArxivItem } from '@/services/api';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader } from '@/components/ui/card';
import { ARXIV_CATEGORY_COLORS, mapArxivCategory } from '@/utils/constants';
import { cn } from '@/lib/utils';

interface ArxivCardProps {
  item: ArxivItem;
  onClick?: () => void;
}

export function ArxivCard({ item, onClick }: ArxivCardProps) {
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

  const displayCategory = mapArxivCategory(item.category);
  const categoryColor = displayCategory ? (ARXIV_CATEGORY_COLORS[displayCategory] || '') : '';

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
          <div className="flex gap-1 shrink-0">
            <a 
              href={item.link_pdf} 
              target="_blank" 
              rel="noopener noreferrer"
              className="p-2 hover:bg-orange-500/10 rounded-full transition-colors"
              title="下载 PDF"
              onClick={(e) => e.stopPropagation()}
            >
              <Download className="w-4 h-4 text-muted-foreground" />
            </a>
            <a 
              href={item.link} 
              target="_blank" 
              rel="noopener noreferrer"
              className="p-2 hover:bg-orange-500/10 rounded-full transition-colors"
              title="查看原文"
              onClick={(e) => e.stopPropagation()}
            >
              <ExternalLink className="w-4 h-4 text-muted-foreground" />
            </a>
          </div>
        </div>
      </CardHeader>
      <CardContent className="pt-0">
        <p className="text-sm text-muted-foreground line-clamp-4 mb-4">
          {item.description_cn || '暂无描述'}
        </p>
        
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
          <div className="flex items-center gap-1">
            <Calendar className="w-3 h-3" />
            <span>{formatDate(item.pubdate)}</span>
          </div>
          {displayCategory && (
            <Badge className={cn("text-xs border", categoryColor)}>
              <Tag className="w-3 h-3 mr-1" />
              {displayCategory}
            </Badge>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
