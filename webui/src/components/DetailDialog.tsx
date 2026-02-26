import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { ExternalLink, Calendar, User, Download } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { ScrollArea } from '@/components/ui/scroll-area';
import ReactMarkdown from 'react-markdown';
import rehypeRaw from 'rehype-raw';
import type { TwitterItem, YouTubeItem, ArxivItem, RedditItem } from '@/services/api';

interface DetailDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  type: 'twitter' | 'youtube' | 'arxiv' | 'reddit';
  item: TwitterItem | YouTubeItem | ArxivItem | RedditItem | null;
}

export function DetailDialog({ open, onOpenChange, type, item }: DetailDialogProps) {
  if (!item) return null;

  const formatDate = (dateStr: string) => {
    try {
      // 只显示日期，不显示时间
      // Twitter/YouTube格式：Tue, 18 Nov 2025 22:29:42 GMT -> 18 Nov 2025
      // arXiv格式：2026-01-27T17:35:05Z -> 27 Jan 2026
      if (dateStr.includes('GMT')) {
        // 提取日期部分，去掉星期和时间
        const match = dateStr.match(/(\d{1,2})\s+(\w+)\s+(\d{4})/);
        if (match) {
          const [, day, month, year] = match;
          return `${day} ${month} ${year}`;
        }
      } else if (dateStr.includes('T') && dateStr.includes('Z')) {
        // ISO 8601格式：2026-01-27T17:35:05Z
        const match = dateStr.match(/(\d{4})-(\d{2})-(\d{2})T/);
        if (match) {
          const [, year, month, day] = match;
          const monthNames = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
          const monthName = monthNames[parseInt(month) - 1];
          return `${parseInt(day)} ${monthName} ${year}`;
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

  if (type === 'twitter') {
    const twitterItem = item as TwitterItem;

    return (
      <Dialog open={open} onOpenChange={onOpenChange}>
        <DialogContent className="w-[90vw] max-w-7xl max-h-[95vh] p-8">
          <DialogHeader>
            <DialogTitle className="text-xl font-bold pr-8">
              {twitterItem.title_cn || '无标题'}
            </DialogTitle>
          </DialogHeader>
          <ScrollArea className="max-h-[calc(95vh-200px)] pr-4">
            <div className="space-y-4">
              {twitterItem.summary_cn && (
                <div>
                  <h3 className="text-sm font-semibold mb-2 text-muted-foreground">摘要</h3>
                  <p className="text-sm leading-relaxed">{twitterItem.summary_cn}</p>
                </div>
              )}
              
              <div className="flex flex-wrap items-center gap-3 pt-4 border-t">
                <div className="flex items-center gap-2 text-sm">
                  <User className="w-4 h-4 text-muted-foreground" />
                  <span className="text-muted-foreground">作者：</span>
                  <span>{twitterItem.author}</span>
                </div>
                <div className="flex items-center gap-2 text-sm">
                  <Calendar className="w-4 h-4 text-muted-foreground" />
                  <span>{formatDate(twitterItem.pubdate)}</span>
                </div>
                {twitterItem.concern && twitterItem.concern !== '无' && (
                  <Badge variant="secondary" className="text-xs">
                    关注: {twitterItem.concern}
                  </Badge>
                )}
              </div>

              <div className="pt-4 border-t flex justify-center">
                <a
                  href={twitterItem.link}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 text-sm text-primary hover:underline"
                >
                  <ExternalLink className="w-4 h-4" />
                  查看原文
                </a>
              </div>
            </div>
          </ScrollArea>
        </DialogContent>
      </Dialog>
    );
  }

  if (type === 'youtube') {
    const youtubeItem = item as YouTubeItem;

    return (
      <Dialog open={open} onOpenChange={onOpenChange}>
        <DialogContent 
          className="max-h-[95vh] p-8"
          style={{ width: '30vw', maxWidth: '30vw' }}
        >
          <DialogHeader>
            <DialogTitle className="text-xl font-bold pr-8">
              {youtubeItem.title_cn || '无标题'}
            </DialogTitle>
          </DialogHeader>
          <ScrollArea className="max-h-[calc(95vh-200px)] pr-4">
            <div className="space-y-4">
              {youtubeItem.summary && (
                <div>
                  <h3 className="text-sm font-semibold mb-2 text-muted-foreground">摘要</h3>
                  <div className="prose prose-base max-w-none dark:prose-invert">
                    <ReactMarkdown rehypePlugins={[rehypeRaw]}>{youtubeItem.summary}</ReactMarkdown>
                  </div>
                </div>
              )}
              
              <div className="flex flex-wrap items-center gap-3 pt-4 border-t">
                <div className="flex items-center gap-2 text-sm">
                  <User className="w-4 h-4 text-muted-foreground" />
                  <span className="text-muted-foreground">频道：</span>
                  <span>{youtubeItem.author}</span>
                </div>
                <div className="flex items-center gap-2 text-sm">
                  <Calendar className="w-4 h-4 text-muted-foreground" />
                  <span>{formatDate(youtubeItem.pub_date)}</span>
                </div>
              </div>

              <div className="pt-4 border-t flex justify-center">
                <a
                  href={youtubeItem.link}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 text-sm text-primary hover:underline"
                >
                  <ExternalLink className="w-4 h-4" />
                  观看视频
                </a>
              </div>
            </div>
          </ScrollArea>
        </DialogContent>
      </Dialog>
    );
  }

  if (type === 'arxiv') {
    const arxivItem = item as ArxivItem;

    return (
      <Dialog open={open} onOpenChange={onOpenChange}>
        <DialogContent 
          className="max-h-[95vh] p-8"
          style={{ width: '30vw', maxWidth: '30vw' }}
        >
          <DialogHeader>
            <DialogTitle className="text-xl font-bold pr-8">
              {arxivItem.title_cn || '无标题'}
            </DialogTitle>
          </DialogHeader>
          <ScrollArea className="max-h-[calc(95vh-200px)] pr-4">
            <div className="space-y-4">
              {arxivItem.description_cn && (
                <div>
                  <h3 className="text-sm font-semibold mb-2 text-muted-foreground">摘要</h3>
                  <p className="text-base leading-relaxed whitespace-pre-wrap">{arxivItem.description_cn}</p>
                </div>
              )}
              
              <div className="flex flex-wrap items-center gap-3 pt-4 border-t">
                <div className="flex items-center gap-2 text-sm">
                  <User className="w-4 h-4 text-muted-foreground" />
                  <span className="text-muted-foreground">作者：</span>
                  <span className="max-w-md">{arxivItem.author}</span>
                </div>
              </div>

              <div className="pt-4 border-t flex justify-center gap-3">
                <a
                  href={arxivItem.link_pdf}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 text-sm text-primary hover:underline"
                >
                  <Download className="w-4 h-4" />
                  下载 PDF
                </a>
                <a
                  href={arxivItem.link}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 text-sm text-primary hover:underline"
                >
                  <ExternalLink className="w-4 h-4" />
                  查看原文
                </a>
              </div>
            </div>
          </ScrollArea>
        </DialogContent>
      </Dialog>
    );
  }

  if (type === 'reddit') {
    const redditItem = item as RedditItem;

    return (
      <Dialog open={open} onOpenChange={onOpenChange}>
        <DialogContent className="w-[95vw] max-w-[95vw] max-h-[90vh]">
          <DialogHeader>
            <DialogTitle className="text-xl font-bold pr-8">
              {redditItem.title_cn || redditItem.title || '无标题'}
            </DialogTitle>
          </DialogHeader>
          <ScrollArea className="max-h-[calc(90vh-200px)] pr-4">
            <div className="space-y-4">
              {(redditItem.summary_cn || redditItem.description) && (
                <div>
                  <h3 className="text-sm font-semibold mb-2 text-muted-foreground">摘要</h3>
                  <p className="text-sm leading-relaxed">{redditItem.summary_cn || redditItem.description}</p>
                </div>
              )}
              
              <div className="flex flex-wrap items-center gap-3 pt-4 border-t">
                <div className="flex items-center gap-2 text-sm">
                  <User className="w-4 h-4 text-muted-foreground" />
                  <span className="text-muted-foreground">作者：</span>
                  <span>{redditItem.author || '未知用户'}</span>
                </div>
                <div className="flex items-center gap-2 text-sm">
                  <Calendar className="w-4 h-4 text-muted-foreground" />
                  <span>{formatDate(redditItem.pubdate)}</span>
                </div>
              </div>

              <div className="pt-4 border-t flex justify-center">
                <a
                  href={redditItem.link}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 text-sm text-primary hover:underline"
                >
                  <ExternalLink className="w-4 h-4" />
                  查看原文
                </a>
              </div>
            </div>
          </ScrollArea>
        </DialogContent>
      </Dialog>
    );
  }

  return null;
}
