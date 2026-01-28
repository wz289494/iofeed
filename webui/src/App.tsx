import { useState, useMemo, useEffect } from 'react';
import { Twitter, Youtube, FileText, LayoutGrid, Newspaper, Search } from 'lucide-react';
import { TwitterCard } from '@/components/TwitterCard';
import { YouTubeCard } from '@/components/YouTubeCard';
import { ArxivCard } from '@/components/ArxivCard';
import { StatCard } from '@/components/StatCard';
import { SearchBar } from '@/components/SearchBar';
import { DateSelect } from '@/components/DateSelect';
import { DetailDialog } from '@/components/DetailDialog';
import { getHomeData, getDataByDate, type NewsData, type TwitterItem, type YouTubeItem, type ArxivItem } from '@/services/api';
import { TWITTER_CATEGORIES, ARXIV_CATEGORIES, mapArxivCategory } from '@/utils/constants';
import { Separator } from '@/components/ui/separator';
import { format } from 'date-fns';

type SourceType = 'all' | 'twitter' | 'youtube' | 'arxiv';

function App() {
  const [searchQuery, setSearchQuery] = useState('');
  const [activeSource, setActiveSource] = useState<SourceType>('all');
  const [selectedDate, setSelectedDate] = useState<Date | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [newsData, setNewsData] = useState<NewsData>({
    twitter: [],
    youtube: [],
    arxiv: []
  });
  const [detailItem, setDetailItem] = useState<{ type: 'twitter' | 'youtube' | 'arxiv'; item: TwitterItem | YouTubeItem | ArxivItem | null } | null>(null);

  // 加载数据
  useEffect(() => {
    loadData();
  }, [selectedDate]);

  const loadData = async () => {
    setIsLoading(true);
    try {
      let data: NewsData;
      if (selectedDate) {
        // 使用选择的日期查询
        const dateStr = format(selectedDate, 'MMdd');
        console.log('查询日期:', dateStr);
        data = await getDataByDate(dateStr);
      } else {
        // 使用首页数据（今日+昨日）
        console.log('加载首页数据');
        data = await getHomeData();
      }
      console.log('加载到的数据:', data);
      setNewsData(data);
    } catch (error) {
      console.error('加载数据失败:', error);
      // 保持空数据状态
      setNewsData({ twitter: [], youtube: [], arxiv: [] });
    } finally {
      setIsLoading(false);
    }
  };


  // 过滤数据
  const filterItems = <T extends { title_cn: string | null; description_cn?: string | null; summary_cn?: string | null; summary?: string | null }>(
    items: T[]
  ): T[] => {
    if (!searchQuery.trim()) return items;
    const query = searchQuery.toLowerCase();
    return items.filter(item => {
      const title = (item.title_cn || '').toLowerCase();
      const desc = (item.description_cn || '').toLowerCase();
      const summary = ((item.summary_cn || item.summary) || '').toLowerCase();
      return title.includes(query) || desc.includes(query) || summary.includes(query);
    });
  };

  // Twitter数据分组和排序
  const groupedTwitter = useMemo(() => {
    const filtered = filterItems(newsData.twitter);
    const grouped: Record<string, TwitterItem[]> = {};
    
    // 初始化分组（只初始化有定义的分类）
    TWITTER_CATEGORIES.forEach(cat => {
      grouped[cat] = [];
    });
    
    // 添加"未分类"分组，用于显示category为null的项
    const UNCATEGORIZED_KEY = '__uncategorized__';
    grouped[UNCATEGORIZED_KEY] = [];

    // 分组（包括有category和没有category的项）
    filtered.forEach(item => {
      if (item.category) {
        // 如果category在定义列表中，直接分组
        if (grouped[item.category]) {
          grouped[item.category].push(item);
        } else {
          // category不在定义列表中，创建一个动态分组（用于显示）
          if (!grouped[item.category]) {
            grouped[item.category] = [];
          }
          grouped[item.category].push(item);
        }
      } else {
        // category为null的项也显示，放入"未分类"分组
        grouped[UNCATEGORIZED_KEY].push(item);
      }
    });

    // 每个分组内按score排序（降序）
    Object.keys(grouped).forEach(cat => {
      grouped[cat].sort((a, b) => {
        const scoreA = a.score || 0;
        const scoreB = b.score || 0;
        return scoreB - scoreA;
      });
    });

    return grouped;
  }, [newsData.twitter, searchQuery]);

  // arXiv数据分组和排序
  const groupedArxiv = useMemo(() => {
    const filtered = filterItems(newsData.arxiv);
    const grouped: Record<string, ArxivItem[]> = {};
    
    // 初始化分组（只初始化有定义的分类）
    ARXIV_CATEGORIES.forEach(cat => {
      grouped[cat] = [];
    });
    
    // 添加"未分类"分组，用于显示category为null的项
    const UNCATEGORIZED_KEY = '__uncategorized__';
    grouped[UNCATEGORIZED_KEY] = [];

    // 分组（包括有category和没有category的项）
    filtered.forEach(item => {
      if (item.category) {
        const displayCategory = mapArxivCategory(item.category);
        if (displayCategory) {
          // 如果映射成功，分组到对应分类
          if (!grouped[displayCategory]) {
            grouped[displayCategory] = [];
          }
          grouped[displayCategory].push(item);
        } else {
          // category存在但无法映射，创建一个动态分组（用于显示）
          if (!grouped[item.category]) {
            grouped[item.category] = [];
          }
          grouped[item.category].push(item);
        }
      } else {
        // category为null的项也显示，放入"未分类"分组
        grouped[UNCATEGORIZED_KEY].push(item);
      }
    });

    return grouped;
  }, [newsData.arxiv, searchQuery]);

  const filteredYoutube = useMemo(() => filterItems(newsData.youtube), [newsData.youtube, searchQuery]);

  const stats = {
    twitter: newsData.twitter.length,
    youtube: newsData.youtube.length,
    arxiv: newsData.arxiv.length,
    total: newsData.twitter.length + newsData.youtube.length + newsData.arxiv.length
  };

  const sourceColors = {
    all: '#6366f1',
    twitter: '#1da1f2',
    youtube: '#ef4444',
    arxiv: '#f97316'
  };

  const handleCardClick = (type: 'twitter' | 'youtube' | 'arxiv', item: TwitterItem | YouTubeItem | ArxivItem) => {
    setDetailItem({ type, item });
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="border-b bg-card sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-primary/10 rounded-lg">
                <Newspaper className="w-6 h-6 text-primary" />
              </div>
              <div>
                <h1 className="text-xl font-bold">IOFeed</h1>
                <p className="text-xs text-muted-foreground">汇集 Twitter、YouTube、arXiv 最新动态</p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <DateSelect
                value={selectedDate}
                onChange={setSelectedDate}
              />
              <SearchBar 
                value={searchQuery}
                onChange={setSearchQuery}
                placeholder="搜索标题、摘要..."
              />
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {isLoading ? (
          <div className="text-center py-16">
            <p className="text-muted-foreground">加载中...</p>
          </div>
        ) : (
          <>
            {/* Stats */}
            <section className="mb-8">
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <StatCard
                  title="全部内容"
                  count={stats.total}
                  icon={LayoutGrid}
                  color={sourceColors.all}
                  onClick={() => setActiveSource('all')}
                  isActive={activeSource === 'all'}
                />
                <StatCard
                  title="Breaking News"
                  count={stats.twitter}
                  icon={Twitter}
                  color={sourceColors.twitter}
                  onClick={() => setActiveSource('twitter')}
                  isActive={activeSource === 'twitter'}
                />
                <StatCard
                  title="Cutting-edge Interviews"
                  count={stats.youtube}
                  icon={Youtube}
                  color={sourceColors.youtube}
                  onClick={() => setActiveSource('youtube')}
                  isActive={activeSource === 'youtube'}
                />
                <StatCard
                  title="Paper Report"
                  count={stats.arxiv}
                  icon={FileText}
                  color={sourceColors.arxiv}
                  onClick={() => setActiveSource('arxiv')}
                  isActive={activeSource === 'arxiv'}
                />
              </div>
            </section>

            <Separator className="mb-8" />

            {/* Content */}
            <div className="space-y-8">
              {/* Twitter - Breaking News */}
              {(activeSource === 'all' || activeSource === 'twitter') && (
                <section>
                  <div className="flex items-center gap-2 mb-4">
                    <Twitter className="w-5 h-5 text-[#1da1f2]" />
                    <h2 className="text-lg font-semibold">Breaking News</h2>
                    <span className="text-sm text-muted-foreground">({stats.twitter})</span>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {Object.keys(groupedTwitter)
                      .filter(category => category !== '__uncategorized__' && groupedTwitter[category].length > 0)
                      .map(category => {
                        const items = groupedTwitter[category];
                        return items.map(item => (
                          <TwitterCard 
                            key={item.id} 
                            item={item}
                            onClick={() => handleCardClick('twitter', item)}
                          />
                        ));
                      })}
                    {/* 显示未分类的项 */}
                    {groupedTwitter['__uncategorized__']?.length > 0 && groupedTwitter['__uncategorized__'].map(item => (
                      <TwitterCard 
                        key={item.id} 
                        item={item}
                        onClick={() => handleCardClick('twitter', item)}
                      />
                    ))}
                  </div>
                </section>
              )}

              {/* YouTube - Cutting-edge Interviews */}
              {(activeSource === 'all' || activeSource === 'youtube') && filteredYoutube.length > 0 && (
                <section>
                  <div className="flex items-center gap-2 mb-4">
                    <Youtube className="w-5 h-5 text-red-500" />
                    <h2 className="text-lg font-semibold">Cutting-edge Interviews</h2>
                    <span className="text-sm text-muted-foreground">({filteredYoutube.length})</span>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {filteredYoutube.map(item => (
                      <YouTubeCard 
                        key={item.id} 
                        item={item}
                        onClick={() => handleCardClick('youtube', item)}
                      />
                    ))}
                  </div>
                </section>
              )}

              {/* arXiv - Paper Report */}
              {(activeSource === 'all' || activeSource === 'arxiv') && (
                <section>
                  <div className="flex items-center gap-2 mb-4">
                    <FileText className="w-5 h-5 text-orange-500" />
                    <h2 className="text-lg font-semibold">Paper Report</h2>
                    <span className="text-sm text-muted-foreground">({stats.arxiv})</span>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {Object.keys(groupedArxiv)
                      .filter(category => category !== '__uncategorized__' && groupedArxiv[category].length > 0)
                      .map(category => {
                        const items = groupedArxiv[category];
                        return items.map(item => (
                          <ArxivCard 
                            key={item.id} 
                            item={item}
                            onClick={() => handleCardClick('arxiv', item)}
                          />
                        ));
                      })}
                    {/* 显示未分类的项 */}
                    {groupedArxiv['__uncategorized__']?.length > 0 && groupedArxiv['__uncategorized__'].map(item => (
                      <ArxivCard 
                        key={item.id} 
                        item={item}
                        onClick={() => handleCardClick('arxiv', item)}
                      />
                    ))}
                  </div>
                </section>
              )}

              {stats.total === 0 && !isLoading && (
                <div className="text-center py-16">
                  <div className="text-muted-foreground mb-2">
                    <Search className="w-12 h-12 mx-auto mb-4 opacity-50" />
                    <p className="text-lg">暂无数据</p>
                  </div>
                  <p className="text-sm text-muted-foreground">
                    请稍后再试或选择其他日期
                  </p>
                </div>
              )}
            </div>
          </>
        )}
      </main>

      {/* Footer */}
      <footer className="border-t bg-card mt-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex flex-col sm:flex-row items-center justify-between gap-4 text-sm text-muted-foreground">
            <p>IOFeed · Information is all you need</p>
            <p>数据来源: Twitter / YouTube / arXiv</p>
          </div>
        </div>
      </footer>

      {/* Detail Dialog */}
      {detailItem && (
        <DetailDialog
          open={!!detailItem}
          onOpenChange={(open) => !open && setDetailItem(null)}
          type={detailItem.type}
          item={detailItem.item}
        />
      )}
    </div>
  );
}

export default App;
