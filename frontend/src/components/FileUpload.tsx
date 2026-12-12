import React, { useId, useRef, useState } from 'react'
import { FileCode2, FileText, FolderOpen, Upload, X } from 'lucide-react'

const DEFAULT_EXTENSIONS = ['.txt', '.md', '.pdf']
const DEFAULT_MAX_BYTES = 5 * 1024 * 1024 // 5 MB (matches backend rag.MAX_UPLOAD_BYTES)

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

function getFileIcon(filename: string) {
  const lower = filename.toLowerCase()
  if (lower.endsWith('.md')) return <FileCode2 className="h-4 w-4 shrink-0 text-violet-400" />
  if (lower.endsWith('.pdf')) return <FileText className="h-4 w-4 shrink-0 text-rose-400" />
  return <FileText className="h-4 w-4 shrink-0 text-aurora-cyan" />
}

export function FileUpload({
  file,
  onChange,
  accept = DEFAULT_EXTENSIONS,
  maxBytes = DEFAULT_MAX_BYTES,
  label = 'File (.txt, .md, .pdf)',
  required = false,
}: {
  file: File | null
  onChange: (file: File | null) => void
  accept?: string[]
  maxBytes?: number
  label?: string
  required?: boolean
}) {
  const inputId = useId()
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)
  const [validationError, setValidationError] = useState<string | null>(null)

  function validateAndSelect(candidate: File | null) {
    if (!candidate) {
      setValidationError(null)
      onChange(null)
      return
    }
    const lower = candidate.name.toLowerCase()
    const validExt = accept.some((ext) => lower.endsWith(ext.toLowerCase()))
    if (!validExt) {
      setValidationError(`Unsupported file type. Accepted formats: ${accept.join(', ')}`)
      onChange(null)
      if (inputRef.current) inputRef.current.value = ''
      return
    }
    if (candidate.size > maxBytes) {
      setValidationError(`File exceeds ${formatBytes(maxBytes)} limit.`)
      onChange(null)
      if (inputRef.current) inputRef.current.value = ''
      return
    }
    setValidationError(null)
    onChange(candidate)
  }

  function handleClear() {
    setValidationError(null)
    onChange(null)
    if (inputRef.current) inputRef.current.value = ''
  }

  function handleDrop(e: React.DragEvent) {
    e.preventDefault()
    e.stopPropagation()
    setDragging(false)
    const dropped = e.dataTransfer.files?.[0] || null
    validateAndSelect(dropped)
  }

  return (
    <div className="min-w-[260px] flex-1">
      <label htmlFor={inputId} className="block text-xs text-slate-400 mb-1">
        {label}
      </label>

      <div
        onDragEnter={(e) => {
          e.preventDefault()
          setDragging(true)
        }}
        onDragOver={(e) => {
          e.preventDefault()
          if (!dragging) setDragging(true)
        }}
        onDragLeave={(e) => {
          e.preventDefault()
          setDragging(false)
        }}
        onDrop={handleDrop}
        className={`flex flex-wrap items-center gap-2.5 rounded-xl border border-dashed px-3 py-2 transition-all duration-150 ${
          dragging
            ? 'border-aurora-cyan bg-cyan-400/10 shadow-[0_0_0_3px_rgba(34,211,238,0.14)]'
            : validationError
            ? 'border-rose-500/60 bg-rose-500/5'
            : 'border-slate-700/80 bg-obsidian-950/60 hover:border-aurora-cyan/50'
        }`}
      >
        <input
          ref={inputRef}
          id={inputId}
          type="file"
          required={required && !file}
          accept={accept.join(',')}
          onChange={(e) => validateAndSelect(e.target.files?.[0] || null)}
          className="sr-only"
        />

        <button
          type="button"
          onClick={() => inputRef.current?.click()}
          className="vigil-btn-secondary py-1.5 px-3 text-xs shrink-0"
        >
          <FolderOpen className="h-3.5 w-3.5 text-aurora-cyan" />
          Browse Files
        </button>

        {file ? (
          <div className="flex min-w-0 flex-1 items-center justify-between gap-2 rounded-lg border border-cyan-500/25 bg-cyan-400/10 px-2.5 py-1 text-xs">
            <div className="flex min-w-0 items-center gap-2">
              {getFileIcon(file.name)}
              <span className="truncate font-mono text-white">{file.name}</span>
              <span className="shrink-0 text-[10px] text-slate-400">{formatBytes(file.size)}</span>
            </div>
            <button
              type="button"
              onClick={handleClear}
              aria-label="Remove selected file"
              title="Remove selected file"
              className="rounded p-0.5 text-slate-400 transition-colors hover:bg-rose-500/20 hover:text-rose-300"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        ) : (
          <span className="inline-flex items-center gap-1.5 text-xs text-slate-400">
            <Upload className="h-3.5 w-3.5 shrink-0 text-slate-500" />
            Drag &amp; drop or browse ({accept.join(', ')})
          </span>
        )}
      </div>

      {validationError && (
        <p role="alert" className="mt-1.5 text-xs text-rose-400">
          {validationError}
        </p>
      )}
    </div>
  )
}
