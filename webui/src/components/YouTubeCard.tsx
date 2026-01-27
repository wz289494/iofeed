import { Youtube, ExternalLink, Calendar, User, FileText } from 'lucide-react';
import type { YouTubeItem } from '@/services/api';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader } from '@/components/ui/card';
import { ScrollArea } from '@/components/ui/scroll-area';

interface YouTubeCardProps {
  item: YouTubeItem;
  onClick?: () => void;
}

export function YouTubeCard({ item, onClick }: YouTubeCardProps) {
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

  // Extract key points from summary
  const extractKeyPoints = (summary: string | null) => {
    if (!summary) return [];
    const points: string[] = [];
    const lines = summary.split('\n');
    lines.forEach(line => {
      if (line.trim().startsWith('-') || line.trim().startsWith('•') || line.trim().startsWith('*')) {
        points.push(line.trim().replace(/^[-•*]\s*/, ''));
      }
    });
    return points.slice(0, 4);
  };

  const keyPoints = extractKeyPoints(item.summary);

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
            className="shrink-0 p-2 hover:bg-red-500/10 rounded-full transition-colors"
            onClick={(e) => e.stopPropagation()}
          >
            <ExternalLink className="w-4 h-4 text-muted-foreground" />
          </a>
        </div>
      </CardHeader>
      <CardContent className="pt-0">
        <p className="text-sm text-muted-foreground line-clamp-3 mb-4">
          {item.description_cn || '暂无描述'}
        </p>
        
        {keyPoints.length > 0 && (
          <div className="mb-4">
            <p className="text-xs font-medium text-muted-foreground mb-2 flex items-center gap-1">
              <FileText className="w-3 h-3" />
              核心要点
            </p>
            <ScrollArea className="h-24">
              <ul className="space-y-1">
                {keyPoints.map((point, idx) => (
                  <li key={idx} className="text-xs text-muted-foreground flex items-start gap-2">
                    <span className="text-red-500 mt-0.5">•</span>
                    <span className="line-clamp-2">{point}</span>
                  </li>
                ))}
              </ul>
            </ScrollArea>
          </div>
        )}
        
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
          <div className="flex items-center gap-1">
            <User className="w-3 h-3" />
            <span>{item.author}</span>
          </div>
          <div className="flex items-center gap-1">
            <Calendar className="w-3 h-3" />
            <span>{formatDate(item.pub_date)}</span>
          </div>
          <Badge variant="secondary" className="text-xs bg-red-500/10 text-red-600 hover:bg-red-500/20">
            <Youtube className="w-3 h-3 mr-1" />
            视频
          </Badge>
        </div>
      </CardContent>
    </Card>
  );
}
