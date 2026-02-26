import { useState, useMemo, useEffect, useCallback } from 'react';
import { Twitter, Youtube, FileText, LayoutGrid, Newspaper, Search, MessageSquare } from 'lucide-react';
import { TwitterCard } from '@/components/TwitterCard';
import { YouTubeCard } from '@/components/YouTubeCard';
import { ArxivCard } from '@/components/ArxivCard';
import { StatCard } from '@/components/StatCard';
import { SearchBar } from '@/components/SearchBar';
import { DateSelect } from '@/components/DateSelect';
import { DetailDialog } from '@/components/DetailDialog';
import { SummaryDialog } from '@/components/SummaryDialog';
import { CategoryFilter } from '@/components/CategoryFilter';
import { getHomeData, getDataByDate, getSummaryByDate, getHomeSummaries, streamDiscussionAnalyze, type NewsData, type TwitterItem, type YouTubeItem, type ArxivItem, type RedditItem } from '@/services/api';
import { TWITTER_CATEGORIES, ARXIV_CATEGORIES, mapArxivCategory, TWITTER_CATEGORY_COLORS, ARXIV_CATEGORY_COLORS } from '@/utils/constants';
import { Separator } from '@/components/ui/separator';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import ReactMarkdown from 'react-markdown';
import rehypeRaw from 'rehype-raw';
import { BookOpen, ChevronDown, Copy, Loader2 } from 'lucide-react';
import { format } from 'date-fns';

type SourceType = 'all' | 'twitter' | 'youtube' | 'arxiv' | 'reddit';

function App() {
  const [searchQuery, setSearchQuery] = useState('');
  const [activeSource, setActiveSource] = useState<SourceType>('all');
  const [selectedDate, setSelectedDate] = useState<Date | null>(null);
  const [selectedTwitterCategory, setSelectedTwitterCategory] = useState<string | null>(null);
  const [selectedArxivCategory, setSelectedArxivCategory] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  // 每个栏目显示的卡片数量（默认3行，lg:grid-cols-3 = 9个）
  const [displayCounts, setDisplayCounts] = useState({
    twitter: 9,
    youtube: 9,
    arxiv: 9,
    reddit: 9
  });
  const [newsData, setNewsData] = useState<NewsData>({
    twitter: [],
    youtube: [],
    arxiv: [],
    reddit: []
  });
  const [detailItem, setDetailItem] = useState<{ type: 'twitter' | 'youtube' | 'arxiv' | 'reddit'; item: TwitterItem | YouTubeItem | ArxivItem | RedditItem | null } | null>(null);
  const [summaryDialog, setSummaryDialog] = useState<{ 
    open: boolean; 
    type: 'twitter' | 'youtube' | 'arxiv' | 'reddit' | null;
    summary: string | null;
    isLoading: boolean;
    date: string;
  }>({
    open: false,
    type: null,
    summary: null,
    isLoading: false,
    date: ''
  });
  // Discussion 热点：输入、阶段、结果
  const [discussionInput, setDiscussionInput] = useState('');
  const [discussionStage, setDiscussionStage] = useState<'idle' | 'collecting' | 'analyzing' | 'done' | 'error'>('idle');
  const [discussionResult, setDiscussionResult] = useState('');
  const [discussionError, setDiscussionError] = useState('');

  // 从 URL 路径解析日期（格式：/260204 -> 2026-02-04）
  const parseDateFromPath = (path: string): Date | null => {
    // 匹配格式：/260204 或 /260204/
    const match = path.match(/^\/(\d{6})(?:\/|$)/);
    if (!match) return null;
    
    const dateStr = match[1]; // 260204
    try {
      // 解析格式：YYMMDD -> YYYY-MM-DD
      const year = 2000 + parseInt(dateStr.substring(0, 2), 10); // 26 -> 2026
      const month = parseInt(dateStr.substring(2, 4), 10); // 02
      const day = parseInt(dateStr.substring(4, 6), 10); // 04
      
      const date = new Date(year, month - 1, day);
      if (isNaN(date.getTime())) return null;
      
      return date;
    } catch {
      return null;
    }
  };

  // 将日期转换为路径格式（2026-02-04 -> 260204）
  const formatDateToPath = (date: Date): string => {
    const year = date.getFullYear().toString().slice(-2); // 2026 -> 26
    const month = (date.getMonth() + 1).toString().padStart(2, '0'); // 2 -> 02
    const day = date.getDate().toString().padStart(2, '0'); // 4 -> 04
    return `${year}${month}${day}`; // 260204
  };

  // 初始化：从 URL 读取日期
  useEffect(() => {
    const path = window.location.pathname;
    const dateFromPath = parseDateFromPath(path);
    
    if (dateFromPath) {
      setSelectedDate(dateFromPath);
    }
  }, []); // 只在组件挂载时执行一次

  // 当 selectedDate 改变时，更新 URL（但不包括初始化时从 URL 读取的情况）
  useEffect(() => {
    // 如果当前 URL 路径与日期匹配，则不更新（避免循环）
    const currentPath = window.location.pathname;
    const currentPathDate = parseDateFromPath(currentPath);
    
    if (selectedDate) {
      const pathDate = formatDateToPath(selectedDate);
      const newPath = `/${pathDate}`;
      
      // 只有当路径不匹配时才更新
      if (currentPath !== newPath && (!currentPathDate || currentPathDate.getTime() !== selectedDate.getTime())) {
        window.history.replaceState(null, '', newPath);
      }
    } else {
      // 如果没有选择日期，回到根路径
      if (currentPath !== '/' && !parseDateFromPath(currentPath)) {
        window.history.replaceState(null, '', '/');
      }
    }
  }, [selectedDate]);

  // 加载数据
  useEffect(() => {
    loadData();
    // 切换日期时重置显示数量
    setDisplayCounts({
      twitter: 9,
      youtube: 9,
      arxiv: 9,
      reddit: 9
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedDate]);

  // 切换分类时重置显示数量
  useEffect(() => {
    setDisplayCounts(prev => ({
      ...prev,
      twitter: 9
    }));
  }, [selectedTwitterCategory]);

  useEffect(() => {
    setDisplayCounts(prev => ({
      ...prev,
      arxiv: 9
    }));
  }, [selectedArxivCategory]);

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
      setNewsData({ twitter: [], youtube: [], arxiv: [], reddit: [] });
    } finally {
      setIsLoading(false);
    }
  };


  // 过滤数据
  const filterItems = useCallback(<T extends { title_cn?: string | null; title?: string | null; description_cn?: string | null; description?: string | null; summary_cn?: string | null; summary?: string | null }>(
    items: T[]
  ): T[] => {
    if (!searchQuery.trim()) return items;
    const query = searchQuery.toLowerCase();
    return items.filter(item => {
      const title = ((item.title_cn || item.title) || '').toLowerCase();
      const desc = ((item.description_cn || item.description) || '').toLowerCase();
      const summary = ((item.summary_cn || item.summary) || '').toLowerCase();
      return title.includes(query) || desc.includes(query) || summary.includes(query);
    });
  }, [searchQuery]);

  // Twitter数据分组和排序
  const groupedTwitter = useMemo(() => {
    try {
      if (!Array.isArray(newsData.twitter)) return {};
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
    } catch (error) {
      console.error('Twitter 数据分组失败:', error);
      return {};
    }
  }, [newsData.twitter, filterItems]);

  // 获取Twitter可用的分类列表（有数据的分类）
  const availableTwitterCategories = useMemo(() => {
    const categories = new Set<string>();
    Object.keys(groupedTwitter).forEach(cat => {
      if (cat !== '__uncategorized__' && groupedTwitter[cat].length > 0) {
        categories.add(cat);
      }
    });
    return Array.from(categories).sort((a, b) => {
      const indexA = TWITTER_CATEGORIES.indexOf(a as typeof TWITTER_CATEGORIES[number]);
      const indexB = TWITTER_CATEGORIES.indexOf(b as typeof TWITTER_CATEGORIES[number]);
      if (indexA === -1) return 1;
      if (indexB === -1) return -1;
      return indexA - indexB;
    });
  }, [groupedTwitter]);

  // arXiv数据分组和排序
  const groupedArxiv = useMemo(() => {
    try {
      if (!Array.isArray(newsData.arxiv)) return {};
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
    } catch (error) {
      console.error('arXiv 数据分组失败:', error);
      return {};
    }
  }, [newsData.arxiv, filterItems]);

  // 获取arXiv可用的分类列表（有数据的分类）
  const availableArxivCategories = useMemo(() => {
    const categories = new Set<string>();
    Object.keys(groupedArxiv).forEach(cat => {
      if (cat !== '__uncategorized__' && groupedArxiv[cat].length > 0) {
        categories.add(cat);
      }
    });
    return Array.from(categories).sort((a, b) => {
      const indexA = ARXIV_CATEGORIES.indexOf(a as typeof ARXIV_CATEGORIES[number]);
      const indexB = ARXIV_CATEGORIES.indexOf(b as typeof ARXIV_CATEGORIES[number]);
      if (indexA === -1) return 1;
      if (indexB === -1) return -1;
      return indexA - indexB;
    });
  }, [groupedArxiv]);

  const filteredYoutube = useMemo(() => {
    try {
      if (!Array.isArray(newsData.youtube)) return [];
      return filterItems(newsData.youtube);
    } catch (error) {
      console.error('过滤 YouTube 数据失败:', error);
      return [];
    }
  }, [newsData.youtube, filterItems]);

  // 将Twitter分组数据扁平化为数组
  const flattenedTwitter = useMemo(() => {
    try {
      const items: TwitterItem[] = [];
      if (!groupedTwitter || typeof groupedTwitter !== 'object') return items;
      Object.keys(groupedTwitter)
        .filter(category => {
          if (!groupedTwitter[category] || !Array.isArray(groupedTwitter[category])) return false;
          if (category === '__uncategorized__') {
            return selectedTwitterCategory === null && groupedTwitter[category].length > 0;
          }
          if (selectedTwitterCategory !== null) {
            return category === selectedTwitterCategory && groupedTwitter[category].length > 0;
          }
          return groupedTwitter[category].length > 0;
        })
        .forEach(category => {
          if (Array.isArray(groupedTwitter[category])) {
            items.push(...groupedTwitter[category]);
          }
        });
      return items;
    } catch (error) {
      console.error('扁平化 Twitter 数据失败:', error);
      return [];
    }
  }, [groupedTwitter, selectedTwitterCategory]);

  // 将arXiv分组数据扁平化为数组
  const flattenedArxiv = useMemo(() => {
    try {
      const items: ArxivItem[] = [];
      if (!groupedArxiv || typeof groupedArxiv !== 'object') return items;
      Object.keys(groupedArxiv)
      .filter(category => {
        if (!groupedArxiv[category] || !Array.isArray(groupedArxiv[category])) return false;
        if (category === '__uncategorized__') {
          return selectedArxivCategory === null && groupedArxiv[category].length > 0;
        }
        if (selectedArxivCategory !== null) {
          return category === selectedArxivCategory && groupedArxiv[category].length > 0;
        }
        return groupedArxiv[category].length > 0;
      })
      .forEach(category => {
        if (Array.isArray(groupedArxiv[category])) {
          items.push(...groupedArxiv[category]);
        }
      });
      return items;
    } catch (error) {
      console.error('扁平化 arXiv 数据失败:', error);
      return [];
    }
  }, [groupedArxiv, selectedArxivCategory]);

  const stats = useMemo(() => {
    const twitterCount = Array.isArray(newsData.twitter) ? newsData.twitter.length : 0;
    const youtubeCount = Array.isArray(newsData.youtube) ? newsData.youtube.length : 0;
    const arxivCount = Array.isArray(newsData.arxiv) ? newsData.arxiv.length : 0;
    const redditCount = Array.isArray(newsData.reddit) ? newsData.reddit.length : 0;
    return {
      twitter: twitterCount,
      youtube: youtubeCount,
      arxiv: arxivCount,
      reddit: redditCount,
      total: twitterCount + youtubeCount + arxivCount + redditCount
    };
  }, [newsData]);

  const sourceColors = {
    all: '#6366f1',
    twitter: '#1da1f2',
    youtube: '#ef4444',
    arxiv: '#f97316',
    reddit: '#ff4500'
  };

  const handleCardClick = (type: 'twitter' | 'youtube' | 'arxiv' | 'reddit', item: TwitterItem | YouTubeItem | ArxivItem | RedditItem) => {
    setDetailItem({ type, item });
  };

  const handleLoadMore = (type: 'twitter' | 'youtube' | 'arxiv' | 'reddit') => {
    setDisplayCounts(prev => ({
      ...prev,
      [type]: prev[type] + 30
    }));
  };

  const handleSummaryClick = async (type: 'twitter' | 'youtube' | 'arxiv' | 'reddit') => {
    // 确定日期和显示文本
    let displayDate: string;
    if (selectedDate) {
      // 使用选择的日期
      displayDate = format(selectedDate, 'yyyy-MM-dd');
    } else {
      // 首页：显示"今日+昨日"
      displayDate = '今日+昨日';
    }

    // 打开对话框并开始加载
    setSummaryDialog({
      open: true,
      type,
      summary: null,
      isLoading: true,
      date: displayDate
    });

    try {
      let summaryData;
      if (selectedDate) {
        // 有选择日期：使用指定日期的总结
        const dateStr = format(selectedDate, 'MMdd');
        summaryData = await getSummaryByDate(dateStr);
      } else {
        // 首页：使用首页总结（基于今日+昨日数据）
        summaryData = await getHomeSummaries();
      }
      
      const summary = summaryData[type as keyof typeof summaryData] || null;
      
      setSummaryDialog(prev => ({
        ...prev,
        summary,
        isLoading: false
      }));
    } catch (error) {
      console.error(`获取 ${type} summary 失败:`, error);
      setSummaryDialog(prev => ({
        ...prev,
        summary: null,
        isLoading: false
      }));
    }
  };

  const handleDiscussionSubmit = async () => {
    const q = discussionInput.trim();
    if (!q) return;
    setDiscussionError('');
    setDiscussionResult('');
    setDiscussionStage('collecting');
    try {
      const { text } = await streamDiscussionAnalyze(q, (stage) => {
        setDiscussionStage(stage === 'result' ? 'done' : stage === 'error' ? 'error' : stage);
      });
      setDiscussionResult(text);
      setDiscussionStage('done');
    } catch (e) {
      setDiscussionError(e instanceof Error ? e.message : '分析失败');
      setDiscussionStage('error');
    }
  };

  const handleCopyDiscussion = async () => {
    if (!discussionResult) return;
    try {
      await navigator.clipboard.writeText(discussionResult);
      // 可选用 toast，此处简单处理
      const btn = document.querySelector('[data-discussion-copy]');
      if (btn) (btn as HTMLButtonElement).textContent = '已复制';
      setTimeout(() => { if (btn) (btn as HTMLButtonElement).textContent = '复制'; }, 1500);
    } catch {
      // ignore
    }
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
                <h1 className="text-xl font-bold">AI Daily Brief</h1>
                <p className="text-xs text-muted-foreground">汇集 Twitter、YouTube、arXiv、Reddit 最新动态</p>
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
              <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
                <StatCard
                  title="全部内容"
                  count={stats.total}
                  icon={LayoutGrid}
                  color={sourceColors.all}
                  onClick={() => setActiveSource('all')}
                  isActive={activeSource === 'all'}
                />
                <StatCard
                  title="Twitter资讯"
                  count={stats.twitter}
                  icon={Twitter}
                  color={sourceColors.twitter}
                  onClick={() => setActiveSource('twitter')}
                  isActive={activeSource === 'twitter'}
                />
                <StatCard
                  title="YouTube访谈"
                  count={stats.youtube}
                  icon={Youtube}
                  color={sourceColors.youtube}
                  onClick={() => setActiveSource('youtube')}
                  isActive={activeSource === 'youtube'}
                />
                <StatCard
                  title="arXiv论文"
                  count={stats.arxiv}
                  icon={FileText}
                  color={sourceColors.arxiv}
                  onClick={() => setActiveSource('arxiv')}
                  isActive={activeSource === 'arxiv'}
                />
                <StatCard
                  title="Discussion热点"
                  count={stats.reddit}
                  icon={MessageSquare}
                  color={sourceColors.reddit}
                  onClick={() => setActiveSource('reddit')}
                  isActive={activeSource === 'reddit'}
                  hideCount
                />
              </div>
            </section>

            <Separator className="mb-8" />

            {/* Content */}
            <div className="space-y-8">
              {/* Twitter - Twitter资讯 */}
              {(activeSource === 'all' || activeSource === 'twitter') && (
                <section>
                  <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-2">
                      <Twitter className="w-5 h-5 text-[#1da1f2]" />
                      <h2 className="text-lg font-semibold">Twitter资讯</h2>
                      <span className="text-sm text-muted-foreground">({stats.twitter})</span>
                    </div>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleSummaryClick('twitter')}
                      className="flex items-center gap-2"
                    >
                      <BookOpen className="w-4 h-4" />
                      一键阅读
                    </Button>
                  </div>
                  {availableTwitterCategories.length > 0 && (
                    <CategoryFilter
                      categories={availableTwitterCategories}
                      selectedCategory={selectedTwitterCategory}
                      onSelectCategory={setSelectedTwitterCategory}
                      colors={TWITTER_CATEGORY_COLORS}
                      showAll={true}
                      allLabel="全部分类"
                    />
                  )}
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {flattenedTwitter.slice(0, displayCounts.twitter).map(item => (
                      <TwitterCard 
                        key={item.id} 
                        item={item}
                        onClick={() => handleCardClick('twitter', item)}
                      />
                    ))}
                  </div>
                  {flattenedTwitter.length > displayCounts.twitter && (
                    <div className="flex justify-center mt-4">
                      <Button
                        variant="outline"
                        onClick={() => handleLoadMore('twitter')}
                        className="flex items-center gap-2"
                      >
                        <ChevronDown className="w-4 h-4" />
                        查看更多 ({flattenedTwitter.length - displayCounts.twitter} 条)
                      </Button>
                    </div>
                  )}
                </section>
              )}

              {/* YouTube - YouTube访谈 */}
              {(activeSource === 'all' || activeSource === 'youtube') && (
                <section>
                  <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-2">
                      <Youtube className="w-5 h-5 text-red-500" />
                      <h2 className="text-lg font-semibold">YouTube访谈</h2>
                      <span className="text-sm text-muted-foreground">({stats.youtube})</span>
                    </div>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleSummaryClick('youtube')}
                      className="flex items-center gap-2"
                    >
                      <BookOpen className="w-4 h-4" />
                      一键阅读
                    </Button>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {filteredYoutube.slice(0, displayCounts.youtube).map(item => (
                      <YouTubeCard 
                        key={item.id} 
                        item={item}
                        onClick={() => handleCardClick('youtube', item)}
                      />
                    ))}
                  </div>
                  {filteredYoutube.length > displayCounts.youtube && (
                    <div className="flex justify-center mt-4">
                      <Button
                        variant="outline"
                        onClick={() => handleLoadMore('youtube')}
                        className="flex items-center gap-2"
                      >
                        <ChevronDown className="w-4 h-4" />
                        查看更多 ({filteredYoutube.length - displayCounts.youtube} 条)
                      </Button>
                    </div>
                  )}
                </section>
              )}

              {/* arXiv - arXiv论文 */}
              {(activeSource === 'all' || activeSource === 'arxiv') && (
                <section>
                  <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-2">
                      <FileText className="w-5 h-5 text-orange-500" />
                      <h2 className="text-lg font-semibold">arXiv论文</h2>
                      <span className="text-sm text-muted-foreground">({stats.arxiv})</span>
                    </div>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleSummaryClick('arxiv')}
                      className="flex items-center gap-2"
                    >
                      <BookOpen className="w-4 h-4" />
                      一键阅读
                    </Button>
                  </div>
                  {availableArxivCategories.length > 0 && (
                    <CategoryFilter
                      categories={availableArxivCategories}
                      selectedCategory={selectedArxivCategory}
                      onSelectCategory={setSelectedArxivCategory}
                      colors={ARXIV_CATEGORY_COLORS}
                      showAll={true}
                      allLabel="全部分类"
                    />
                  )}
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {flattenedArxiv.slice(0, displayCounts.arxiv).map(item => (
                      <ArxivCard 
                        key={item.id} 
                        item={item}
                        onClick={() => handleCardClick('arxiv', item)}
                      />
                    ))}
                  </div>
                  {flattenedArxiv.length > displayCounts.arxiv && (
                    <div className="flex justify-center mt-4">
                      <Button
                        variant="outline"
                        onClick={() => handleLoadMore('arxiv')}
                        className="flex items-center gap-2"
                      >
                        <ChevronDown className="w-4 h-4" />
                        查看更多 ({flattenedArxiv.length - displayCounts.arxiv} 条)
                      </Button>
                    </div>
                  )}
                </section>
              )}

              {/* Discussion热点：输入搜索词 → 拉取 Twitter → LLM 分析 */}
              {(activeSource === 'all' || activeSource === 'reddit') && (
                <section>
                  <div className="flex items-center gap-2 mb-4">
                    <MessageSquare className="w-5 h-5 text-[#ff4500]" />
                    <h2 className="text-lg font-semibold">Discussion热点</h2>
                  </div>
                  <div className="space-y-3 mb-4">
                    <Input
                      placeholder="今天想了解什么？"
                      value={discussionInput}
                      onChange={(e) => setDiscussionInput(e.target.value)}
                      onKeyDown={(e) => e.key === 'Enter' && handleDiscussionSubmit()}
                      className="max-w-xl"
                      disabled={discussionStage === 'collecting' || discussionStage === 'analyzing'}
                    />
                    <Button
                      onClick={handleDiscussionSubmit}
                      disabled={!discussionInput.trim() || discussionStage === 'collecting' || discussionStage === 'analyzing'}
                    >
                      {discussionStage === 'collecting' || discussionStage === 'analyzing' ? '分析中…' : '分析'}
                    </Button>
                  </div>
                  {(discussionStage === 'collecting' || discussionStage === 'analyzing') && (
                    <div className="flex items-center gap-2 py-4 text-muted-foreground">
                      <Loader2 className="w-5 h-5 animate-spin shrink-0" />
                      <span>正在收集数据，进行分析…</span>
                    </div>
                  )}
                  {discussionError && (
                    <p className="text-sm text-destructive py-2">{discussionError}</p>
                  )}
                  {discussionStage === 'done' && discussionResult && (
                    <div className="rounded-lg border bg-card p-4 space-y-2">
                      <div className="flex justify-end">
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={handleCopyDiscussion}
                          data-discussion-copy
                          className="gap-2"
                        >
                          <Copy className="w-4 h-4" />
                          复制
                        </Button>
                      </div>
                      <div className="prose prose-sm max-w-none dark:prose-invert text-foreground">
                        <ReactMarkdown rehypePlugins={[rehypeRaw]}>
                          {discussionResult}
                        </ReactMarkdown>
                      </div>
                    </div>
                  )}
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
          <div className="flex flex-col sm:flex-row items-center justify-between gap-3 text-sm text-muted-foreground">
            <p>AI Daily Brief · Information is all you need</p>
            <p>数据来源: Twitter / YouTube / arXiv / Reddit</p>
            <p>如果您有更多的建议，欢迎发送邮件到 <a href="mailto:2894949117@qq.com" className="text-primary hover:underline">2894949117@qq.com</a></p>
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

      {/* Summary Dialog */}
      {summaryDialog.type && (
        <SummaryDialog
          open={summaryDialog.open}
          onOpenChange={(open) => setSummaryDialog(prev => ({ ...prev, open }))}
          type={summaryDialog.type}
          summary={summaryDialog.summary}
          isLoading={summaryDialog.isLoading}
          date={summaryDialog.date}
        />
      )}
    </div>
  );
}

export default App;
