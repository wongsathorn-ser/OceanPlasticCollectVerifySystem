// F4 · Verification - persistent backend API calls.
import { apiFetch } from '../../shared/api/client.js'

export const getVerificationQueue = () => apiFetch('/verify/queue')
export const getDecisionHistory = () => apiFetch('/verify/history')
export const getVerificationRecord = (recordId) =>
  apiFetch(`/verify/records/${encodeURIComponent(recordId)}`)
export const verifyRecord = (recordId) =>
  apiFetch(`/records/${encodeURIComponent(recordId)}/verify`, { method: 'POST' })
export const rejectRecord = (recordId, reason) =>
  apiFetch(`/records/${encodeURIComponent(recordId)}/reject`, {
    method: 'POST',
    body: { reason },
  })

// CHG-003 spot-checks of auto-verified records
export const getSpotChecks = () => apiFetch('/verify/spot-checks')
export const confirmSpotCheck = (recordId) =>
  apiFetch(`/records/${encodeURIComponent(recordId)}/spot-check/confirm`, { method: 'POST' })
export const rejectSpotCheck = (recordId, reason) =>
  apiFetch(`/records/${encodeURIComponent(recordId)}/spot-check/reject`, { method: 'POST', body: { reason } })

// CHG-002/003 reverse a verified record (its reward is reversed too)
export const reverseRecord = (recordId, reason) =>
  apiFetch(`/records/${encodeURIComponent(recordId)}/reverse`, { method: 'POST', body: { reason } })
