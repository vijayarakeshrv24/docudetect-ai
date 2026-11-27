
import {
  useEffect,
  useRef,
  useState,
} from 'react'

import {
  BrainCircuit,
  SquarePen,
  X,
} from 'lucide-react'

import DocumentSelector from
  '../components/ask/DocumentSelector'

import ChatMessage from
  '../components/ask/ChatMessage'

import ChatComposer from
  '../components/ask/ChatComposer'

import ChatEmptyState from
  '../components/ask/ChatEmptyState'

import useDocumentSelection from
  '../hooks/useDocumentSelection'

import useConversation from
  '../hooks/useConversation'

import {
  getDocuments,
  getApiError,
} from '../services/documentService'

import type {
  DocumentRecord,
} from '../types/document'

import type {
  AskRequest,
} from '../types/ask'

export default function AskPage() {
  const [documents, setDocuments] =
    useState<DocumentRecord[]>([])

  const [loading, setLoading] =
    useState(true)

  const [error, setError] =
    useState<string | null>(null)

  const [refreshKey, setRefreshKey] =
    useState(0)

  const [question, setQuestion] =
    useState('')

  const [confirmClear, setConfirmClear] =
    useState(false)

  const chatContainerRef =
    useRef<HTMLDivElement>(null)

  const conversation = useConversation()

  const selection = useDocumentSelection(
    documents,
    !loading && !error
  )

  useEffect(() => {
    const controller = new AbortController()

    async function fetchDocuments() {
      setLoading(true)
      setError(null)

      try {
        const result = await getDocuments(
          controller.signal
        )

        if (!controller.signal.aborted) {
          setDocuments(result)
        }

      } catch (error) {
        if (!controller.signal.aborted) {
          setError(getApiError(error))
        }

      } finally {
        if (!controller.signal.aborted) {
          setLoading(false)
        }
      }
    }

    void fetchDocuments()

    return () => controller.abort()
  }, [refreshKey])

  // Scroll inside the conversation container.

  useEffect(() => {
    const container =
      chatContainerRef.current

    if (!container) return

    container.scrollTo({
      top: container.scrollHeight,
      behavior: 'smooth',
    })
  }, [conversation.turns])

  function refreshDocuments() {
    setRefreshKey(
      (previous) => previous + 1
    )
  }

  function handleSubmit() {
    const trimmedQuestion =
      question.trim()

    if (
      !trimmedQuestion ||
      !selection.isValid ||
      conversation.isGenerating
    ) {
      return
    }

    const request: AskRequest = {
      question: trimmedQuestion,

      top_k: 5,

      document_ids:
        selection.selectedDocuments.map(document => document.document_id),
    }

    const documentNames =
      selection.selectedDocuments.map(
        (document) => document.filename
      )

    setQuestion('')

    void conversation.sendQuestion(
      request,
      documentNames
    )
  }

  function handleNewConversation() {
    if (conversation.isGenerating) {
      return
    }

    if (conversation.turns.length > 0) {
      setConfirmClear(true)
    } else {
      setQuestion('')
    }
  }

  function confirmNewConversation() {
    conversation.clearConversation()

    setQuestion('')
    setConfirmClear(false)
  }

  return (
    <div className="space-y-6">

          <section className="flex min-w-0 flex-col rounded-xl border border-line bg-white shadow-sm">

            {/* Conversation header */}

            <header className="flex flex-wrap items-center justify-between gap-3 border-b border-line p-5">

              <div className="flex items-center gap-3">

                <div className="rounded-xl bg-primary-light p-3">

                  <BrainCircuit
                    size={23}
                    className="text-primary"
                  />

                </div>

                <div>

                  <h2 className="text-sm font-semibold text-heading">
                    Research conversation
                  </h2>

                  <p className="mt-1 text-xs text-muted">
                    {conversation.turns.length}
                    {' '}questions in this session
                  </p>

                </div>

              </div>

              <button
                onClick={handleNewConversation}
                disabled={
                  conversation.isGenerating
                }
                className="flex items-center gap-2 rounded-lg border border-line px-3 py-2.5 text-xs font-medium text-body hover:bg-slate-50 disabled:opacity-50"
              >

                <SquarePen size={16} />

                New conversation

              </button>

            </header>

            {/* Conversation messages */}

            <div
              ref={chatContainerRef}
              className="min-h-[280px] h-[calc(100dvh-320px)] overflow-y-auto scroll-smooth"
              aria-label="Research conversation messages"
            >

              {conversation.turns.length === 0
                ? (
                  <ChatEmptyState
                    disabled={
                      !selection.isValid
                    }
                    onSuggestion={
                      setQuestion
                    }
                  />
                ) : (
                  <div className="space-y-8 p-4 md:p-6">

                    {conversation.turns.map(
                      (turn) => (
                        <ChatMessage
                          key={turn.id}
                          turn={turn}
                          isGenerating={
                            conversation.isGenerating
                          }
                          onRetry={(turnId) => {
                            void conversation
                              .retryTurn(turnId)
                          }}
                        />
                      )
                    )}

                  </div>
                )}

            </div>

            {/* Question composer */}

            <ChatComposer
              question={question}
              onQuestionChange={setQuestion}
              onSubmit={handleSubmit}
              isGenerating={
                conversation.isGenerating
              }
              isScopeValid={
                selection.isValid
              }
              sourceSelector={<DocumentSelector
            documents={documents}
            mode={selection.mode}
            selectedIds={selection.selectedIds}
            selectedCount={
              selection.selectedDocuments.length
            }
            loading={loading}
            error={error}
            onModeChange={selection.setMode}
            onToggle={selection.toggleDocument}
            onSelectAll={selection.selectAll}
            onClear={selection.clearSelection}
            onRefresh={refreshDocuments}
          />}
            />

          </section>

      {/* New conversation confirmation */}

      {confirmClear && (
        <div className="fixed inset-0 z-[70] flex items-center justify-center p-4">

          <button
            aria-label="Cancel new conversation"
            onClick={() =>
              setConfirmClear(false)
            }
            className="absolute inset-0 bg-slate-900/30 backdrop-blur-sm"
          />

          <section
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="clear-chat-title"
            className="relative w-full max-w-md rounded-2xl border border-line bg-white p-6 shadow-xl"
          >

            <div className="flex items-center justify-between">

              <div className="rounded-xl bg-primary-light p-3">

                <SquarePen
                  size={24}
                  className="text-primary"
                />

              </div>

              <button
                aria-label="Close confirmation"
                onClick={() =>
                  setConfirmClear(false)
                }
                className="rounded-lg p-2 text-muted hover:bg-slate-100"
              >

                <X size={20} />

              </button>

            </div>

            <h2
              id="clear-chat-title"
              className="mt-5 text-xl font-semibold text-heading"
            >
              Start a new conversation?
            </h2>

            <p className="mt-3 text-sm leading-relaxed text-muted">
              Your current conversation will
              be cleared. Your uploaded documents
              and document selection will remain
              unchanged.
            </p>

            <div className="mt-6 flex justify-end gap-3">

              <button
                autoFocus
                onClick={() =>
                  setConfirmClear(false)
                }
                className="rounded-lg border border-line px-4 py-2.5 text-sm font-medium text-body hover:bg-slate-50"
              >
                Cancel
              </button>

              <button
                onClick={
                  confirmNewConversation
                }
                className="rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-white hover:bg-primary-hover"
              >
                New conversation
              </button>

            </div>

          </section>

        </div>
      )}

    </div>
  )
}
