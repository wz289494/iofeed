import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { ScrollArea } from '@/components/ui/scroll-area';
import ReactMarkdown from 'react-markdown';
import { Loader2 } from 'lucide-react';
import rehypeRaw from 'rehype-raw';

interface SummaryDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  type: 'twitter' | 'youtube' | 'arxiv' | 'reddit';
  summary: string | null;
  isLoading: boolean;
  date: string;
}

const typeLabels = {
  twitter: 'Twitter资讯 日度总结',
  youtube: 'YouTube访谈 黄金观点',
  arxiv: 'arXiv论文 分类总结',
  reddit: 'Discussion热点 日度总结'
};

export function SummaryDialog({ 
  open, 
  onOpenChange, 
  type, 
  summary, 
  isLoading,
  date 
}: SummaryDialogProps) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent 
        className="max-h-[95vh] p-8"
        style={{ width: '30vw', maxWidth: '30vw' }}
      >
        <DialogHeader>
          <DialogTitle className="text-xl font-bold pr-8">
            {typeLabels[type]}
          </DialogTitle>
          <p className="text-sm text-muted-foreground">日期: {date}</p>
        </DialogHeader>
        <ScrollArea className="max-h-[calc(95vh-150px)] pr-4">
          {isLoading ? (
            <div className="flex items-center justify-center py-16">
              <Loader2 className="w-8 h-8 animate-spin text-muted-foreground" />
              <span className="ml-2 text-muted-foreground">加载中...</span>
            </div>
          ) : summary ? (
            <div 
              className="prose prose-sm max-w-none dark:prose-invert"
              style={{ whiteSpace: 'pre-wrap' }}
            >
              <ReactMarkdown 
                rehypePlugins={[rehypeRaw]}
                components={{
                  // 确保 br 标签被正确渲染
                  br: (props) => <br {...props} style={{ display: 'block', margin: '0.5em 0' }} />,
                  // 确保 p 标签保留换行
                  p: ({ children, ...props }) => (
                    <p style={{ whiteSpace: 'pre-wrap', margin: '0.5em 0' }} {...props}>{children}</p>
                  ),
                }}
              >
                {summary}
              </ReactMarkdown>
            </div>
          ) : (
            <div className="text-center py-16">
              <p className="text-muted-foreground">暂无总结数据</p>
            </div>
          )}
        </ScrollArea>
      </DialogContent>
    </Dialog>
  );
}
