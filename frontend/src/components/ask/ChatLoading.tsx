
import {
  BrainCircuit,
} from 'lucide-react'

export default function ChatLoading() {
  return (
    <div
      role="status"
      aria-live="polite"
      className="rounded-xl border border-line bg-background p-5"
    >

      <div className="flex items-center gap-3">

        <div className="rounded-lg bg-primary-light p-2.5">

          <BrainCircuit
            size={22}
            className="animate-pulse text-primary"
          />

        </div>

        <div>

          <p className="text-sm font-medium text-heading">
            Generating answer
          </p>

          <p className="mt-1 text-xs text-muted">
            Retrieving evidence, generating and verifying your answer...
          </p>

        </div>

      </div>

      <div className="mt-5 space-y-3">

        <div className="h-3 w-full animate-pulse rounded-full bg-slate-200" />

        <div className="h-3 w-5/6 animate-pulse rounded-full bg-slate-200" />

        <div className="h-3 w-2/3 animate-pulse rounded-full bg-slate-200" />

      </div>

      <div className="mt-5 flex items-center gap-1.5">

        {[0, 1, 2].map((index) => (
          <span
            key={index}
            className="h-2 w-2 animate-bounce rounded-full bg-primary"
            style={{
              animationDelay: `${index * 150}ms`,
            }}
          />
        ))}

      </div>

    </div>
  )
}
