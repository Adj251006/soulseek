import { Link } from 'react-router-dom'
import { EmptyState } from '@/components/ui/States'

export function NotFoundPage() {
  return (
    <div className="mx-auto max-w-2xl px-5 py-24">
      <EmptyState
        title="This page doesn’t exist"
        description="The link may be out of date."
        action={<Link to="/" className="btn-primary mt-2 px-5 py-2.5 text-sm">Back to SoulSeek</Link>}
      />
    </div>
  )
}
