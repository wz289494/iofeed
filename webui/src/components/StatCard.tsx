import type { LucideIcon } from 'lucide-react';

interface StatCardProps {
  title: string;
  count: number;
  icon: LucideIcon;
  color: string;
  onClick?: () => void;
  isActive?: boolean;
  /** 为 true 时不显示数字（如 Discussion 热点） */
  hideCount?: boolean;
}

export function StatCard({ title, count, icon: Icon, color, onClick, isActive, hideCount }: StatCardProps) {
  return (
    <button
      onClick={onClick}
      className={`w-full text-left p-6 rounded-xl border transition-all duration-200 hover:shadow-lg ${
        isActive 
          ? 'border-2 shadow-md' 
          : 'border-border hover:border-primary/50'
      }`}
      style={{ borderColor: isActive ? color : undefined }}
    >
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-muted-foreground">{title}</p>
          {!hideCount && <p className="text-3xl font-bold mt-2">{count}</p>}
        </div>
        <div 
          className="p-3 rounded-lg"
          style={{ backgroundColor: `${color}20` }}
        >
          <Icon className="w-6 h-6" style={{ color }} />
        </div>
      </div>
    </button>
  );
}
