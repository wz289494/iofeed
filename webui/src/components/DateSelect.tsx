import { Calendar as CalendarIcon } from 'lucide-react';
import { format, subDays } from 'date-fns';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

interface DateSelectProps {
  value: Date | null;
  onChange: (date: Date | null) => void;
}

export function DateSelect({ value, onChange }: DateSelectProps) {
  // 生成最近7天的日期选项（统一显示为具体日期格式）
  const dateOptions: { label: string; value: string; date: Date }[] = [];
  
  for (let i = 0; i < 7; i++) {
    const date = subDays(new Date(), i);
    const dateStr = format(date, 'yyyy-MM-dd');
    // 统一使用具体日期格式，不再使用"今天"和"昨天"
    const label = format(date, 'MM月dd日');
    dateOptions.push({ label, value: dateStr, date });
  }

  const handleValueChange = (valueStr: string) => {
    if (valueStr === 'all') {
      onChange(null);
    } else {
      const option = dateOptions.find(opt => opt.value === valueStr);
      if (option) {
        onChange(option.date);
      }
    }
  };

  const currentValue = value ? format(value, 'yyyy-MM-dd') : 'all';

  return (
    <div className="flex items-center gap-2">
      <CalendarIcon className="w-4 h-4 text-muted-foreground" />
      <Select value={currentValue} onValueChange={handleValueChange}>
        <SelectTrigger className="w-[160px]">
          <SelectValue placeholder="选择日期" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="all">最新（默认）</SelectItem>
          {dateOptions.map(option => (
            <SelectItem key={option.value} value={option.value}>
              {option.label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}
