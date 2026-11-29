import { useEffect, useState } from 'react'
import { getDecisionHistory, reverseRecord } from '../api.js'
import AutoVerifiedTag from '../components/AutoVerifiedTag.jsx'
import RejectDialog from '../components/RejectDialog.jsx'
import VerifyTabs from '../components/VerifyTabs.jsx'

function formatDate(value) {
  return value
    ? new Date(value).toLocaleString([], {
        dateStyle: 'medium',
        timeStyle: 'short',
      })
    : '—'
}

function StatusBadge({ status }) {
  const styles =
    status === 'VERIFIED'
      ? 'bg-[#e2f4eb] text-[#26724b]'
      : 'bg-[#fff0ed] text-[#a43a31]'

  return (
    <span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ${styles}`}>
      {status}
    </span>
  )
}

export default function DecisionHistoryPage() {
  const [records, setRecords] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [reversing, setReversing] = useState(null) // CHG-002/003: record being reversed
  const [saving, setSaving] = useState(false)

  // CHG-002/003: VERIFIED -> REJECTED with a reason; the crew's reward is reversed too
  async function handleReverse(reason) {
    setSaving(true)
    setMessage('')
    try {
      const updated = await reverseRecord(reversing.id, reason)
      setRecords((current) => current.map((record) => (record.id === updated.id ? updated : record)))
      setMessage(`${updated.recordNumber} reversed. Its reward is reversed too.`)
      setReversing(null)
    } catch (err) {
      setError(err.detail || 'Could not reverse the record.')
      setReversing(null)
    } finally {
      setSaving(false)
    }
  }

  useEffect(() => {
    let active = true

    getDecisionHistory()
      .then((items) => {
        if (active) setRecords(items)
      })
      .catch(() => {
        if (active) setError('Could not load decision history.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => {
      active = false
    }
  }, [])

  return (
    <section className="mx-auto max-w-6xl">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[#0c6e80]">
            Sponsor / Management
          </p>
          <h1 className="mt-1 text-3xl font-bold text-[#123b44]">Verify</h1>
          <p className="mt-1 text-sm text-[#61777d]">
            Review completed verification decisions.
          </p>
        </div>

        <VerifyTabs current="history" />
      </div>

      {message && (
        <p role="status" className="mt-4 rounded-lg border border-[#bfe3cf] bg-[#e2f4eb] px-4 py-3 text-sm text-[#26724b]">
          {message}
        </p>
      )}

      <div className="mt-6 overflow-hidden rounded-xl border border-[#d8e3e6] bg-white">
        <div className="border-b border-[#e5edef] px-5 py-4">
          <h2 className="font-semibold text-[#123b44]">Decision history</h2>
          <p className="mt-1 text-sm text-[#71858b]">
            Includes verified and rejected records, with the reviewer and decision time.
          </p>
        </div>

        {loading ? (
          <p className="px-5 py-10 text-sm text-[#61777d]" role="status">
            Loading history…
          </p>
        ) : error ? (
          <p className="px-5 py-10 text-sm text-red-700" role="alert">
            {error}
          </p>
        ) : records.length === 0 ? (
          <div className="px-5 py-12 text-center">
            <p className="font-semibold text-[#123b44]">No decisions yet</p>
            <p className="mt-1 text-sm text-[#71858b]">
              Completed decisions will appear here.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[960px] text-left text-sm">
              <thead className="bg-[#f5f8f9] text-xs uppercase tracking-wide text-[#71858b]">
                <tr>
                  <th className="px-5 py-3 font-semibold">Record</th>
                  <th className="px-5 py-3 font-semibold">Crew / boat</th>
                  <th className="px-5 py-3 font-semibold">Material</th>
                  <th className="px-5 py-3 font-semibold">Decision</th>
                  <th className="px-5 py-3 font-semibold">Reviewer</th>
                  <th className="px-5 py-3 font-semibold">Reviewed</th>
                  <th className="px-5 py-3 font-semibold">Reason</th>
                  <th className="px-5 py-3 text-right font-semibold">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#e8eef0]">
                {records.map((record) => (
                  <tr key={record.id} className="align-top hover:bg-[#f8fbfb]">
                    <td className="px-5 py-4 font-semibold text-[#123b44]">
                      {record.recordNumber}
                    </td>
                    <td className="px-5 py-4">
                      <p className="font-medium text-[#294a52]">{record.crew}</p>
                      <p className="mt-1 text-xs text-[#71858b]">{record.boat}</p>
                    </td>
                    <td className="px-5 py-4 text-[#42616a]">
                      {record.material} · {record.weightKg} kg
                    </td>
                    <td className="px-5 py-4">
                      <StatusBadge status={record.status} />
                    </td>
                    <td className="px-5 py-4 text-[#42616a]">
                      {record.autoVerified ? <AutoVerifiedTag rule={record.verifiedRule} /> : record.reviewedBy || '—'}
                    </td>
                    <td className="px-5 py-4 text-[#42616a]">
                      {formatDate(record.reviewedAt)}
                    </td>
                    <td className="max-w-xs whitespace-normal px-5 py-4 text-[#61777d]">
                      {record.reversedAt ? (
                        <span>
                          <span className="font-semibold text-[#a43a31]">Reversed by {record.reversedBy}.</span>{' '}
                          {record.reversalReason}
                        </span>
                      ) : (
                        record.reason || '—'
                      )}
                    </td>
                    <td className="px-5 py-4 text-right">
                      {record.status === 'VERIFIED' && (
                        <button
                          type="button"
                          onClick={() => setReversing(record)}
                          className="rounded-md border border-[#e3b4ae] px-3 py-2 text-xs font-semibold text-[#a43a31] hover:bg-[#fff0ed]"
                        >
                          Reverse
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
      <RejectDialog
        key={reversing?.id ?? 'none'}
        open={reversing !== null}
        onClose={() => setReversing(null)}
        onSubmit={handleReverse}
        submitting={saving}
        title="Reverse this verified record?"
        description="The record becomes rejected and the crew's reward for it is reversed. Give the reason."
        submitLabel="Reverse record"
      />
    </section>
  )
}