
import {
  FileText,
  Eye,
  Trash2,
  Files,
  SearchX,
} from 'lucide-react'

import type {
  DocumentRecord,
} from '../../types/document'

interface DocumentTableProps {
  documents: DocumentRecord[]
  onView: (document: DocumentRecord) => void
  onDelete: (document: DocumentRecord) => void
  hasSearch: boolean
}

export default function DocumentTable({
  documents,
  onView,
  onDelete,
  hasSearch,
}: DocumentTableProps) {
  if (documents.length === 0) {
    const EmptyIcon = hasSearch ? SearchX : Files

    return (
      <div className="flex min-h-64 flex-col items-center justify-center p-8 text-center">

        <div className="mb-4 rounded-xl bg-slate-100 p-4">

          <EmptyIcon
            size={30}
            className="text-muted"
          />

        </div>

        <h3 className="font-semibold text-heading">
          {hasSearch
            ? 'No matching documents'
            : 'No documents uploaded'}
        </h3>

        <p className="mt-2 text-sm text-muted">
          {hasSearch
            ? 'Try searching with another filename.'
            : 'Upload your first PDF to start building your knowledge base.'}
        </p>

      </div>
    )
  }

  return (
    <div className="overflow-x-auto">

      <table className="w-full min-w-[650px] text-left">

        <thead className="border-y border-line bg-background">

          <tr className="text-xs font-semibold text-muted">

            <th className="px-6 py-4">
              Document name
            </th>

            <th className="px-4 py-4">
              Pages
            </th>

            <th className="px-4 py-4">
              Chunks
            </th>

            <th className="px-4 py-4">
              Status
            </th>

            <th className="px-6 py-4 text-right">
              Actions
            </th>

          </tr>

        </thead>

        <tbody className="divide-y divide-line">

          {documents.map((document) => (
            <tr
              key={document.document_id}
              className="transition-colors hover:bg-slate-50"
            >

              <td className="px-6 py-5">

                <div className="flex items-center gap-3">

                  <div className="shrink-0 rounded-lg bg-red-50 p-2.5">

                    <FileText
                      size={22}
                      className="text-red-500"
                    />

                  </div>

                  <div className="min-w-0">

                    <p
                      title={document.filename}
                      className="max-w-[300px] truncate text-sm font-medium text-heading"
                    >
                      {document.filename}
                    </p>

                    <p className="mt-1 text-xs text-muted">
                      PDF document
                    </p>

                  </div>

                </div>

              </td>

              <td className="px-4 py-5 text-sm text-body">
                {document.total_pages}
              </td>

              <td className="px-4 py-5 text-sm text-body">
                {document.total_chunks}
              </td>

              <td className="px-4 py-5">

                <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-medium text-success">

                  <span className="h-1.5 w-1.5 rounded-full bg-success" />

                  Indexed

                </span>

              </td>

              <td className="px-6 py-5">

                <div className="flex justify-end gap-2">

                  <button
                    title="View document details"
                    aria-label={`View ${document.filename}`}
                    onClick={() => onView(document)}
                    className="rounded-lg border border-line p-2 text-muted hover:border-blue-200 hover:bg-blue-50 hover:text-primary"
                  >
                    <Eye size={17} />
                  </button>

                  <button
                    title="Delete document"
                    aria-label={`Delete ${document.filename}`}
                    onClick={() => onDelete(document)}
                    className="rounded-lg border border-line p-2 text-muted hover:border-red-200 hover:bg-red-50 hover:text-danger"
                  >
                    <Trash2 size={17} />
                  </button>

                </div>

              </td>

            </tr>
          ))}

        </tbody>

      </table>

    </div>
  )
}
