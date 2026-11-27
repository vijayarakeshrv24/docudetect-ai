
import { useEffect, useMemo, useState } from 'react'

import type { DocumentRecord } from '../types/document'

import type {
  DocumentSelection,
  DocumentSelectionMode,
  ResearchScopeStats,
} from '../types/ask'

const STORAGE_KEY = 'docudetect-document-selection'

function getInitialSelection(): DocumentSelection {
  const defaultSelection: DocumentSelection = {
    mode: 'all',
    selectedIds: [],
  }

  try {
    const storedValue = localStorage.getItem(STORAGE_KEY)

    if (!storedValue) return defaultSelection

    const parsed = JSON.parse(storedValue)

    if (parsed.mode !== 'all' && parsed.mode !== 'selected') {
      return defaultSelection
    }

    if (
      !Array.isArray(parsed.selectedIds) ||
      !parsed.selectedIds.every(
        (id: unknown) => typeof id === 'string'
      )
    ) {
      return defaultSelection
    }

    return {
      mode: parsed.mode,
      selectedIds: [...new Set<string>(parsed.selectedIds)],
    }
  } catch {
    return defaultSelection
  }
}

export default function useDocumentSelection(
  documents: DocumentRecord[],
  documentsLoaded: boolean
) {
  const [selection, setSelection] =
    useState<DocumentSelection>(getInitialSelection)

  const availableIds = useMemo(
    () => new Set(documents.map(doc => doc.document_id)),
    [documents]
  )

  // Derive valid selection without updating state in an effect.

  const validSelection = useMemo<DocumentSelection>(() => {
    if (!documentsLoaded) return selection

    const selectedIds = selection.selectedIds.filter(
      id => availableIds.has(id)
    )

    if (selectedIds.length === selection.selectedIds.length) {
      return selection
    }

    return {
      ...selection,
      selectedIds,
    }
  }, [selection, availableIds, documentsLoaded])

  // Synchronize the derived selection with browser storage.

  useEffect(() => {
    try {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify(validSelection)
      )
    } catch {
      // Selection works even if storage is unavailable.
    }
  }, [validSelection])

  function setMode(mode: DocumentSelectionMode) {
    setSelection({
      ...validSelection,
      mode,
    })
  }

  function toggleDocument(documentId: string) {
    if (!availableIds.has(documentId)) return

    setSelection(previous => {
      if (previous.mode !== 'selected') return previous

      const validIds = previous.selectedIds.filter(
        id => availableIds.has(id)
      )

      const alreadySelected = validIds.includes(documentId)

      return {
        ...previous,
        selectedIds: alreadySelected
          ? validIds.filter(id => id !== documentId)
          : [...validIds, documentId],
      }
    })
  }

  function selectAll() {
    setSelection({
      mode: 'selected',
      selectedIds: documents.map(doc => doc.document_id),
    })
  }

  function clearSelection() {
    setSelection({
      mode: 'selected',
      selectedIds: [],
    })
  }

  const selectedDocuments = useMemo(() => {
    if (validSelection.mode === 'all') {
      return documents
    }

    const selectedIds = new Set(validSelection.selectedIds)

    return documents.filter(
      doc => selectedIds.has(doc.document_id)
    )
  }, [documents, validSelection])

  const statistics = useMemo<ResearchScopeStats>(() => ({
    totalDocuments: selectedDocuments.length,

    totalPages: selectedDocuments.reduce(
      (total, doc) => total + doc.total_pages,
      0
    ),

    totalChunks: selectedDocuments.reduce(
      (total, doc) => total + doc.total_chunks,
      0
    ),
  }), [selectedDocuments])

  const documentIds: string[] | null =
    validSelection.mode === 'all'
      ? null
      : selectedDocuments.map(doc => doc.document_id)

  const isValid =
    documentsLoaded && selectedDocuments.length > 0

  return {
    mode: validSelection.mode,
    selectedIds: validSelection.selectedIds,
    selectedDocuments,
    statistics,
    documentIds,
    isValid,
    setMode,
    toggleDocument,
    selectAll,
    clearSelection,
  }
}
