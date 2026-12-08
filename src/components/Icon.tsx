import type { Topic } from '../types'

interface Props {
  name: Topic['icon'] | 'back' | 'check' | 'cross' | 'arrow' | 'book' | 'chart' | 'reset' | 'close'
  size?: number
  className?: string
}

const paths: Record<Props['name'], React.ReactNode> = {
  logic: (
    <>
      <path d="M5 5v14M5 12h5" strokeWidth="2.4" strokeLinecap="round" />
      <rect x="10" y="6" width="9" height="12" rx="3" strokeWidth="2.4" />
      <path d="M19 12h4M19 9.5h3M19 14.5h3" strokeWidth="2.4" strokeLinecap="round" />
    </>
  ),
  chip: (
    <>
      <rect x="6" y="6" width="12" height="12" rx="2.5" strokeWidth="2.2" />
      <path d="M9 2.5v3.5M15 2.5v3.5M9 18v3.5M15 18v3.5M2.5 9H6M2.5 15H6M18 9h3.5M18 15h3.5" strokeWidth="2.2" strokeLinecap="round" />
    </>
  ),
  memory: (
    <>
      <rect x="4" y="7" width="16" height="10" rx="2" strokeWidth="2.2" />
      <path d="M8 7V4M16 7V4M8 20v-3M16 20v-3M4 11h16" strokeWidth="2.2" strokeLinecap="round" />
      <path d="M12 17V11m0 0-2 2m2-2 2 2" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </>
  ),
  counter: (
    <>
      <rect x="3" y="6" width="18" height="12" rx="2.5" strokeWidth="2.2" />
      <path d="M7 10h4M7 14h4M15.5 9.5h.01M18.5 14.5h.01" strokeWidth="2.6" strokeLinecap="round" />
    </>
  ),
  diode: (
    <>
      <path d="M3 12h4M17 12h4" strokeWidth="2.4" strokeLinecap="round" />
      <path d="M7 6v12l8-6-8-6Z" strokeWidth="2.2" strokeLinejoin="round" />
      <path d="M15 6v12" strokeWidth="2.4" strokeLinecap="round" />
    </>
  ),
  amp: (
    <>
      <path d="M4 12h5l4-7v14l-4-7" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M17 8.5a5 5 0 0 1 0 7M20 6a8.5 8.5 0 0 1 0 12" strokeWidth="2.2" strokeLinecap="round" />
    </>
  ),
  back: <path d="M15 5l-7 7 7 7" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />,
  check: <path d="M5 12.5l4.5 4.5L19 7.5" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" />,
  cross: <path d="M6 6l12 12M18 6L6 18" strokeWidth="2.4" strokeLinecap="round" />,
  arrow: <path d="M5 12h14m-6-6 6 6-6 6" strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round" />,
  book: (
    <>
      <path d="M12 6.5C9.5 4.8 6.7 4.5 4 5v13c2.7-.5 5.5-.2 8 1.5 2.5-1.7 5.3-2 8-1.5V5c-2.7-.5-5.5-.2-8 1.5Z" strokeWidth="2" strokeLinejoin="round" />
      <path d="M12 6.5v13" strokeWidth="2" />
    </>
  ),
  chart: (
    <>
      <path d="M4 20V10M10 20V4M16 20v-7M22 20H2" strokeWidth="2.2" strokeLinecap="round" />
    </>
  ),
  reset: (
    <>
      <path d="M4 11a8 8 0 1 1 2.3 6.6" strokeWidth="2.2" strokeLinecap="round" />
      <path d="M4 5v6h6" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
    </>
  ),
  close: <path d="M6 6l12 12M18 6L6 18" strokeWidth="2.4" strokeLinecap="round" />
}

export function Icon({ name, size = 24, className }: Props) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      aria-hidden="true"
      focusable="false"
    >
      {paths[name]}
    </svg>
  )
}
