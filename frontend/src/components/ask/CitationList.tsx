import { useState } from 'react'
import { Quote, FileText, ChevronDown, ChevronUp, ChevronRight, Database } from 'lucide-react'
import type { CitationSource } from '../../types/ask'
interface CitationListProps {
  sources: CitationSource[]
  totalSources: number
  totalRetrievedSources: number
  mode: 'mock' | 'live'
  onSelectSource: (sourceId: number) => void
}
export default function CitationList({ sources, totalSources, totalRetrievedSources, mode, onSelectSource }: CitationListProps) {
  const [expanded, setExpanded] = useState(false)
  return <section className="overflow-hidden rounded-xl border border-line bg-white">
    <button type="button" aria-expanded={expanded} onClick={() => setExpanded(v => !v)} className="flex w-full items-center justify-between gap-3 p-3 text-left hover:bg-slate-50">
      <span className="flex items-center gap-2 text-sm font-semibold text-heading"><Quote size={18} className="text-primary"/> Supporting sources</span>
      <span className="flex items-center gap-2 text-xs text-muted">{totalSources} cited {expanded ? <ChevronUp size={16}/> : <ChevronDown size={16}/>}</span>
    </button>
    {expanded && <div className="space-y-3 border-t border-line p-4">
      <div className="grid grid-cols-2 gap-3">{[['Cited sources', totalSources], ['Context sources', totalRetrievedSources]].map(([label,value]) => <div key={label} className="rounded-lg border border-line bg-background p-3"><p className="text-xs text-muted">{label}</p><p className="text-xl font-semibold text-heading">{value}</p></div>)}</div>
      {mode === 'mock' && <p className="rounded-md bg-amber-50 p-2 text-xs text-amber-700">Demo sources — not retrieved from your uploaded documents.</p>}
      {sources.length === 0 && <div className="flex flex-col items-center py-5 text-xs text-muted"><Database size={24}/><p>No cited sources</p></div>}
      {sources.map(source => <button type="button" key={source.source_id} onClick={() => onSelectSource(source.source_id)} className="flex w-full items-center gap-3 rounded-lg border border-line p-3 text-left hover:bg-blue-50/40"><FileText size={20} className="shrink-0 text-red-500"/><span className="min-w-0 flex-1"><span className="block text-xs font-semibold text-primary">SOURCE {source.source_id}</span><span className="block break-all text-xs text-heading">{source.filename}</span><span className="block text-xs text-muted">Page {source.page_number} · Chunk {source.chunk_id}</span></span><ChevronRight size={16}/></button>)}
    </div>}
  </section>
}
