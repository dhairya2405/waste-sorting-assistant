import { useState, useCallback } from 'react'
import UploadZone from './components/UploadZone'
import ResultPanel from './components/ResultPanel'
import { CATEGORIES } from './categories'
import './App.css'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export default function App() {
  const [imagePreview, setImagePreview] = useState(null)
  const [status, setStatus] = useState('idle') // idle | scanning | done | error
  const [result, setResult] = useState(null)
  const [errorMsg, setErrorMsg] = useState('')

  const handleFile = useCallback(async (file) => {
    setImagePreview(URL.createObjectURL(file))
    setResult(null)
    setErrorMsg('')
    setStatus('scanning')

    try {
      const formData = new FormData()
      formData.append('file', file)
      const res = await fetch(`${API_URL}/predict`, { method: 'POST', body: formData })
      if (!res.ok) {
        const body = await res.json().catch(() => ({}))
        throw new Error(body.detail || `Server responded ${res.status}`)
      }
      const data = await res.json()
      setResult(data)
      setStatus('done')
    } catch (err) {
      setErrorMsg(err.message || 'Could not reach the sorting service.')
      setStatus('error')
    }
  }, [])

  const reset = () => {
    setImagePreview(null)
    setResult(null)
    setStatus('idle')
    setErrorMsg('')
  }

  return (
    <div className="page">
      <header className="hero">
        <span className="hero__eyebrow">WASTE SORTING ASSISTANT · INTAKE STATION</span>
        <h1 className="hero__title">Drop it in.<br />We'll call the bin.</h1>
        <p className="hero__sub">
          Upload a photo of a single item and the classifier will route it to one of six streams.
        </p>
      </header>

      <div className="legend" aria-label="Recognized categories">
        {Object.entries(CATEGORIES).map(([key, meta]) => (
          <div className="legend__chip" key={key}>
            <span className="legend__dot" style={{ background: meta.color }} />
            {meta.label}
          </div>
        ))}
      </div>

      <main className="stage">
        <div className="stage__intake">
          {!imagePreview ? (
            <UploadZone onFileSelected={handleFile} disabled={status === 'scanning'} />
          ) : (
            <div className="preview">
              <div className={`preview__frame ${status === 'scanning' ? 'is-scanning' : ''}`}>
                <img src={imagePreview} alt="Uploaded item to sort" />
                {status === 'scanning' && <div className="scan-line" />}
              </div>
              {status !== 'scanning' && (
                <button className="btn-ghost" onClick={reset}>Sort another item</button>
              )}
            </div>
          )}
        </div>

        <div className="stage__result">
          {status === 'idle' && (
            <div className="placeholder">
              <p>Awaiting an item.</p>
              <p className="placeholder__sub">Results will appear here once an image is scanned.</p>
            </div>
          )}
          {status === 'scanning' && (
            <div className="placeholder">
              <p className="scanning-text">ANALYZING<span className="dots"><span>.</span><span>.</span><span>.</span></span></p>
            </div>
          )}
          {status === 'error' && (
            <div className="placeholder placeholder--error">
              <p>Sort failed.</p>
              <p className="placeholder__sub">{errorMsg}</p>
              <button className="btn-ghost" onClick={reset}>Try again</button>
            </div>
          )}
          {status === 'done' && result && <ResultPanel result={result} />}
        </div>
      </main>

      <footer className="footer">
        <span>Model runs locally via a Python/FastAPI backend — no images are stored.</span>
      </footer>
    </div>
  )
}
