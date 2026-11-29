// F4 · Verification - CHG-003 "Auto-verified" label with the rule that passed.
export default function AutoVerifiedTag({ rule }) {
  return (
    <span className="inline-flex flex-col gap-1">
      <span className="inline-flex w-fit rounded-full bg-[#e3f3f5] px-2.5 py-1 text-xs font-semibold text-[#0c5967]">
        Auto-verified
      </span>
      {rule && <span className="text-xs text-[#71858b]">Rule: {rule}</span>}
    </span>
  )
}
