
import {
  useRef,
  useState,
} from 'react'

import {
  askQuestion,
  getAskError,
} from '../services/askService'


import type {
  AskRequest,
  ConversationTurn,
} from '../types/ask'

export default function useConversation() {
  const [turns, setTurns] =
    useState<ConversationTurn[]>([])

  const [isGenerating, setIsGenerating] =
    useState(false)

  const busyRef = useRef(false)

  function updateTurn(
    turnId: string,
    updates: Partial<ConversationTurn>
  ) {
    setTurns((previous) =>
      previous.map((turn) =>
        turn.id === turnId
          ? { ...turn, ...updates }
          : turn
      )
    )
  }

  async function generateResponse(
    turn: ConversationTurn
  ) {
    if (busyRef.current) return

    busyRef.current = true
    setIsGenerating(true)

    updateTurn(turn.id, {
      status: 'loading',
      error: undefined,
      result: undefined,
    })

    try {
      const result = await askQuestion(
        turn.request,
        turn.documentNames
      )

      updateTurn(turn.id, {
        status: 'success',
        result,
      })

    } catch (error) {
      updateTurn(turn.id, {
        status: 'error',
        error: getAskError(error),
      })

    } finally {
      busyRef.current = false
      setIsGenerating(false)
    }
  }

  async function sendQuestion(
    request: AskRequest,
    documentNames: string[]
  ) {
    if (busyRef.current) return

    if (!request.question.trim()) return

    if (documentNames.length === 0) return

    if (
      request.document_ids !== null &&
      request.document_ids.length === 0
    ) {
      return
    }

    const turn: ConversationTurn = {
      id: crypto.randomUUID(),

      request: {
        question: request.question.trim(),
        top_k: request.top_k,

        document_ids:
          request.document_ids === null
            ? null
            : [...request.document_ids],
      },

      documentNames: [...documentNames],

      createdAt: new Date().toISOString(),

      status: 'loading',
    }

    setTurns((previous) => [
      ...previous,
      turn,
    ])

    await generateResponse(turn)
  }

  async function retryTurn(
    turnId: string
  ) {
    if (busyRef.current) return

    const turn = turns.find(
      (item) => item.id === turnId
    )

    if (!turn) return

    await generateResponse(turn)
  }

  function clearConversation() {
    if (busyRef.current) return

    setTurns([])
  }

  return {
    turns,
    isGenerating,
    sendQuestion,
    retryTurn,
    clearConversation,
  }
}
