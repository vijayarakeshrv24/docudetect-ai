
interface GroundingScoreProps {
  label: string

  value: number | null | undefined

  description: string

  variant?: 'blue' | 'green'
}

export default function GroundingScore({
  label,
  value,
  description,
  variant = 'blue',
}: GroundingScoreProps) {
  const radius = 52

  const circumference =
    2 * Math.PI * radius

  const available =
    typeof value === 'number' &&
    Number.isFinite(value) &&
    value >= 0 &&
    value <= 1

  const percentage = available
    ? value * 100
    : 0

  const offset =
    circumference -
    (percentage / 100) * circumference

  const color =
    variant === 'green'
      ? '#059669'
      : '#2563eb'

  return (
    <div className="flex flex-col items-center rounded-xl border border-line bg-white p-4 text-center">

      <p className="text-xs font-semibold text-heading">
        {label}
      </p>

      <div className="relative mt-4 h-32 w-32">

        <svg
          viewBox="0 0 128 128"
          className="h-full w-full"
          role="img"
          aria-label={
            available
              ? `${label}: ${percentage.toFixed(1)} percent`
              : `${label}: unavailable`
          }
        >

          <circle
            cx="64"
            cy="64"
            r={radius}
            fill="none"
            stroke="#e2e8f0"
            strokeWidth="9"
          />

          {available && (
            <circle
              cx="64"
              cy="64"
              r={radius}
              fill="none"
              stroke={color}
              strokeWidth="9"
              strokeLinecap="round"
              strokeDasharray={circumference}
              strokeDashoffset={offset}
              transform="rotate(-90 64 64)"
              className="transition-all duration-700"
            />
          )}

        </svg>

        <div
          aria-hidden="true"
          className="absolute inset-0 flex flex-col items-center justify-center"
        >

          <span className="text-2xl font-semibold tracking-tight text-heading">
            {available
              ? `${percentage.toFixed(1)}%`
              : 'N/A'}
          </span>

          <span className="mt-1 text-[10px] text-muted">
            {available
              ? 'Calculated score'
              : 'Unavailable'}
          </span>

        </div>

      </div>

      <p className="mt-3 text-[11px] leading-relaxed text-muted">
        {description}
      </p>

    </div>
  )
}
