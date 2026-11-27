
import { useRef, useState } from 'react'

import type { DragEvent } from 'react'

import {
  CloudUpload,
  FileText,
  X,
  Upload,
  LoaderCircle,
  CheckCircle2,
  AlertCircle,
} from 'lucide-react'

import {
  uploadDocument,
  getApiError,
} from '../../services/documentService'

import type {
  UploadItem,
} from '../../types/document'

interface DocumentUploadProps {
  onUploadComplete: () => void
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`
  }

  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`
  }

  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export default function DocumentUpload({
  onUploadComplete,
}: DocumentUploadProps) {
  const inputRef = useRef<HTMLInputElement>(null)

  const [items, setItems] =
    useState<UploadItem[]>([])

  const [dragging, setDragging] = useState(false)

  const [uploading, setUploading] = useState(false)

  const [validationError, setValidationError] =
    useState<string | null>(null)

  function addFiles(files: File[]) {
    if (uploading) return

    const validFiles: UploadItem[] = []
    const rejectedFiles: string[] = []

    for (const file of files) {
      const isPdf =
        file.name.toLowerCase().endsWith('.pdf')

      if (!isPdf || file.size === 0) {
        rejectedFiles.push(file.name)
        continue
      }

      validFiles.push({
        id: crypto.randomUUID(),
        file,
        progress: 0,
        status: 'pending',
      })
    }

    setValidationError(
      rejectedFiles.length > 0
        ? `Invalid or empty PDF files: ${rejectedFiles.join(', ')}`
        : null
    )

    setItems((previous) => {
      const next = [...previous]

      for (const item of validFiles) {
        const duplicate = next.some(
          (existing) =>
            existing.file.name === item.file.name &&
            existing.file.size === item.file.size &&
            existing.file.lastModified ===
              item.file.lastModified
        )

        if (!duplicate) {
          next.push(item)
        }
      }

      return next
    })
  }

  function handleDrop(
    event: DragEvent<HTMLDivElement>
  ) {
    event.preventDefault()
    setDragging(false)

    addFiles(Array.from(event.dataTransfer.files))
  }

  function updateItem(
    id: string,
    updates: Partial<UploadItem>
  ) {
    setItems((previous) =>
      previous.map((item) =>
        item.id === id
          ? { ...item, ...updates }
          : item
      )
    )
  }

  function removeItem(id: string) {
    if (uploading) return

    setItems((previous) =>
      previous.filter((item) => item.id !== id)
    )
  }

  async function handleUpload() {
    if (uploading) return

    const pendingItems = items.filter(
      (item) => item.status === 'pending'
    )

    if (pendingItems.length === 0) return

    setUploading(true)
    setValidationError(null)

    try {
      for (const item of pendingItems) {
        updateItem(item.id, {
          status: 'uploading',
          progress: 0,
          error: undefined,
        })

        try {
          await uploadDocument(
            item.file,
            (progress) => {
              updateItem(item.id, {
                progress,
                status:
                  progress >= 100
                    ? 'processing'
                    : 'uploading',
              })
            }
          )

          updateItem(item.id, {
            status: 'success',
            progress: 100,
          })
        } catch (error) {
          updateItem(item.id, {
            status: 'error',
            error: getApiError(error),
          })
        }
      }
    } finally {
      setUploading(false)
      onUploadComplete()
    }
  }

  const pendingCount = items.filter(
    (item) => item.status === 'pending'
  ).length

  const completedCount = items.filter(
    (item) => item.status === 'success'
  ).length

  return (
    <section className="rounded-xl border border-line bg-white p-6 shadow-sm">

      <div className="mb-5">

        <h2 className="text-lg font-semibold text-heading">
          Upload documents
        </h2>

        <p className="mt-1 text-sm text-muted">
          Add technical PDFs to your searchable knowledge base.
        </p>

      </div>

      <input
        ref={inputRef}
        type="file"
        accept=".pdf,application/pdf"
        multiple
        disabled={uploading}
        className="hidden"
        onChange={(event) => {
          addFiles(
            Array.from(event.target.files ?? [])
          )

          event.target.value = ''
        }}
      />

      {/* Drag and drop area */}

      <div
        onDragOver={(event) => {
          event.preventDefault()

          if (!uploading) {
            setDragging(true)
          }
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        className={`
          flex flex-col items-center justify-center
          rounded-xl border-2 border-dashed
          p-8 text-center transition-colors
          ${
            dragging
              ? 'border-primary bg-blue-50'
              : 'border-slate-200 bg-background'
          }
          ${uploading ? 'opacity-60' : ''}
        `}
      >

        <div className="mb-4 rounded-2xl bg-primary-light p-4">

          <CloudUpload
            size={38}
            strokeWidth={1.6}
            className="text-primary"
          />

        </div>

        <h3 className="font-semibold text-heading">
          Drag and drop your PDF files here
        </h3>

        <p className="mt-2 text-sm text-muted">
          or browse files from your computer
        </p>

        <button
          type="button"
          disabled={uploading}
          onClick={() => inputRef.current?.click()}
          className="mt-5 rounded-lg bg-primary px-5 py-2.5 text-sm font-medium text-white hover:bg-primary-hover disabled:opacity-50"
        >
          Browse files
        </button>

        <p className="mt-4 text-xs text-muted">
          Supported format: PDF · Multiple files allowed
        </p>

      </div>

      {/* Validation errors */}

      {validationError && (
        <div
          role="alert"
          className="mt-4 flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-danger"
        >
          <AlertCircle
            size={18}
            className="mt-0.5 shrink-0"
          />

          {validationError}
        </div>
      )}

      {/* Selected files */}

      {items.length > 0 && (
        <div className="mt-6 space-y-3">

          <div className="flex items-center justify-between">

            <h3 className="text-sm font-semibold text-heading">
              Selected files ({items.length})
            </h3>

            <button
              disabled={uploading}
              onClick={() => {
                setItems([])
                setValidationError(null)
              }}
              className="text-xs font-medium text-muted hover:text-danger disabled:opacity-50"
            >
              Clear list
            </button>

          </div>

          {items.map((item) => (
            <div
              key={item.id}
              className="rounded-lg border border-line bg-white p-4"
            >

              <div className="flex items-start gap-3">

                <div className="rounded-lg bg-red-50 p-2.5">

                  <FileText
                    size={22}
                    className="text-red-500"
                  />

                </div>

                <div className="min-w-0 flex-1">

                  <p className="break-all text-sm font-medium text-heading">
                    {item.file.name}
                  </p>

                  <p className="mt-1 text-xs text-muted">
                    {formatFileSize(item.file.size)}
                  </p>

                  <div className="mt-2 text-xs">

                    {item.status === 'pending' && (
                      <span className="text-muted">
                        Ready to upload
                      </span>
                    )}

                    {item.status === 'uploading' && (
                      <span className="text-primary">
                        Uploading... {item.progress}%
                      </span>
                    )}

                    {item.status === 'processing' && (
                      <span className="flex items-center gap-2 text-primary">

                        <LoaderCircle
                          size={14}
                          className="animate-spin"
                        />

                        Extracting and indexing document...

                      </span>
                    )}

                    {item.status === 'success' && (
                      <span className="flex items-center gap-2 font-medium text-success">

                        <CheckCircle2 size={15} />

                        Indexed successfully

                      </span>
                    )}

                    {item.status === 'error' && (
                      <span className="text-danger">
                        {item.error}
                      </span>
                    )}

                  </div>

                </div>

                {!uploading && (
                  <button
                    onClick={() => removeItem(item.id)}
                    aria-label={`Remove ${item.file.name} from upload list`}
                    className="rounded-md p-1.5 text-muted hover:bg-slate-100"
                  >
                    <X size={18} />
                  </button>
                )}

              </div>

              {item.status === 'uploading' && (
                <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-slate-100">

                  <div
                    className="h-full rounded-full bg-primary transition-all"
                    style={{
                      width: `${item.progress}%`,
                    }}
                  />

                </div>
              )}

            </div>
          ))}

          <div className="flex flex-wrap items-center justify-between gap-3 pt-3">

            <p className="text-xs text-muted">
              {completedCount} indexed · {pendingCount} pending
            </p>

            <button
              onClick={() => void handleUpload()}
              disabled={uploading || pendingCount === 0}
              className="flex items-center gap-2 rounded-lg bg-primary px-5 py-2.5 text-sm font-medium text-white hover:bg-primary-hover disabled:opacity-50"
            >

              {uploading ? (
                <LoaderCircle
                  size={17}
                  className="animate-spin"
                />
              ) : (
                <Upload size={17} />
              )}

              {uploading
                ? 'Processing documents...'
                : `Upload ${pendingCount} ${pendingCount === 1 ? 'file' : 'files'}`}

            </button>

          </div>

        </div>
      )}

    </section>
  )
}
