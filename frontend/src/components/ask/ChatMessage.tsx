import { useCallback, useEffect, useState } from "react";

import {
  UserRound,
  Sparkles,
  Copy,
  Check,
  RotateCcw,
  AlertCircle,
  Clock3,
  Files,
} from "lucide-react";

import ChatLoading from "./ChatLoading";

import CitationMarkdown from "./CitationMarkdown";

import CitationList from "./CitationList";

import EvidencePanel from "./EvidencePanel";
import GroundingPanel from "./GroundingPanel";

import type { ConversationTurn } from "../../types/ask";

interface ChatMessageProps {
  turn: ConversationTurn;

  onRetry: (turnId: string) => void;

  isGenerating: boolean;
}

export default function ChatMessage({
  turn,
  onRetry,
  isGenerating,
}: ChatMessageProps) {
  const [copyStatus, setCopyStatus] = useState<"idle" | "copied" | "failed">(
    "idle",
  );

  const [activeSourceId, setActiveSourceId] = useState<number | null>(null);

  const activeSource = turn.result?.sources.find(
    (source) => source.source_id === activeSourceId,
  );

  const closeEvidence = useCallback(() => {
    setActiveSourceId(null);
  }, []);

  useEffect(() => {
    if (copyStatus === "idle") return;

    const timeout = window.setTimeout(() => setCopyStatus("idle"), 2000);

    return () => window.clearTimeout(timeout);
  }, [copyStatus]);

  async function copyAnswer() {
    if (!turn.result) return;

    try {
      await navigator.clipboard.writeText(turn.result.answer);

      setCopyStatus("copied");
    } catch {
      setCopyStatus("failed");
    }
  }

  function handleRetry() {
    setActiveSourceId(null);
    setCopyStatus("idle");
    onRetry(turn.id);
  }

  function handleCitationClick(sourceId: number) {
    const exists = turn.result?.sources.some(
      (source) => source.source_id === sourceId,
    );

    if (exists) {
      setActiveSourceId(sourceId);
    }
  }

  const formattedTime = new Date(turn.createdAt).toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  });
  return (
    <article className="space-y-6">
      {/* User question */}

      <div className="flex items-start justify-end gap-3">
        <div className="max-w-[90%] space-y-2">
          <div className="flex items-center justify-end gap-2">
            <span className="text-[11px] text-muted">{formattedTime}</span>

            <span className="text-xs font-semibold text-heading">You</span>
          </div>

          <div className="whitespace-pre-wrap break-words rounded-2xl rounded-tr-sm border border-blue-100 bg-primary-light px-5 py-4 text-sm leading-relaxed text-heading">
            {turn.request.question}
          </div>

          <div className="flex items-center justify-end gap-1.5 text-[11px] text-muted">
            <Files size={13} />
            {turn.documentNames.length} documents
          </div>
        </div>

        <div className="shrink-0 rounded-xl bg-slate-100 p-2.5">
          <UserRound size={20} className="text-slate-600" />
        </div>
      </div>

      {/* Assistant response */}

      <div className="flex items-start gap-3">
        <div className="shrink-0 rounded-xl bg-primary-light p-2.5">
          <Sparkles size={20} className="text-primary" />
        </div>

        <div className="min-w-0 flex-1 space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-sm font-semibold text-heading">
              DocuDetect AI
            </h3>

            <span
              className={
                turn.result?.mode === "live"
                  ? "rounded-md bg-emerald-50 px-2 py-0.5 text-[10px] font-medium text-success"
                  : "rounded-md bg-slate-100 px-2 py-0.5 text-[10px] font-medium text-muted"
              }
            >
              {turn.result?.mode === "live" ? "Live response" : turn.status === "loading" ? "Processing" : "Request failed"}
            </span>
          </div>

          {/* Loading */}

          {turn.status === "loading" && <ChatLoading />}

          {/* Error */}

          {turn.status === "error" && (
            <div
              role="alert"
              className="rounded-xl border border-red-200 bg-red-50 p-4"
            >
              <div className="flex items-start gap-3">
                <AlertCircle size={20} className="shrink-0 text-danger" />

                <div>
                  <p className="text-sm font-semibold text-danger">
                    Unable to generate an answer
                  </p>

                  <p className="mt-2 text-xs leading-relaxed text-red-700">
                    {turn.error}
                  </p>

                  <button
                    type="button"
                    onClick={handleRetry}
                    disabled={isGenerating}
                    className="mt-4 flex items-center gap-2 rounded-lg border border-red-200 bg-white px-3 py-2 text-xs font-medium text-danger hover:bg-red-100 disabled:opacity-50"
                  >
                    <RotateCcw size={14} />
                    Try again
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Successful answer */}

          {turn.status === "success" && turn.result && (
            <>
              {/* Markdown with clickable citations */}

              <CitationMarkdown
                answer={turn.result.answer}
                sources={turn.result.sources}
                onCitationClick={handleCitationClick}
              />

              {/* Response actions */}

              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() => void copyAnswer()}
                    className="flex items-center gap-1.5 rounded-lg border border-line px-3 py-2 text-xs text-muted hover:bg-slate-50 hover:text-primary"
                  >
                    {copyStatus === "copied" ? (
                      <Check size={15} />
                    ) : (
                      <Copy size={15} />
                    )}

                    {copyStatus === "copied"
                      ? "Copied"
                      : copyStatus === "failed"
                        ? "Copy failed"
                        : "Copy"}
                  </button>

                  <button
                    type="button"
                    onClick={handleRetry}
                    disabled={isGenerating}
                    className="flex items-center gap-1.5 rounded-lg border border-line px-3 py-2 text-xs text-muted hover:bg-slate-50 hover:text-primary disabled:opacity-50"
                  >
                    <RotateCcw size={15} />
                    Regenerate
                  </button>
                </div>

                <div className="flex items-center gap-1.5 text-[11px] text-muted">
                  <Clock3 size={14} />
                  {(turn.result.responseTimeMs / 1000).toFixed(2)}s
                </div>
              </div>

              {/* Supporting source cards */}

              <CitationList
                sources={turn.result.sources}
                totalSources={turn.result.totalSources}
                totalRetrievedSources={turn.result.totalRetrievedSources}
                mode={turn.result.mode}
                onSelectSource={handleCitationClick}
              />

              {/* Grounding analysis */}

              {turn.result.grounding && (
                <GroundingPanel
                  report={turn.result.grounding}
                  sources={turn.result.sources}
                  mode={turn.result.mode}
                  onCitationClick={handleCitationClick}
                />
              )}

              {/* Evidence inspector */}

              {activeSource && (
                <EvidencePanel
                  source={activeSource}
                  sources={turn.result.sources}
                  mode={turn.result.mode}
                  onClose={closeEvidence}
                  onSelectSource={handleCitationClick}
                />
              )}
            </>
          )}
        </div>
      </div>
    </article>
  );
}
