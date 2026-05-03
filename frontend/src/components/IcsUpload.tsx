import { useState } from 'react'
import { eventsAPI, windowsAPI } from '../api/client'
import { useDataStore } from '../store/data'

export default function IcsUpload() {
  const [file, setFile] = useState<File | null>(null)
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const setMealWindows = useDataStore((s) => s.setMealWindows)

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0]
    if (selectedFile) {
      setFile(selectedFile)
      setError('')
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!file) {
      setError('Please select a file')
      return
    }

    setLoading(true)
    setMessage('')
    setError('')

    try {
      // Upload ICS
      const uploadResponse = await eventsAPI.uploadICS(file)
      setMessage(`Successfully imported ${uploadResponse.data.count} events`)

      // Regenerate windows
      await windowsAPI.regenerate()

      // Fetch new windows
      const windowsResponse = await windowsAPI.list()
      setMealWindows(windowsResponse.data)

      setFile(null)
      const input = document.querySelector('input[type="file"]') as HTMLInputElement
      if (input) input.value = ''
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to upload calendar')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="bg-cream-50 p-6 rounded-lg shadow-card border border-warmgray-300">
      <h2 className="text-xl font-bold mb-6 text-warmblack">Import Calendar (ICS)</h2>

      {message && (
        <div className="mb-4 p-3 bg-warmgray-300 text-warmblack rounded-lg border border-warmgray-400">
          {message}
        </div>
      )}

      {error && (
        <div className="mb-4 p-3 bg-warmgray-300 text-warmblack rounded-lg border border-warmgray-400">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="border-2 border-dashed border-warmgray-300 rounded-lg p-6 text-center bg-cream-100">
          <input
            type="file"
            accept=".ics"
            onChange={handleFileChange}
            className="block w-full"
          />
          {file && (
            <p className="mt-2 text-sm text-warmgray-600">
              Selected: {file.name}
            </p>
          )}
        </div>

        <button
          type="submit"
          disabled={loading || !file}
          className="w-full bg-taupe-600 text-cream-50 py-2 rounded-lg hover:bg-taupe-700 disabled:opacity-50 font-medium shadow-card hover:shadow-card-hover transition"
        >
          {loading ? 'Uploading...' : 'Upload Calendar'}
        </button>
      </form>
    </div>
  )
}
