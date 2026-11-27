
import {
  Sparkles,
  Layers3,
  GitCompareArrows,
  Database,
  Workflow,
  ArrowUpRight,
} from 'lucide-react'

interface ChatEmptyStateProps {
  onSuggestion: (question: string) => void
  disabled: boolean
}

const suggestions = [
  {
    title: 'Explore technology stacks',

    question:
      'What technologies are used in the selected projects?',

    icon: Layers3,

    style: 'bg-blue-50 text-blue-600',
  },
  {
    title: 'Compare documents',

    question:
      'Compare the architecture of the selected projects.',

    icon: GitCompareArrows,

    style: 'bg-violet-50 text-violet-600',
  },
  {
    title: 'Identify databases',

    question:
      'What databases are used in the selected projects?',

    icon: Database,

    style: 'bg-emerald-50 text-emerald-600',
  },
  {
    title: 'Understand workflows',

    question:
      'Explain the main modules and workflows of the selected projects.',

    icon: Workflow,

    style: 'bg-amber-50 text-amber-600',
  },
]

export default function ChatEmptyState({
  onSuggestion,
  disabled,
}: ChatEmptyStateProps) {
  return (
    <div className="mx-auto max-w-3xl px-4 py-10 md:py-14">

      <div className="flex flex-col items-center text-center">

        <div className="mb-5 rounded-2xl bg-primary-light p-5">

          <Sparkles
            size={38}
            strokeWidth={1.7}
            className="text-primary"
          />

        </div>

        <h2 className="text-2xl font-semibold tracking-tight text-heading">
          What would you like to discover?
        </h2>

        <p className="mt-3 max-w-md text-sm leading-relaxed text-muted">
          Ask questions, explore technical concepts,
          compare documents and uncover useful
          insights from your knowledge base.
        </p>

      </div>

      <div className="mt-8 grid gap-3 sm:grid-cols-2">

        {suggestions.map((suggestion) => {
          const Icon = suggestion.icon

          return (
            <button
              key={suggestion.title}
              disabled={disabled}
              onClick={() =>
                onSuggestion(
                  suggestion.question
                )
              }
              className="group rounded-xl border border-line bg-white p-4 text-left transition-all hover:border-blue-200 hover:bg-blue-50/40 disabled:cursor-not-allowed disabled:opacity-50"
            >

              <div className="flex items-center justify-between">

                <div
                  className={`rounded-lg p-2.5 ${suggestion.style}`}
                >

                  <Icon size={20} />

                </div>

                <ArrowUpRight
                  size={17}
                  className="text-muted group-hover:text-primary"
                />

              </div>

              <h3 className="mt-4 text-sm font-semibold text-heading">
                {suggestion.title}
              </h3>

              <p className="mt-2 text-xs leading-relaxed text-muted">
                {suggestion.question}
              </p>

            </button>
          )
        })}

      </div>

    </div>
  )
}
