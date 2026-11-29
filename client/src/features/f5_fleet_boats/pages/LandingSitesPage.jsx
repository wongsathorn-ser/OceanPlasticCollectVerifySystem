// F5 · Fleet & boats - CHG-004 landing sites (Admin).
// Crews may only record a collection within 100 m of an ACTIVE landing site (pier or port).
// Sites are never deleted: turning one off keeps old records linked to it.
// API: GET / POST / PATCH /api/admin/landing-sites (server/app/features/f5_fleet_boats/router.py)
import { useEffect, useState } from 'react'
import { addLandingSite, getLandingSites, updateLandingSite } from '../api.js'

const EMPTY_FORM = { name: '', kind: 'PIER', latitude: '', longitude: '' }

function validate(form) {
  const latitude = Number(form.latitude)
  const longitude = Number(form.longitude)
  if (!form.name.trim()) return 'Enter the site name.'
  if (form.latitude === '' || !(latitude >= -90 && latitude <= 90)) return 'Latitude must be between -90 and 90.'
  if (form.longitude === '' || !(longitude >= -180 && longitude <= 180)) return 'Longitude must be between -180 and 180.'
  return ''
}

export default function LandingSitesPage() {
  const [sites, setSites] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [saved, setSaved] = useState('')
  const [saving, setSaving] = useState(false)
  const [updatingId, setUpdatingId] = useState(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    let ignore = false
    async function load() {
      try {
        setLoading(true)
        const result = await getLandingSites()
        if (!ignore) setSites(result)
      } catch (err) {
        if (!ignore) setError(err.detail || err.message || 'Unable to load landing sites.')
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
    setSaved('')
    const problem = validate(form)
    setError(problem)
    if (problem) return
    try {
      setSaving(true)
      const created = await addLandingSite({
        name: form.name.trim(),
        kind: form.kind,
        latitude: Number(form.latitude),
        longitude: Number(form.longitude),
      })
      setSaved(`${created.name} (${created.kind.toLowerCase()}) added.`)
      setForm(EMPTY_FORM)
      setReloadKey((key) => key + 1)
    } catch (err) {
      setError(err.detail || err.message || 'Unable to add the site.')
    } finally {
      setSaving(false)
    }
  }

  async function handleToggle(site) {
    try {
      setUpdatingId(site.id)
      setError('')
      setSaved('')
      const updated = await updateLandingSite(site.id, { active: !site.active })
      setSites((current) => current.map((item) => (item.id === updated.id ? updated : item)))
    } catch (err) {
      setError(err.detail || err.message || 'Unable to update the site.')
    } finally {
      setUpdatingId(null)
    }
  }

  const activeCount = sites.filter((site) => site.active).length

  return (
    <div className="min-h-full bg-[#f2f7f8]">
      <header className="border-b border-[#e0eaed] bg-white px-8 py-5">
        <h1 className="text-2xl font-bold text-[#123b44]">Landing sites</h1>
        <p className="mt-1 text-sm text-[#71858b]">
          {activeCount} active · crews can only record within 100 m of an active pier or port.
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
            {saved}
          </div>
        )}

        {/* Add a site */}
        <form onSubmit={handleSubmit} noValidate className="rounded-xl border border-[#dbe6e9] bg-white p-5">
          <h2 className="mb-4 text-sm font-bold uppercase tracking-wide text-[#294a52]">Add a landing site</h2>
          <div className="grid grid-cols-1 items-end gap-4 md:grid-cols-[1.6fr_0.8fr_1fr_1fr_auto]">
            <label className="text-sm font-semibold text-[#294a52]">
              Name
              <input
                name="name"
                value={form.name}
                onChange={handleChange}
                placeholder="e.g. Patong Pier"
                className="mt-1 block h-11 w-full rounded-lg border border-[#c8d4d9] px-3 text-sm"
              />
            </label>
            <label className="text-sm font-semibold text-[#294a52]">
              Type
              <select
                name="kind"
                value={form.kind}
                onChange={handleChange}
                className="mt-1 block h-11 w-full rounded-lg border border-[#c8d4d9] bg-white px-3 text-sm"
              >
                <option value="PIER">Pier</option>
                <option value="PORT">Port</option>
              </select>
            </label>
            <label className="text-sm font-semibold text-[#294a52]">
              Latitude
              <input
                name="latitude"
                type="number"
                step="any"
                inputMode="decimal"
                value={form.latitude}
                onChange={handleChange}
                placeholder="7.8961"
                className="mt-1 block h-11 w-full rounded-lg border border-[#c8d4d9] px-3 text-sm"
              />
            </label>
            <label className="text-sm font-semibold text-[#294a52]">
              Longitude
              <input
                name="longitude"
                type="number"
                step="any"
                inputMode="decimal"
                value={form.longitude}
                onChange={handleChange}
                placeholder="98.2950"
                className="mt-1 block h-11 w-full rounded-lg border border-[#c8d4d9] px-3 text-sm"
              />
            </label>
            <button
              type="submit"
              disabled={saving}
              className="h-11 rounded-lg bg-[#0c7183] px-5 text-sm font-semibold text-white hover:bg-[#095d6b] disabled:opacity-60"
            >
              {saving ? 'Saving…' : 'Add site'}
            </button>
          </div>
          <p className="mt-3 text-xs text-[#71858b]">
            Tip: copy the coordinates from a map app (long-press the pier, then copy latitude and longitude).
          </p>
        </form>

        {/* Site list */}
        <section className="overflow-hidden rounded-xl border border-[#dbe6e9] bg-white">
          <div className="grid grid-cols-[2fr_0.8fr_1.6fr_0.8fr_1fr] border-b border-[#e3ecef] bg-[#eef5f6] px-5 py-4 text-[11px] font-bold uppercase tracking-wide text-[#71858b]">
            <span>Site</span>
            <span>Type</span>
            <span>Coordinates</span>
            <span>Records</span>
            <span>Status</span>
          </div>
          {loading ? (
            <p className="p-8 text-center text-sm text-[#71858b]">Loading landing sites...</p>
          ) : (
            sites.map((site) => (
              <div
                key={site.id}
                className="grid grid-cols-[2fr_0.8fr_1.6fr_0.8fr_1fr] items-center border-b border-[#edf2f3] px-5 py-3 text-sm last:border-b-0"
              >
                <span className={`font-semibold ${site.active ? 'text-[#123b44]' : 'text-[#9aabb0]'}`}>{site.name}</span>
                <span className="text-[#42616a]">{site.kind === 'PORT' ? 'Port' : 'Pier'}</span>
                <span className="font-mono text-xs text-[#42616a]">
                  {site.latitude.toFixed(5)}, {site.longitude.toFixed(5)}
                </span>
                <span className="text-[#42616a]">{site.records}</span>
                <span>
                  <button
                    type="button"
                    onClick={() => handleToggle(site)}
                    disabled={updatingId === site.id}
                    aria-pressed={site.active}
                    className={`rounded-full px-3 py-1 text-xs font-semibold disabled:opacity-60 ${
                      site.active ? 'bg-emerald-50 text-emerald-700 hover:bg-emerald-100' : 'bg-slate-100 text-slate-500 hover:bg-slate-200'
                    }`}
                  >
                    {updatingId === site.id ? 'Saving…' : site.active ? 'Active' : 'Off'}
                  </button>
                </span>
              </div>
            ))
          )}
        </section>
        <p className="text-xs text-[#71858b]">Click Active / Off to switch a site. Old records keep their site either way.</p>
      </main>
    </div>
  )
}
