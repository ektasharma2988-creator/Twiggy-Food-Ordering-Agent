import { doodles } from './doodlePaths'

export default function Doodle({ name, className = '', accent = '#ffb100' }) {
  const { a, l } = doodles[name]
  return (
    <svg viewBox="0 0 64 64" className={className} aria-hidden="true">
      <path d={a} fill={accent} transform="translate(2 2)" />
      <path d={l} fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}
