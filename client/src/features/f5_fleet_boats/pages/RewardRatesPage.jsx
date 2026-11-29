// F5 · Fleet & boats - CHG-002 reward rates (Admin).
// Admins add a rate per kg for each material, valid from a date (today or later).
// Old rates are never edited, so every record keeps the rate of its collection date.
// API: GET / POST /api/admin/reward-rates (server/app/features/f5_fleet_boats/router.py)
import { useEffect, useState } from 'react'
import { addRewardRate, getRewardRates } from '../api.js'

const MATERIALS = [
  ['PET_BOTTLES', 'PET bottles'],
  ['HDPE_RIGID', 'HDPE rigid'],
  ['FISHING_NET_ROPE', 'Fishing net / rope'],
  ['LDPE_FILM', 'LDPE film'],
  ['MIXED', 'Mixed'],
]
const MATERIAL_LABEL = Object.fromEntries(MATERIALS)

// Today's date in Thailand as YYYY-MM-DD (rates start on Thailand dates)
function thailandToday() {
  return new Date().toLocaleDateString('en-CA', { timeZone: 'Asia/Bangkok' })
}

function rateStatus(rate, today) {
  if (rate.current) return ['Current', 'bg-emerald-50 text-emerald-700']
  if (rate.valid_from > today) return ['Upcoming', 'bg-sky-50 text-sky-700']
  return ['Past', 'bg-slate-100 text-slate-500']
}

export default function RewardRatesPage() {
  const today = thailandToday()
  const [rates, setRates] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [saved, setSaved] = useState('')
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState({ material: 'PET_BOTTLES', rate_thb_per_kg: '', valid_from: today })
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    let ignore = false
    async function load() {
      try {
        setLoading(true)
        const result = await getRewardRates()
        if (!ignore) setRates(result)
      } catch (err) {
        if (!ignore) setError(err.detail || err.message || 'Unable to load reward rates.')
      } finally {
        if (!ignore) setLoading(false)
      }
    }
    load()
    return () => {
      ignore = true
    }
  }, [reloadKey])

  function handleChange(event) {
    setForm({ ...form, [event.target.name]: event.target.value })
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setSaved('')
    const rate = Number(form.rate_thb_per_kg)
    if (!(rate > 0)) {
      setError('Enter a rate greater than 0 THB/kg.')
      return
    }
    if (!form.valid_from || form.valid_from < today) {
      setError('A new rate must start today or later.')
      return
    }
    try {
      setSaving(true)
      const created = await addRewardRate({ ...form, rate_thb_per_kg: rate })
      setSaved(`${MATERIAL_LABEL[created.material]}: ${created.rate_thb_per_kg} THB/kg from ${created.valid_from}`)
      setForm({ ...form, rate_thb_per_kg: '' })
      setReloadKey((key) => key + 1)
    } catch (err) {
      setError(err.detail || err.message || 'Unable to save the rate.')
    } finally {
      setSaving(false)
    }
  }

  const current = MATERIALS.map(([code, label]) => ({
    code,
    label,
    rate: rates.find((r) => r.material === code && r.current),
  }))

  return (
    <div className="min-h-full bg-[#f2f7f8]">
      <header className="border-b border-[#e0eaed] bg-white px-8 py-5">
        <h1 className="text-2xl font-bold text-[#123b44]">Reward rates</h1>
        <p className="mt-1 text-sm text-[#71858b]">
          THB paid to crews per verified kg. A record is paid at the rate valid on its collection date.
        </p>
      </header>

      <main className="space-y-5 p-8">
        {error && (
          <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {error}
          </div>
        )}
        {saved && (
          <div role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800">
            Rate added - {saved}
          </div>
        )}

        {/* Current rate for each material */}
        <section className="grid grid-cols-2 gap-3 md:grid-cols-5">
          {current.map((item) => (
            <div key={item.code} className="rounded-xl border border-[#dbe6e9] bg-white p-4">
              <p className="text-xs font-bold uppercase tracking-wide text-[#71858b]">{item.label}</p>
              <p className="mt-2 text-2xl font-bold text-[#123b44]">
                {item.rate ? item.rate.rate_thb_per_kg : '-'}
                <span className="ml-1 text-sm font-semibold text-[#71858b]">THB/kg</span>
              </p>
            </div>
          ))}
        </section>

        {/* Add a new rate */}
        <form onSubmit={handleSubmit} noValidate className="rounded-xl border border-[#dbe6e9] bg-white p-5">
          <h2 className="mb-4 text-sm font-bold uppercase tracking-wide text-[#294a52]">Add a new rate</h2>
          <div className="grid grid-cols-1 items-end gap-4 md:grid-cols-[1.4fr_1fr_1fr_auto]">
            <label className="text-sm font-semibold text-[#294a52]">
              Material
              <select
                name="material"
                value={form.material}
                onChange={handleChange}
                className="mt-1 block h-11 w-full rounded-lg border border-[#c8d4d9] bg-white px-3 text-sm"
              >
                {MATERIALS.map(([code, label]) => (
                  <option key={code} value={code}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
            <label className="text-sm font-semibold text-[#294a52]">
              Rate (THB per kg)
              <input
                name="rate_thb_per_kg"
                type="number"
                min="0.01"
                step="0.01"
                inputMode="decimal"
                value={form.rate_thb_per_kg}
                onChange={handleChange}
                className="mt-1 block h-11 w-full rounded-lg border border-[#c8d4d9] px-3 text-sm"
              />
            </label>
            <label className="text-sm font-semibold text-[#294a52]">
              Valid from
              <input
                name="valid_from"
                type="date"
                min={today}
                value={form.valid_from}
                onChange={handleChange}
                className="mt-1 block h-11 w-full rounded-lg border border-[#c8d4d9] px-3 text-sm"
              />
            </label>
            <button
              type="submit"
              disabled={saving}
              className="h-11 rounded-lg bg-[#0c7183] px-5 text-sm font-semibold text-white hover:bg-[#095d6b] disabled:opacity-60"
            >
              {saving ? 'Saving…' : 'Add rate'}
            </button>
          </div>
          <p className="mt-3 text-xs text-[#71858b]">
            The new rate starts on the chosen date. Records collected before that date keep their old rate.
          </p>
        </form>

        {/* Rate history */}
        <section className="overflow-hidden rounded-xl border border-[#dbe6e9] bg-white">
          <div className="grid grid-cols-[1.5fr_1fr_1fr_1fr] border-b border-[#e3ecef] bg-[#eef5f6] px-5 py-4 text-[11px] font-bold uppercase tracking-wide text-[#71858b]">
            <span>Material</span>
            <span>Rate</span>
            <span>Valid from</span>
            <span>Status</span>
          </div>
          {loading ? (
            <p className="p-8 text-center text-sm text-[#71858b]">Loading reward rates...</p>
          ) : (
            rates.map((rate) => {
              const [label, tone] = rateStatus(rate, today)
              return (
                <div
                  key={rate.id}
                  className="grid grid-cols-[1.5fr_1fr_1fr_1fr] items-center border-b border-[#edf2f3] px-5 py-3 text-sm last:border-b-0"
                >
                  <span className="font-semibold text-[#123b44]">{MATERIAL_LABEL[rate.material] || rate.material}</span>
                  <span className="text-[#42616a]">{rate.rate_thb_per_kg} THB/kg</span>
                  <span className="text-[#42616a]">{rate.valid_from}</span>
                  <span>
                    <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${tone}`}>{label}</span>
                  </span>
                </div>
              )
            })
          )}
        </section>
      </main>
    </div>
  )
}
