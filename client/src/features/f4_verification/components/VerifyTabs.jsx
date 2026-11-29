// F4 · Verification - the three tabs at the top of the Verify pages.
// CHG-003 adds the "Spot-check" tab between "To verify" and "Verified".
import { Link } from 'react-router'

const TABS = [
  { key: 'queue', to: '/verify', label: 'To verify' },
  { key: 'spot', to: '/verify/spot-checks', label: 'Spot-check' },
  { key: 'history', to: '/verify/history', label: 'Verified' },
]

export default function VerifyTabs({ current }) {
  return (
    <nav aria-label="Verification views" className="flex rounded-lg border border-[#d5e0e3] bg-white p-1 text-sm">
      {TABS.map((tab) =>
        tab.key === current ? (
          <Link key={tab.key} to={tab.to} aria-current="page" className="rounded-md bg-[#0c6e80] px-4 py-2 font-semibold text-white">
            {tab.label}
          </Link>
        ) : (
          <Link key={tab.key} to={tab.to} className="rounded-md px-4 py-2 font-semibold text-[#42616a] hover:bg-[#edf4f5]">
            {tab.label}
          </Link>
        ),
      )}
    </nav>
  )
}
