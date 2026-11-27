
import {
  Send,
  LoaderCircle,
} from 'lucide-react'

import type {
  ReactNode,
  FormEvent,
  KeyboardEvent,
} from 'react'

interface ChatComposerProps {
  question: string

  onQuestionChange: (
    question: string
  ) => void

  onSubmit: () => void

  isGenerating: boolean

  isScopeValid: boolean

  sourceSelector: ReactNode
}

export default function ChatComposer({
  question,
  onQuestionChange,
  onSubmit,
  isGenerating,
  isScopeValid,
  sourceSelector,
}: ChatComposerProps) {
  const canSubmit =
    question.trim().length > 0 &&
    isScopeValid &&
    !isGenerating

  function handleSubmit(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault()

    if (canSubmit) {
      onSubmit()
    }
  }

  function handleKeyDown(
    event: KeyboardEvent<HTMLTextAreaElement>
  ) {
    if (event.nativeEvent.isComposing) {
      return
    }

    if (
      event.key === 'Enter' &&
      !event.shiftKey
    ) {
      event.preventDefault()

      if (canSubmit) {
        onSubmit()
      }
    }
  }

  return (
    <div className="border-t border-line bg-white p-4 md:p-5">

      <form
        onSubmit={handleSubmit}
        className="rounded-xl border border-line bg-background p-4 transition-colors focus-within:border-blue-300 focus-within:ring-2 focus-within:ring-blue-50"
      >

        <textarea
          value={question}
          onChange={(event) =>
            onQuestionChange(
              event.target.value
            )
          }
          onKeyDown={handleKeyDown}
          placeholder="Ask a question about your documents..."
          aria-label="Research question"
          rows={3}
          maxLength={4000}
          className="w-full resize-none bg-transparent text-sm leading-relaxed text-heading outline-none placeholder:text-muted"
        />

        <div className="mt-3 flex flex-wrap items-center justify-between gap-3 border-t border-line pt-3">

          <div className="min-w-0">{sourceSelector}</div>

          <div className="flex items-center gap-3">

            <span className="text-[11px] text-muted">
              {question.length}/4000
            </span>

            <button
              type="submit"
              disabled={!canSubmit}
              className="flex items-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-white transition-colors hover:bg-primary-hover disabled:cursor-not-allowed disabled:opacity-40"
            >

              {isGenerating ? (
                <LoaderCircle
                  size={17}
                  className="animate-spin"
                />
              ) : (
                <Send size={17} />
              )}

              {isGenerating
                ? 'Generating...'
                : 'Ask AI'}

            </button>

          </div>

        </div>

      </form>

      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-[11px] text-muted">

        <p>
          Enter to send · Shift + Enter for new line
        </p>

        <p>
          Each question is independent · Verification may take a minute or longer
        </p>

      </div>

    </div>
  )
}
