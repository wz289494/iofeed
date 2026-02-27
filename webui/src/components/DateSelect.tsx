import { Calendar as CalendarIcon } from 'lucide-react';
import { format, subDays } from 'date-fns';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

interface DateSelectProps {
  value: Date | null;
  onChange: (date: Date | null) => void;
}

export function DateSelect({ value, onChange }: DateSelectProps) {
  // 生成日期选项：从昨天开始往前 7 天（不包含当天，因当天数据可能未就绪）
  const dateOptions: { label: string; value: string; date: Date }[] = [];
  for (let i = 1; i <= 7; i++) {
    const date = subDays(new Date(), i);
    const dateStr = format(date, 'yyyy-MM-dd');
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
