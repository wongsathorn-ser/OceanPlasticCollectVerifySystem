// F4 · Verification - CHG-003 spot-check of auto-verified records.
// A set percentage (10 % by default) of auto-verified records is picked at random.
// Confirm keeps the record verified. Reject reverses it (the crew's reward is
// reversed too) and the boat loses auto-verification for 30 days.
import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { confirmSpotCheck, getSpotChecks, rejectSpotCheck } from '../api.js'
import AutoVerifiedTag from '../components/AutoVerifiedTag.jsx'
import RejectDialog from '../components/RejectDialog.jsx'
import VerifyTabs from '../components/VerifyTabs.jsx'

function formatDate(value) {
  return new Date(value).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })
}

export default function SpotCheckPage() {
  const [records, setRecords] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [busyId, setBusyId] = useState(null)
  const [rejecting, setRejecting] = useState(null) // record being rejected

  useEffect(() => {
    let active = true
    getSpotChecks()
      .then((items) => {
        if (active) setRecords(items)
      })
      .catch(() => {
        if (active) setError('Could not load the spot-checks.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  function removeRow(recordId) {
    setRecords((current) => current.filter((record) => record.id !== recordId))
  }

  async function handleConfirm(record) {
    setError('')
    setMessage('')
    setBusyId(record.id)
    try {
      await confirmSpotCheck(record.id)
      removeRow(record.id)
      setMessage(`${record.recordNumber} confirmed. It stays verified.`)
    } catch (err) {
      setError(err.detail || 'Could not confirm the spot-check.')
    } finally {
      setBusyId(null)
    }
  }

  async function handleReject(reason) {
    const record = rejecting
    setError('')
    setMessage('')
    setBusyId(record.id)
    try {
      await rejectSpotCheck(record.id, reason)
      removeRow(record.id)
      setRejecting(null)
      setMessage(`${record.recordNumber} rejected. ${record.boat} loses auto-verification for 30 days.`)
    } catch (err) {
      setError(err.detail || 'Could not reject the spot-check.')
    } finally {
      setBusyId(null)
    }
  }

  return (
    <section className="mx-auto max-w-6xl">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[#0c6e80]">Sponsor / Management</p>
          <h1 className="mt-1 text-3xl font-bold text-[#123b44]">Verify</h1>
          <p className="mt-1 text-sm text-[#61777d]">Spot-check records that were verified automatically.</p>
        </div>
        <VerifyTabs current="spot" />
      </div>

      <div className="mt-5 rounded-lg border border-[#b9dce1] bg-[#e3f3f5] px-4 py-3 text-sm text-[#285963]" role="note">
        A share of auto-verified records is picked at random. If you reject one, its reward is reversed and the boat
        loses auto-verification for 30 days.
      </div>

      {message && (
        <p role="status" className="mt-4 rounded-lg border border-[#bfe3cf] bg-[#e2f4eb] px-4 py-3 text-sm text-[#26724b]">
          {message}
        </p>
      )}
      {error && (
        <p role="alert" className="mt-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </p>
      )}

      <div className="mt-5 overflow-hidden rounded-xl border border-[#d8e3e6] bg-white">
        <div className="border-b border-[#e5edef] px-5 py-4">
          <h2 className="font-semibold text-[#123b44]">Waiting for a spot-check</h2>
          <p className="mt-1 text-sm text-[#71858b]">Open the evidence, then confirm or reject.</p>
        </div>

        {loading ? (
          <p className="px-5 py-10 text-sm text-[#61777d]" role="status">Loading spot-checks…</p>
        ) : records.length === 0 ? (
          <div className="px-5 py-12 text-center">
            <p className="font-semibold text-[#123b44]">Nothing to spot-check</p>
            <p className="mt-1 text-sm text-[#71858b]">Picked auto-verified records will appear here.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[900px] text-left text-sm">
              <thead className="bg-[#f5f8f9] text-xs uppercase tracking-wide text-[#71858b]">
                <tr>
                  <th className="px-5 py-3 font-semibold">Record</th>
                  <th className="px-5 py-3 font-semibold">Crew / boat</th>
                  <th className="px-5 py-3 font-semibold">Weight</th>
                  <th className="px-5 py-3 font-semibold">Auto-verification</th>
                  <th className="px-5 py-3 text-right font-semibold">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#e8eef0]">
                {records.map((record) => (
                  <tr key={record.id} className="align-top hover:bg-[#f8fbfb]">
                    <td className="px-5 py-4">
                      <p className="font-semibold text-[#123b44]">{record.recordNumber}</p>
                      <p className="mt-1 text-xs text-[#71858b]">{formatDate(record.recordedAt)}</p>
                    </td>
                    <td className="px-5 py-4">
                      <p className="font-medium text-[#294a52]">{record.crew}</p>
                      <p className="mt-1 text-xs text-[#71858b]">{record.boat}</p>
                    </td>
                    <td className="px-5 py-4 text-[#42616a]">
                      {record.material} · <span className="font-semibold text-[#123b44]">{record.weightKg} kg</span>
                    </td>
                    <td className="max-w-xs px-5 py-4">
                      <AutoVerifiedTag rule={record.verifiedRule} />
                    </td>
                    <td className="px-5 py-4">
                      <div className="flex justify-end gap-2">
                        <Link
                          to={`/verify/${record.id}`}
                          className="rounded-md border border-[#cbd9dd] px-3 py-2 font-semibold text-[#42616a] hover:bg-[#f5f8f9]"
                        >
                          Evidence
                        </Link>
                        <button
                          type="button"
                          onClick={() => handleConfirm(record)}
                          disabled={busyId === record.id}
                          className="rounded-md bg-[#0c6e80] px-3 py-2 font-semibold text-white hover:bg-[#095968] disabled:opacity-50"
                        >
                          Confirm
                        </button>
                        <button
                          type="button"
                          onClick={() => setRejecting(record)}
                          disabled={busyId === record.id}
                          className="rounded-md bg-[#b23a32] px-3 py-2 font-semibold text-white hover:bg-[#922f29] disabled:opacity-50"
                        >
                          Reject
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <RejectDialog
        key={rejecting?.id ?? 'none'}
        open={rejecting !== null}
        onClose={() => setRejecting(null)}
        onSubmit={handleReject}
        submitting={busyId !== null}
        title="Reject this spot-check?"
        description="The record becomes rejected, its reward is reversed, and the boat loses auto-verification for 30 days."
        submitLabel="Reject spot-check"
      />
    </section>
  )
}
