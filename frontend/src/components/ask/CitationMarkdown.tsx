
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

import type {
  CitationSource,
} from '../../types/ask'

interface CitationMarkdownProps {
  answer: string

  sources: CitationSource[]

  onCitationClick: (
    sourceId: number
  ) => void
}

// Minimal Markdown syntax-tree structure.

interface MarkdownNode {
  type: string
  value?: string
  url?: string
  children?: MarkdownNode[]
}

// Transform citation text into internal links.
// Code blocks and existing links are left untouched.

function remarkCitations() {
  return function transform(
    tree: MarkdownNode
  ) {
    function visit(node: MarkdownNode) {
      if (
        node.type === 'code' ||
        node.type === 'inlineCode' ||
        node.type === 'link' ||
        node.type === 'linkReference'
      ) {
        return
      }

      if (!node.children) return

      const nextChildren: MarkdownNode[] = []

      for (const child of node.children) {
        if (
          child.type !== 'text' ||
          typeof child.value !== 'string'
        ) {
          visit(child)
          nextChildren.push(child)
          continue
        }

        const text = child.value

        const pattern =
          /\[Source\s+(\d+)\]/gi

        let lastIndex = 0

        for (const match of text.matchAll(pattern)) {
          const index = match.index ?? 0

          if (index > lastIndex) {
            nextChildren.push({
              type: 'text',

              value: text.slice(
                lastIndex,
                index
              ),
            })
          }

          nextChildren.push({
            type: 'link',

            url: `#docudetect-source-${match[1]}`,

            children: [
              {
                type: 'text',

                value: `Source ${match[1]}`,
              },
            ],
          })

          lastIndex =
            index + match[0].length
        }

        if (lastIndex < text.length) {
          nextChildren.push({
            type: 'text',

            value: text.slice(lastIndex),
          })
        }
      }

      node.children = nextChildren
    }

    visit(tree)
  }
}

export default function CitationMarkdown({
  answer,
  sources,
  onCitationClick,
}: CitationMarkdownProps) {
  const sourceMap = new Map(
    sources.map((source) => [
      source.source_id,
      source,
    ])
  )

  return (
    <div className="answer-markdown rounded-xl border border-line bg-white p-5">

      <ReactMarkdown
        remarkPlugins={[
          remarkGfm,
          remarkCitations,
        ]}
        skipHtml
        components={{
          table: ({ children }) => (
            <div className="my-4 overflow-x-auto">

              <table>
                {children}
              </table>

            </div>
          ),

          a: ({ href, children }) => {
            const citationMatch =
              href?.match(
                /^#docudetect-source-(\d+)$/
              )

            if (citationMatch) {
              const sourceId = Number(
                citationMatch[1]
              )

              const source =
                sourceMap.get(sourceId)

              if (!source) {
                return (
                  <span
                    title="Citation metadata unavailable"
                    className="inline-flex rounded-md border border-amber-200 bg-amber-50 px-1.5 py-0.5 text-[11px] font-medium text-amber-700"
                  >
                    Unavailable source {sourceId}
                  </span>
                )
              }

              return (
                <button
                  type="button"
                  title={`${source.filename} — Page ${source.page_number}`}
                  aria-label={`Inspect Source ${sourceId}`}
                  onClick={() =>
                    onCitationClick(sourceId)
                  }
                  className="mx-0.5 inline-flex items-center rounded-md border border-blue-100 bg-primary-light px-1.5 py-0.5 align-baseline text-[11px] font-semibold leading-4 text-primary transition-colors hover:border-blue-300 hover:bg-blue-100"
                >
                  Source {sourceId}
                </button>
              )
            }

            return (
              <a
                href={href}
                target="_blank"
                rel="noopener noreferrer"
              >
                {children}
              </a>
            )
          },

          img: ({ alt }) => (
            <span>
              {alt || 'Image omitted'}
            </span>
          ),
        }}
      >

        {answer}

      </ReactMarkdown>

    </div>
  )
}
