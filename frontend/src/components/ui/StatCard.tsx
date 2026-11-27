
import type { LucideIcon } from 'lucide-react'

interface StatCardProps {
  title: string
  value: number | string
  description: string
  icon: LucideIcon
  variant?: 'blue' | 'green' | 'purple' | 'orange'
}

const variants = {
  blue: 'bg-blue-50 text-blue-600',
  green: 'bg-emerald-50 text-emerald-600',
  purple: 'bg-violet-50 text-violet-600',
  orange: 'bg-orange-50 text-orange-600',
}

export default function StatCard({
  title,
  value,
  description,
  icon: Icon,
  variant = 'blue',
}: StatCardProps) {
  return (
    <div className="rounded-xl border border-line bg-surface p-5 shadow-sm transition-shadow hover:shadow-md">

      <div className="mb-5 flex items-center justify-between gap-2">

        <span className="text-sm font-medium text-muted">
          {title}
        </span>

        <div
          className={`shrink-0 rounded-lg p-2.5 ${variants[variant]}`}
        >
          <Icon size={21} strokeWidth={1.8} />
        </div>

      </div>

      <p className="text-3xl font-semibold tracking-tight text-heading">
        {typeof value === 'number'
          ? value.toLocaleString()
          : value}
      </p>

      <p className="mt-2 text-xs leading-relaxed text-muted">
        {description}
      </p>

    </div>
  )
}
