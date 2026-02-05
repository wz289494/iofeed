import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';

interface CategoryFilterProps {
  categories: string[];
  selectedCategory: string | null;
  onSelectCategory: (category: string | null) => void;
  colors?: Record<string, string>;
  showAll?: boolean;
  allLabel?: string;
}

export function CategoryFilter({
  categories,
  selectedCategory,
  onSelectCategory,
  colors,
  showAll = true,
  allLabel = '全部'
}: CategoryFilterProps) {
  return (
    <div className="flex flex-wrap items-center gap-2 mb-4">
      {showAll && (
        <Button
          variant={selectedCategory === null ? 'default' : 'outline'}
          size="sm"
          onClick={() => onSelectCategory(null)}
          className={cn(
            selectedCategory === null && 'bg-primary text-primary-foreground'
          )}
        >
          {allLabel}
        </Button>
      )}
      {categories.map((category) => {
        const isSelected = selectedCategory === category;
        const categoryColors = colors?.[category] || '';
        
        return (
          <Button
            key={category}
            variant={isSelected ? 'default' : 'outline'}
            size="sm"
            onClick={() => onSelectCategory(category)}
            className={cn(
              isSelected && categoryColors && 'bg-primary text-primary-foreground',
              !isSelected && categoryColors && 'hover:' + categoryColors.split(' ')[0]
            )}
          >
            {category}
          </Button>
        );
      })}
    </div>
  );
}
